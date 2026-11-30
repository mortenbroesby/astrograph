"""Read-only checks against controller-prepared worktrees and pinned corpus."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from worktrees import search_results
from mcp_client import batch_replies, batch_requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "benchmarks/frontend-lab"))
from scoped_comparison import covers
from replay import check_question

LEFT = ('// café\r\nneedle first\r\n' + 'padding\r\n' * 20 + 'needle second\r\n').encode()
RIGHT = b'needle other worktree\n'


def call(binary, root, query='needle', **kwargs):
    return search_results(binary, root, query, [kwargs.pop('limit', 10)],
                          mode='occurrences', **kwargs)[0]


def rows(result, root):
    hits = json.loads(result['content'][0]['text'])
    for hit in hits:
        source = (root / hit['path']).read_bytes()
        a, b = hit['start_byte'], hit['end_byte']
        assert 0 <= a < b <= len(source), hit
        assert source[a:b] == hit['excerpt'].encode(), ('excerpt byte range', hit)
        assert hit['start_line'] == 1 + source[:a].count(b'\n'), hit
        assert hit['end_line'] == 1 + source[:b - 1].count(b'\n'), hit
    return hits


def rejected(binary, root, path):
    request = {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {
        'name': 'search_code', 'arguments': {'query': 'needle', 'mode': 'occurrences', 'path': path}}}
    import os
    response = subprocess.run([binary, 'serve', '--root', root], input=batch_requests([request]),
                              capture_output=True, text=True, check=True, timeout=15,
                              env=dict(os.environ, ASTROGRAPH_NO_CACHE='1'))
    reply, = batch_replies(response.stdout)
    assert 'error' in reply or reply['result'].get('isError'), reply


def check_answer_citation(binary, root, oracle, function):
    binding = oracle['required'][3]
    path = binding['path']
    query = 'function ' + function + '('
    hits = rows(call(binary, root, query=query, path=path), root)
    source = (root / path).read_bytes()
    assert hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest() == binding['blob']
    question = dict(id=oracle['id'], revision=oracle['revision'], path=path,
                    answer='beamDistance', required_lines=binding['lines'])
    for hit in hits:
        lines = hit['excerpt'].splitlines(keepends=True)
        for offset, line in enumerate(lines):
            if query in line and offset + 3 <= len(lines):
                start = hit['start_line'] + offset
                answer = dict(status='answered', answer='beamDistance', revision=oracle['revision'],
                              path=hit['path'], start=start, end=start + 2,
                              excerpt=''.join(lines[offset:offset + 3]).removesuffix('\n'))
                return check_question(question, answer, None, source)
    raise AssertionError(f'No three-line citation for {function}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('binary', 'left', 'right', 'corpus'):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    binary, left, right, corpus = (str(args.binary.resolve()), args.left.resolve(),
                                    args.right.resolve(), args.corpus.resolve())
    def common_dir(worktree):
        return subprocess.check_output(["git", "-C", worktree, "rev-parse", "--path-format=absolute",
                                        "--git-common-dir"], text=True).strip()
    assert left != right and common_dir(left) == common_dir(right)
    assert (left / 'sample.ts').read_bytes() == LEFT
    assert (right / 'sample.ts').read_bytes() == RIGHT
    assert (left / 'many.ts').read_bytes() == b'needle\n' * 12
    assert (left / 'large.ts').read_bytes() == b'x' * (512 * 1024 + 1)
    assert (left / 'ignored.ts').read_bytes() == b'needle\n'
    assert (left / 'unsupported.bin').read_bytes() == b'needle\n'
    assert len(rows(call(binary, left, path='sample.ts'), left)) == 2
    right_hits = rows(call(binary, right, path='sample.ts'), right)
    assert len(right_hits) == 1 and right_hits[0]['excerpt'].encode() == RIGHT
    limited = call(binary, left, path='many.ts', limit=1, max_result_bytes=320)
    assert len(json.dumps(limited, ensure_ascii=False, separators=(',', ':')).encode()) <= 320
    assert limited['structuredContent']['occurrences_omitted']
    rows(limited, left)
    assert call(binary, left, path='large.ts')['structuredContent']['source_coverage'] == 'partial'
    for path in ('../right/sample.ts', '/tmp/sample.ts', 'ignored.ts', 'unsupported.bin'):
        rejected(binary, left, path)
    oracle = json.loads((Path(__file__).resolve().parents[2] / 'benchmarks/frontend-lab/birthday-house-oracle.json').read_text())
    wrong, target = oracle['negative'], oracle['required'][3]
    hits = rows(call(binary, corpus, query='darkroom', path=wrong['path']), corpus)
    distractors = [h for h in hits if h['start_line'] <= wrong['lines'][0]
                   and h['end_line'] >= wrong['lines'][1]]
    assert distractors and 'function darkroom' in distractors[0]['excerpt']
    # Grade the actual labeled wrong anchor inside the retrieved excerpt, not the
    # surrounding context, which can overlap the neighboring correct function.
    anchor = dict(path=distractors[0]['path'], start_line=wrong['lines'][0], end_line=wrong['lines'][1])
    assert anchor['path'] == target['path'] and not covers(anchor, target['path'], target['lines'])
    definitions = rows(call(binary, corpus, query='function beamDistance', path=target['path']), corpus)
    assert any(covers(hit, target['path'], target['lines']) for hit in definitions)
    assert check_answer_citation(binary, corpus, oracle, 'beamDistance')['status'] == 'passed'
    try:
        check_answer_citation(binary, corpus, oracle, 'darkroom')
    except ValueError as error:
        assert str(error) == oracle['id'] + ': citation misses required evidence'
    else:
        raise AssertionError('Answer scorer accepted the wrong same-file citation')
    print('PASS: divergent bytes, exact ranges, limits, rejected scopes and retrieved wrong anchor')


if __name__ == '__main__':
    main()
