"""Offline replay from retained inputs; no provider dispatch or Git ancestor lookup."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent


def load_decoder(path):
    decoder = Path(path).resolve(strict=True)
    if (subprocess.check_output(['git','-C',decoder,'rev-parse','HEAD']).decode().strip()
            != '42935709115e8b74b0b5f33164360785912c79e4'
            or subprocess.check_output(['git','-C',decoder,'status','--porcelain'])):
        raise ValueError('Decoder differs')
    sys.path.insert(0, str(decoder/'src'))
    from jcodemunch_mcp.encoding.decoder import decode
    return decode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=HERE.parents[2]/'target/replay-review/inputs.json')
    parser.add_argument('--historical', action='store_true')
    args = parser.parse_args()
    inputs = json.loads(args.inputs.read_bytes())
    pins = inputs['pinned_inputs']
    decode = load_decoder(pins['decoder'])
    import score_qualification as corrected
    private = Path(inputs['private_stages']).resolve(strict=True)
    rows = corrected.retained_rows(private)
    archive = Path(inputs["preserved_capture"])
    if args.historical:
        corrected.verify_retained(private, archive)
        # Compile exact frozen originals with their original logical filenames.
        # This preserves path-based source/receipt identity after an ordinary squash.
        for name in ('qualification_transport', 'score_qualification'):
            module = ModuleType(name)
            module.__file__ = str(HERE / (name+'.py'))
            sys.modules[name] = module
            raw = (HERE/'historical'/(name+'.py')).read_bytes()
            exec(compile(raw, module.__file__, 'exec'), module.__dict__)
        result = sys.modules['score_qualification'].score(private, rows, decode)
    else:
        result = corrected.score(private, rows, decode, archive=archive)
    if args.historical and result != json.loads((HERE/'observations.json').read_bytes()):
        raise ValueError('Historical observation differs')
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
