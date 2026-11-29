"""Freeze or execute the two-file real-client replication on macOS."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'abstention'))
import replay as source
sys.path.insert(0, str(HERE.parent / 'limit-description'))
import study_capture as initial

sha = initial.prior.sha
write = initial.prior.write
read = lambda path: json.loads(path.read_bytes())


def freeze():
    original = read(initial.HERE / 'manifest.json')
    prompt, oracle, _ = source.load_evidence()
    prompt += initial.prior.COMMON + initial.prior.DIRECT
    files = {f['path']: f['sha256'] for f in oracle['files'].values()}
    return {**original, 'version': 1, 'study': 'scoped-limit-description-replication',
            'prior_study': 'a158ecbdd4f72ad503a793a37efa1dd97a93896d',
            'source_study': 'ac05f503b61a87662241d8d74c2afc7e57601677',
            'source_view': 'sufficient', 'source_files': files,
            'oracle_sha256': read(source.HERE / 'freeze.json')['oracle_sha256'],
            'source_digest': sha(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()),
            'prompt': prompt, 'prompt_sha256': sha(prompt.encode()),
            'client_sha256': 'f86b8cfd3de94dc70763d251da3ff292e94f4a53ad41b81faab3619a7bcb626c',
            'launcher_sha256': sha(Path(__file__).read_bytes()),
            'decision_policy': 'Missing required evidence is inconclusive. With comparable evidence, lost passes, quality or isolation violations or either worse primary rate reject. All eight passes and two strictly improved rates replicate on this task only. Otherwise inconclusive.'}


def command(arm, directory, binary, interpreter, manifest):
    cmd = initial.command(arm, directory / 'corpus', binary, directory, interpreter)
    cmd[-1] = manifest['prompt']
    return cmd


def files_match(cwd, expected):
    paths = list(cwd.rglob('*'))
    return not any(p.is_symlink() for p in paths) and {
        p.relative_to(cwd).as_posix(): sha(p.read_bytes()) for p in paths if p.is_file()} == expected


def launch(private):
    manifest = read(HERE / 'manifest.json')
    binary = private / 'astrograph'
    interpreter = Path(sys.executable).resolve()
    if (manifest != freeze() or platform.system() != 'Darwin' or private.stat().st_mode & 0o077
        or not private.is_relative_to(Path('/private/tmp')) or sha(binary.read_bytes()) != manifest['release_sha256']
        or sha(interpreter.read_bytes()) != manifest['interpreter_sha256']
        or sha((initial.HERE/'proxy.py').read_bytes()) != manifest['adapter_sha256']
        or sha(Path(shutil.which('codex')).read_bytes()) != manifest['client_sha256']
        or subprocess.check_output(['codex','--version'], text=True).strip() != manifest['client']):
        raise ValueError('changed freeze, environment or executable')
    _, oracle, sources = source.load_evidence()
    roster_dir = private / 'roster'
    roster_dir.mkdir(mode=0o700)
    sentinel = private / 'excluded-marker'
    sentinel.write_text('excluded')
    for row in manifest['roster']:
        slot = roster_dir / f"slot-{row['slot']}"
        slot.mkdir(mode=0o700)
        cwd = slot / 'corpus'
        for key in oracle['views']['sufficient']['files']:
            dst = cwd / oracle['files'][key]['path']
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(sources[key].encode())
        (slot/'cache').mkdir()
        cmd = command(row['arm'], slot, binary, interpreter, manifest)
        fs = next(x for x in cmd if x.startswith('permissions.trial.filesystem='))
        probe = ['codex','sandbox','-C',str(cwd),'-P','trial','-c',fs,'-c','permissions.trial.network.enabled=false',
                 '--','/bin/sh','-c','cat src/vanilla.ts >/dev/null && ! cat "$1" && ! touch write-probe',
                 'scope-check',str(sentinel)]
        scope = subprocess.run(probe, cwd=cwd, capture_output=True, timeout=20).returncode == 0
        if not scope or not files_match(cwd, manifest['source_files']):
            raise ValueError('source or permissions preflight failed')
        write(slot/'launch.json', dict(slot=row['slot'], manifest_sha256=sha((HERE/'manifest.json').read_bytes()),
            argv=cmd, client_sha256=manifest['client_sha256'], corpus_archive_sha256=manifest['source_digest'],
            scope_probe=scope, load=os.getloadavg(), host=platform.platform()))
        with (slot/'events').open('wb') as out, (slot/'stderr').open('wb') as err:
            start=time.monotonic()
            proc=subprocess.Popen(cmd, cwd=cwd, stdout=out, stderr=err, start_new_session=True,
                env={**os.environ, 'CODEX_ROLLOUT_TRACE_ROOT':str(slot/'traces')})
            timed_out=False
            try:
                proc.wait(timeout=manifest['deadline_seconds'])
            except subprocess.TimeoutExpired:
                timed_out=True
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            elapsed=time.monotonic()-start
        write(slot/'exit.json', dict(process_status=proc.returncode, timeout=timed_out, seconds=elapsed,
            load_after=os.getloadavg(), files_verified=files_match(cwd,manifest['source_files'])))
        print('completed slot', row['slot'], 'exit', proc.returncode, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('freeze')
    sub.add_parser('launch').add_argument('private', type=Path)
    args=parser.parse_args()
    if args.action == 'freeze':
        write(HERE/'manifest.json',freeze())
    else:
        launch(args.private.resolve())
