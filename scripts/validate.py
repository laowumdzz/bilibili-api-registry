#!/usr/bin/env python3
import json, sys, glob

total_ep, total_files = 0, 0
issues = []
for f in sorted(glob.glob(sys.argv[1] if len(sys.argv) > 1 else '*/*.json')):
    total_files += 1
    d = json.load(open(f, encoding='utf-8'))
    for key in ('category', 'source', 'endpoints'):
        if key not in d:
            issues.append(f'{f}: missing {key}')
    for ep in d['endpoints']:
        total_ep += 1
        for k in ('name', 'method', 'url', 'endpoint_type', 'doc_source'):
            if not ep.get(k):
                issues.append(f"{f}: {ep.get('name','?')} missing/empty {k}")
                continue
        if ep['endpoint_type'] == 'grpc':
            import re as _re
            if not _re.match(r'^[A-Za-z0-9_.]+/[A-Za-z0-9_]+$', ep['url']):
                issues.append('%s: %s bad grpc url %s' % (f, ep['name'], ep['url'][:50]))
        elif not ep['url'].startswith(('http', 'ws')):
            issues.append(f"{f}: {ep['name']} bad url {ep['url'][:50]}")
        for p in ep.get('params', []):
            if p['type'] == 'unknown':
                pass  # allowed but counted below
print(f"files: {total_files}, endpoints: {total_ep}")
uk = sum(1 for f in glob.glob('*/*.json') for ep in json.load(open(f))['endpoints'] for p in ep.get('params',[]) if p['type']=='unknown')
other = sum(1 for f in glob.glob('*/*.json') for ep in json.load(open(f))['endpoints'] if ep['method']=='OTHER')
print(f"params with unknown type: {uk}, endpoints with method OTHER: {other}")
if issues:
    print('ISSUES:')
    for i in issues[:30]: print(' ', i)
    sys.exit(1)
print('all valid')
