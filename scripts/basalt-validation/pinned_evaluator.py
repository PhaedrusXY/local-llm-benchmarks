"""Reuse the repository's original EvalPlus grader and verify its frozen inputs."""

import gzip
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
import uuid


GIT = '26d6d00bb1fd0fa37f39c99d5290da67891d1c5e'
GRADER = '3147aefe33ffec0e10c9c00f3e6eb37430ea053916d2f21642937b70a5b41af3'
PROTOCOL = '5f5b25190c40a51cd1a2ec0bd0496a8208fa3af4dfa3bb1192b2d02c02712309'


def checked(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Hash mismatch: {path.name}')
    return data


def text_command(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def get_official(history, repository, deadline):
    protocol = json.loads(checked(repository / 'methodology' / 'evalplus.json', PROTOCOL))
    grade_path = repository / 'scripts' / 'grade.py'
    checked(grade_path, GRADER)
    source = history / 'evalplus'
    if text_command('git', '-C', str(source), 'rev-parse', 'HEAD') != GIT:
        raise ValueError('EvalPlus source revision changed')
    if text_command('git', '-C', str(source), 'status', '--porcelain', '--untracked-files=all', '--', 'evalplus'):
        raise ValueError('EvalPlus source is dirty')
    if text_command('docker', 'info', '--format', '{{.OSType}}') != 'linux':
        raise ValueError('Linux Docker required')
    image = json.loads(text_command('docker', 'image', 'inspect', protocol['image']))[0]
    if protocol['image'] not in image['RepoDigests'] or (image['Os'], image['Architecture']) != ('linux', 'amd64'):
        raise ValueError('Unexpected grader image')
    spec = importlib.util.spec_from_file_location('official_evalplus_grader', grade_path)
    module = importlib.util.module_from_spec(spec)
    cwd = os.getcwd()
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        os.chdir(cwd)

    original_mount = module.mount

    def mount(path, target, writable=False):
        if target == '/pinned/evalplus':
            path = source / 'evalplus'
        return original_mount(path, target, writable)

    module.mount = mount

    class BoundedDocker:
        STDOUT = subprocess.STDOUT

        @staticmethod
        def run(args, **kwargs):
            name = 'evalplus-basalt-' + uuid.uuid4().hex[:16]
            seconds = max(0, min(deadline - time.time(), 1800))
            if seconds < 1:
                raise TimeoutError('Grading deadline reached')
            try:
                return subprocess.run([*args[:2], '--name', name, *args[2:]], timeout=seconds, **kwargs)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                subprocess.run(['docker', 'rm', '-f', name], capture_output=True, timeout=30)
                raise

    module.subprocess = BoundedDocker
    return module, protocol, {'image': protocol['image'], 'image_id': image['Id'], 'evalplus_git': GIT,
                              'protocol_sha256': PROTOCOL, 'grader_sha256': GRADER,
                              'docker': text_command('docker', 'version', '--format', '{{.Server.Version}}')}


def suite_data(history, suite, spec):
    name = {'humaneval': 'HumanEvalPlus', 'mbpp': 'MbppPlus'}[suite]
    path = history / 'data' / (name + '.jsonl.gz')
    compressed = checked(path, spec['gzip_sha256'])
    data = gzip.decompress(compressed)
    if hashlib.sha256(data).hexdigest() != spec['jsonl_sha256']:
        raise ValueError('Expanded dataset changed')
    unpacked = path.with_suffix('')
    if unpacked.exists() and checked(unpacked, spec['jsonl_sha256']) != data:
        raise ValueError('Expanded dataset differs from the released archive')
    rows = [json.loads(line) for line in data.splitlines()]
    if len(rows) != spec['count'] or [row['task_id'] for row in rows] != spec['task_ids']:
        raise ValueError('Historical release no longer matches its protocol')
    return {row['task_id']: row for row in rows}
