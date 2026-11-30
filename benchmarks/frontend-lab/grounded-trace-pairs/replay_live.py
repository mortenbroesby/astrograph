"""Reconcile the observed Codex discovery transport alongside the frozen reducer."""
import argparse
import copy
from importlib.metadata import version
import json
from pathlib import Path

import study

AUDIT_CHECKS = ('source_scope', 'source_in_view', 'wrapper_clean', 'tool_inventory_verified',
                'client_binary_verified', 'source_export_verified')


def broker_evidence(inferences, count):
    calls = {}
    observed = 0
    request_types = {'message', 'additional_tools', 'function_call_output',
                     'custom_tool_call_output', 'tool_search_output'}
    for direction, items in inferences:
        study.require(direction in ('request', 'response') and isinstance(items, list), 'unknown broker frame')
        if direction == 'response':
            for item in items:
                kind = item.get('type')
                study.require(isinstance(kind, str), 'unknown response item type')
                if kind in ('function_call', 'custom_tool_call') or not kind.endswith('_call'):
                    continue
                study.require(kind == 'tool_search_call', 'unexpected omitted tool call')
                identity = item['call_id']
                study.require(isinstance(identity, str) and identity and identity not in calls
                              and item['execution'] == 'client' and item['status'] == 'completed'
                              and isinstance(item['arguments'], dict), 'invalid broker invocation')
                rendered = json.dumps(item['arguments'], sort_keys=True, ensure_ascii=False, separators=(',', ':'))
                calls[identity] = dict(argument_tokens=count(rendered), schema_tokens=[])
        else:
            for item in items:
                kind = item.get('type')
                study.require(kind in request_types, 'unknown broker request item')
                if kind != 'tool_search_output':
                    continue
                identity = item['call_id']
                study.require(identity in calls and item['execution'] == 'client' and item['status'] == 'completed'
                              and isinstance(item['tools'], list) and all(isinstance(tool, dict) for tool in item['tools']),
                              'unmatched broker delivery')
                study.require(not calls[identity]['schema_tokens'], 'duplicate broker delivery')
                schemas = [count(json.dumps(tool, sort_keys=True, ensure_ascii=False, separators=(',', ':')))
                           for tool in item['tools']]
                calls[identity]['schema_tokens'].append(schemas)
                observed += 1
    study.require(calls and all(call['schema_tokens'] for call in calls.values()), 'missing broker wire evidence')
    return dict(calls=len(calls), deliveries=observed,
                argument_tokens=sum(call['argument_tokens'] for call in calls.values()),
                delivered_schema_tokens=sum(sum(tokens) for call in calls.values() for tokens in call['schema_tokens']))


def wire_inferences(directory):
    bundle, = (directory / 'traces').glob('trace-*')
    for line in (bundle / 'trace.jsonl').read_bytes().splitlines():
        event = json.loads(line)['payload']
        if event['type'] == 'inference_started':
            request = study.prior_collect.checked_payload(bundle, event['request_payload'], 'inference_request')
            yield 'request', request['input']
        elif event['type'] == 'inference_completed':
            response = study.prior_collect.checked_payload(bundle, event['response_payload'], 'inference_response')
            yield 'response', response['output_items']


def reconcile(private, rows, audit, count):
    modified = copy.deepcopy(rows)
    changed = {}
    for row in modified:
        slot = str(row['slot'])
        portable = row.get('portable')
        if not (type(row['process_status']) is int and row['process_status'] == 0 and
                row['timeout'] is False and row['launched'] and
                row['arm'] != 'native' and portable and portable['omissions'] == ['unsupported_call'] and
                all(audit.get(slot, {}).get(check) is True for check in AUDIT_CHECKS)):
            continue
        directory = private / 'roster' / ('slot-' + slot)
        try:
            broker = broker_evidence(wire_inferences(directory), count)
        except (ValueError, KeyError, TypeError, OSError):
            continue
        row['portable']['reconstructed_broker'] = broker
        row['protocol_verified'] = True
        changed[slot] = broker
    return modified, changed


def summarize_arms(report):
    results = {}
    for arm in (*study.ARMS, 'jcodemunch'):
        rows = [row for row in report['attempts'] if row['arm'] == arm]
        results[arm] = dict(attempts=len(rows), grounded=sum(row['quality']['grounded'] for row in rows),
            tokens=study.rate(rows, 'tokens'), seconds=study.rate(rows, 'seconds'),
            used_astrograph=sum(row['astrograph_calls'] is not None and row['astrograph_calls'] > 0 for row in rows),
            adoption_unknown=sum(row['astrograph_calls'] is None for row in rows))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private', type=Path)
    parser.add_argument('binary', type=Path)
    parser.add_argument('judgments', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    import tiktoken
    study.require(version('tiktoken') == study.visible_tokens.TOKENIZER_VERSION, 'wrong tokenizer')
    encoder = tiktoken.get_encoding(study.visible_tokens.ENCODING)
    root = study.private_directory(args.private)
    study.require(args.output.resolve().is_relative_to(root), 'raw evidence must stay private')
    audit = study.read(root / 'source-audit.json')
    observations = study.collect(root, args.binary.resolve(), encoder)
    votes = study.read(args.judgments)
    baseline = study.report(observations, votes)
    modified, broker = reconcile(root, observations, audit, lambda text: len(encoder.encode_ordinary(text)))
    reconstructed = study.report(modified, votes)
    study.write(args.output, dict(frozen=baseline, frozen_arms=summarize_arms(baseline),
        broker_reconstructed=reconstructed, reconstructed_arms=summarize_arms(reconstructed), broker_evidence=broker))


if __name__ == '__main__':
    main()
