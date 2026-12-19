"""Repair the generic GGUF converter's omitted NVFP4 matrix scales in a new local pack.

The Basalt v0.9.0-ada.1 engine expects type-40 experts to end with little-endian
FP32 (gate weight scale, up weight scale, down weight scale, 0). The upstream
Inkling2 GGUF converter uses the same format. Preserve all old expert code
bytes and section bytes, and read the exact weight scale bytes from the source.
Basalt's checkpoint NVFP4 path does not consume input_scale (activation scale).
This adapter does not change the original GGUF or the vendor source checkout.
"""

import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

import numpy as np


# Add the pinned Basalt tools directory to PYTHONPATH before running.
from gguf_reader import GGUFFile
from model_file import ModelFile, ModelWriter


ROLES = ("gate", "up", "down")
N_EXPERTS = 256
N_LAYERS = 40


def load_scales(gguf_path, layout):
    header = GGUFFile(gguf_path)
    tensors = {tensor.name: tensor for tensor in header.tensors}
    all_scales = []
    all_inputs = []
    with gguf_path.open("rb") as stream:
        for layer, gate, down, _, blob in layout:
            if gate != 40 or down != 40:
                raise ValueError("only a fully NVFP4 Qwen4 pack is supported")
            scale_columns = []
            expected_blob = 0
            for role in ROLES:
                prefix = f"blk.{layer}.ffn_{role}_exps"
                weight = tensors[prefix + ".weight"]
                if weight.type_id != 40 or weight.shape[2] != N_EXPERTS:
                    raise ValueError(f"unexpected expert shape/type: {weight.name}")
                expected_blob += weight.expected_bytes() // N_EXPERTS
                for suffix in (".scale", ".input_scale"):
                    tensor = tensors[prefix + suffix]
                    if tensor.type_id != 0 or tensor.shape != [N_EXPERTS]:
                        raise ValueError(f"unexpected scale tensor: {tensor.name}")
                    stream.seek(header.data_start + tensor.offset)
                    raw = stream.read(N_EXPERTS * 4)
                    numbers = np.frombuffer(raw, dtype="<f4")
                    if len(numbers) != N_EXPERTS or not np.isfinite(numbers).all() or not (numbers > 0).all():
                        raise ValueError(f"invalid scales in {tensor.name}")
                    if suffix == ".scale":
                        scale_columns.append(np.frombuffer(raw, dtype="<u4"))
                    else:
                        all_inputs.append(numbers)
            if expected_blob != blob:
                raise ValueError(f"layer {layer}: unexpected original expert blob size")
            # Preserve original bit patterns, including the exact three FP32 global scales.
            all_scales.append(np.column_stack([*scale_columns, np.zeros(N_EXPERTS, dtype="<u4")]).astype("<u4"))
    return all_scales, all_inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_gguf", type=Path)
    parser.add_argument("converted_pack", type=Path)
    parser.add_argument("output_pack", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    pack = ModelFile(str(args.converted_pack), one_file=True)
    raw_layout = pack.read("experts.layout").decode().splitlines()
    if "experts v5" not in raw_layout[0] or "n_expert 256" not in raw_layout[0]:
        raise ValueError("expected the original generic 256-expert v5 pack")
    layout = [tuple(map(int, line.split())) for line in raw_layout[1:] if line.strip()]
    if [row[0] for row in layout] != list(range(N_LAYERS)) or any(len(row) != 5 for row in layout):
        raise ValueError("unexpected layer order")
    scale_tails, input_scales = load_scales(args.source_gguf, layout)
    old_offset, old_size, old_hash = pack.sections["experts"]
    expected_size = 0
    revised = []
    for layer, gate, down, offset, blob in layout:
        if offset != sum(item[4] * N_EXPERTS for item in layout[:layer]):
            raise ValueError("noncontiguous old layout")
        revised.append((layer, gate, down, expected_size, blob + 16))
        expected_size += (blob + 16) * N_EXPERTS
    if old_size != expected_size - N_LAYERS * N_EXPERTS * 16:
        raise ValueError("old section size mismatch")
    expected_weight_hash = hashlib.sha256()
    expected_tail_hash = hashlib.sha256()

    def chunks():
        with args.converted_pack.open("rb") as src:
            src.seek(old_offset)
            for layer, _, _, _, blob in layout:
                for i in range(0, N_EXPERTS, 16):
                    old = src.read(blob * 16)
                    if len(old) != blob * 16:
                        raise IOError("short expert read")
                    tails = scale_tails[layer][i:i + 16].tobytes()
                    expected_weight_hash.update(old)
                    expected_tail_hash.update(tails)
                    merged = np.empty((16, blob + 16), dtype=np.uint8)
                    merged[:, :blob] = np.frombuffer(old, dtype=np.uint8).reshape(16, blob)
                    merged[:, blob:] = np.frombuffer(tails, dtype=np.uint8).reshape(16, 16)
                    yield merged.tobytes()

    new_layout = (f"# experts v6: layer gu_type d_type offset blob_bytes (n_expert {N_EXPERTS}, total {expected_size}); "
                  "an NVFP4 blob ends in FP32 {s_gate, s_up, s_down, 0}\n" +
                  "".join("%d %d %d %d %d\n" % row for row in revised)).encode()
    meta = json.loads(pack.read("meta"))
    meta["local_expert_scale_repair"] = {"source": args.source_gguf.name, "weight_scale_tensors_preserved": 120,
                                         "input_scale_tensors_not_used_by_basalt": 120,
                                         "original_expert_section_sha256": old_hash.hex()}
    writer = ModelWriter(str(args.output_pack), exclusive=True)
    for name in pack.names():
        if name == "experts":
            if writer.add_chunks(name, chunks()) != expected_size:
                raise ValueError("repaired expert section size mismatch")
        elif name == "experts.layout":
            writer.add_bytes(name, new_layout)
        elif name == "meta":
            writer.add_bytes(name, json.dumps(meta, ensure_ascii=False).encode("utf-8"))
        else:
            offset, size, _ = pack.sections[name]
            writer.add_file(name, str(args.converted_pack), offset, size)
    writer.close()
    if expected_weight_hash.digest() != old_hash:
        raise ValueError("original expert section bytes changed")
    repaired = ModelFile(str(args.output_pack), one_file=True)
    for name in pack.names():
        if name not in {"experts", "experts.layout", "meta"} and pack.sections[name][1:] != repaired.sections[name][1:]:
            raise ValueError(f"non-expert section changed: {name}")
    verified_weight_hash = hashlib.sha256()
    verified_tail_hash = hashlib.sha256()
    with args.output_pack.open("rb") as stream:
        stream.seek(repaired.sections["experts"][0])
        for _, _, _, _, blob in revised:
            for _ in range(0, N_EXPERTS, 16):
                block = stream.read(blob * 16)
                matrix = np.frombuffer(block, dtype=np.uint8).reshape(16, blob)
                verified_weight_hash.update(matrix[:, :-16].tobytes())
                verified_tail_hash.update(matrix[:, -16:].tobytes())
    if verified_weight_hash.digest() != old_hash or verified_tail_hash.digest() != expected_tail_hash.digest():
        raise ValueError("repacked expert byte or scale verification failed")
    receipt = {"verified_expert_payloads": N_LAYERS * N_EXPERTS, "expert_bytes_sha256": old_hash.hex(),
               "verified_weight_scales": N_LAYERS * N_EXPERTS * 3, "scale_tail_sha256": verified_tail_hash.hexdigest(),
               "ignored_input_scales": N_LAYERS * N_EXPERTS * 3,
               "input_scale_min": float(min(arr.min() for arr in input_scales)),
               "input_scale_max": float(max(arr.max() for arr in input_scales)),
               "pack_bytes": args.output_pack.stat().st_size,
               "unchanged_other_sections": len(pack.names()) - 3}
    args.receipt.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
