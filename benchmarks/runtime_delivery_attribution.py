"""Join root runtime operations to delivered model-visible calls without exposing private IDs."""
import argparse
from collections import Counter, defaultdict
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import visible_tokens as frozen
else:
    import visible_tokens as frozen


def read_invocation(bundle, ref, digest):
    match = re.fullmatch(r'payloads/([0-9]+)\.json', ref['path'])
    frozen.require(match and ref['raw_payload_id']=='raw_payload:'+match[1]
                   and ref['kind']=={'type':'tool_invocation'})
    path = bundle / ref['path']
    frozen.require(not (bundle/'payloads').is_symlink() and not path.is_symlink() and path.is_file())
    data = path.read_bytes()
    digest.update(hashlib.sha256(data).digest())
    return json.loads(data)



GROUPS = ('astrograph_only','shell_only','mixed','unmatched','unknown')
LABELS = ('search','read','shell','unknown')
OUTCOMES = ('completed','failed','unknown')


class Attribution:
    def __init__(self, bundle):
        self.bundle = bundle
        self.parents = {}
        self.requests = {}
        self.cells = defaultdict(set)
        self.starts = {}
        self.ends = defaultdict(list)
        self.invalid_start_ids = set()
        self.missing_start_ids = 0
        self.unlinked_deliveries = []
        self.digest = hashlib.sha256()

    def invocation_label(self, ref):
        try:
            data = read_invocation(self.bundle, ref, self.digest)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return 'unknown'
        namespace, name = data.get('tool_namespace'), data.get('tool_name')
        if namespace == 'mcp__astrograph' and name in ('search_code','read_selected'):
            return 'search' if name == 'search_code' else 'read'
        if namespace in (None,'') and name in ('exec_command','write_stdin'):
            return 'shell'
        return 'unknown'

    def observe(self, payload, sequence):
        kind = payload['type']
        if kind == 'code_cell_started':
            cell, parent = payload.get('runtime_cell_id'), payload.get('model_visible_call_id')
            if isinstance(cell,str) and cell and isinstance(parent,str) and parent:
                self.cells[cell].add(parent)
        elif kind == 'tool_call_started':
            identifier = payload.get('tool_call_id')
            if not isinstance(identifier,str) or not identifier:
                self.missing_start_ids += 1
                return
            if identifier in self.starts:
                self.invalid_start_ids.add(identifier)
                return
            requester = payload.get('requester')
            self.starts[identifier] = {
                'label': self.invocation_label(payload.get('invocation_payload')),
                'event': sequence, 'direct': payload.get('model_visible_call_id'),
                'cell': requester.get('runtime_cell_id') if isinstance(requester,dict) else None}
        elif kind == 'tool_call_runtime_ended':
            identifier = payload.get('tool_call_id')
            if isinstance(identifier,str) and identifier:
                self.ends[identifier].append(payload.get('status'))

    def finish(self, calls, omissions):
        by_parent = defaultdict(list)
        labels, outcomes = Counter(), Counter()
        unresolved = self.missing_start_ids
        early = 0
        for identifier, op in self.starts.items():
            links = set(self.cells.get(op['cell'], ())) if isinstance(op['cell'],str) else set()
            if isinstance(op['direct'],str) and op['direct']:
                links.add(op['direct'])
            parent = next(iter(links)) if len(links)==1 else None
            ends = self.ends[identifier]
            valid_id = identifier not in self.invalid_start_ids
            label = op['label'] if valid_id else 'unknown'
            status = ends[0] if valid_id and len(ends)==1 and ends[0] in OUTCOMES else 'unknown'
            labels[label] += 1
            outcomes[status] += 1
            if parent not in self.parents or not valid_id:
                unresolved += 1
                continue
            before = op['event'] < self.parents[parent]
            early += before
            by_parent[parent].append(dict(label=label,status=status,event=op['event'],started_before_parent=before))

        orphan_ends = len(self.ends.keys() - self.starts.keys())
        incomplete = bool(unresolved or orphan_ends or 'incomplete_rollout' in omissions)
        groups = {group:dict(parents=0, deliveries=0, known_delivered_tokens=0,
                             unknown_deliveries=0, missing_deliveries=0) for group in GROUPS}
        records = []
        for identity, call in calls.items():
            operations = by_parent[identity]
            kinds = {op['label'] for op in operations}
            if incomplete or 'unknown' in kinds:
                group = 'unknown'
            elif not kinds:
                group = 'unmatched'
            elif 'shell' in kinds:
                group = 'mixed' if len(kinds)>1 else 'shell_only'
            else:
                group = 'astrograph_only'
            bucket = groups[group]
            bucket['parents'] += 1
            deliveries = [dict(**delivery,event=self.requests[delivery['request']]) for delivery in call['deliveries']]
            bucket['deliveries'] += len(deliveries)
            bucket['missing_deliveries'] += not deliveries
            for delivery in deliveries:
                if delivery['part_tokens'] is None:
                    bucket['unknown_deliveries'] += 1
                else:
                    bucket['known_delivered_tokens'] += sum(delivery['part_tokens'])
            records.append(dict(ordinal=call['call'], request=call['request'], event=self.parents[identity],
                                group=group, deliveries=deliveries, operations=operations, missing_delivery=not deliveries))
        unknown = groups['unknown']
        for delivery in self.unlinked_deliveries:
            unknown['deliveries'] += 1
            if delivery['part_tokens'] is None:
                unknown['unknown_deliveries'] += 1
            else:
                unknown['known_delivered_tokens'] += sum(delivery['part_tokens'])

        missing_inputs = sorted(omissions.intersection({'request_input','incomplete_rollout'}))
        for bucket in groups.values():
            bucket['partial'] = bool(missing_inputs or bucket['unknown_deliveries'] or bucket['missing_deliveries'])
            bucket['delivered_tokens'] = None if bucket['partial'] else bucket['known_delivered_tokens']
        return dict(schema_version=1, parents=records, groups=groups,
                    operations={key:labels[key] for key in LABELS},
                    outcomes={key:outcomes[key] for key in OUTCOMES},
                    unresolved_operations=unresolved, starts_without_ids=self.missing_start_ids,
                    duplicate_start_ids=len(self.invalid_start_ids), orphan_terminal_ids=orphan_ends,
                    root_rollout_complete='incomplete_rollout' not in omissions,
                    source_grounding=None,
                    unlinked_deliveries=self.unlinked_deliveries, delivery_coverage_omissions=missing_inputs,
                    starts_before_parent=early,
                    invocation_payloads_sha256=self.digest.hexdigest())

def measure(root, count):
    """Augment the unchanged #284 replay and verify both reads saw the same evidence."""
    root = Path(root)
    report = frozen.measure(root, count)
    bundles = [root] if (root/'manifest.json').is_file() else list(root.glob('trace-*'))
    frozen.require(len(bundles)==1)
    bundle, = bundles
    frozen.require(not bundle.is_symlink() and not root.is_symlink())
    manifest = frozen.private_json(bundle/'manifest.json')
    log = bundle/'trace.jsonl'
    frozen.require(not log.is_symlink() and log.is_file())
    state = Attribution(bundle)
    digest = hashlib.sha256()
    with log.open('rb') as stream:
        for seq,line in enumerate(stream,1):
            digest.update(line)
            event = json.loads(line)
            frozen.require(event['seq']==seq and event['rollout_id']==manifest['rollout_id'])
            if event.get('thread_id') not in (None,manifest['root_thread_id']):
                continue
            p = event['payload']
            state.observe(p,seq)
            if p['type']=='inference_started':
                ordinal = len(state.requests)+1
                state.requests[ordinal] = seq
                data = frozen.payload(bundle,p,'request',digest)
                items = data.get('input')
                for item in items if isinstance(items,list) else ():
                    if (item.get('type') in ('function_call_output','custom_tool_call_output')
                            and item.get('call_id') not in state.parents):
                        state.unlinked_deliveries.append(dict(request=ordinal,event=seq,
                            part_tokens=frozen.result_parts(item.get('output'),count)))
            elif p['type']=='inference_completed':
                data = frozen.payload(bundle,p,'response',digest)
                items = data.get('output_items')
                for item in items if isinstance(items,list) else ():
                    if item.get('type') in ('function_call','custom_tool_call'):
                        state.parents[item['call_id']] = seq
    frozen.require(digest.hexdigest()==report['evidence_sha256'])
    calls = dict(zip(state.parents,report['calls'],strict=True))
    report['runtime_attribution'] = state.finish(calls,set(report['omissions']))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    replay = parser.add_subparsers(dest='action',required=True).add_parser('replay')
    replay.add_argument('directory',type=Path)
    args = parser.parse_args()
    try:
        import tiktoken
        frozen.require(version('tiktoken')==frozen.TOKENIZER_VERSION)
        encoder = tiktoken.get_encoding(frozen.ENCODING)
        report = measure(args.directory,lambda text:len(encoder.encode_ordinary(text)))
        report.update(tokenizer='tiktoken',tokenizer_version=frozen.TOKENIZER_VERSION,encoding=frozen.ENCODING)
        print(json.dumps({'portable':report,'native':None},indent=2))
        return 0
    except (OSError,ValueError,KeyError,TypeError,AttributeError,ImportError,RuntimeError):
        print('Runtime attribution unavailable: invalid evidence or tokenizer.',file=sys.stderr)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
