# Local LLM benchmarks

This repository records reproducible, single-response programming benchmarks for locally served models. Each configuration has a frozen submission and a separate grading record.

## Qwen4-35B-A3B preliminary IQ3 run

ISTA-DASLab’s GSQ–RCO IQ3_XXS configuration generated 542 answers to HumanEval+ v0.1.10 and MBPP+ v0.2.0 using Magnitude 0.3.25 on an RTX 4070 and Intel Core i7-13700F. Generation took 2 h 35 min 27 s and used 730,352 output tokens, including reasoning. Seven MBPP+ requests exhausted 16,384 tokens without final code. They remain in the denominator. Official GitHub-hosted accuracy results will be added after grading.

The quantization comparison remains in progress. The benchmark measures standalone Python functions. Multi-file changes, C++ builds and agent tool use require separate evaluations.
