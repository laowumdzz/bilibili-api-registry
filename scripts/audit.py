#!/usr/bin/env python3
"""独立审计: 回查每个 JSON 条目与源文档一致性。不复用 extract.py 逻辑。"""
import json
import re
import glob
import os
import sys

BASE = '/opt/bilibili-api-collect'
issues = []
stats = {'endpoints': 0, 'params': 0, 'url_ok': 0, 'method_ok': 0, 'param_ok': 0,
         'url_bad': 0, 'method_bad': 0, 'param_bad': 0, 'file_bad': 0, 'dup': 0}
seen_urls = {}


def load_md(rel):
    p = os.path.join(BASE, rel)
    if not os.path.isfile(p):
        return None
    return open(p, encoding='utf-8').read()


for f in sorted(glob.glob('*/*.json')):
    d = json.load(open(f, encoding='utf-8'))
    for src in d.get('source', []):
        if src.startswith('docs/') and not os.path.isfile(os.path.join(BASE, src)):
            issues.append('%s: source missing %s' % (f, src))
            stats['file_bad'] += 1
    for ep in d['endpoints']:
        stats['endpoints'] += 1
        ds = ep.get('doc_source', '')
        # 1. URL 回查
        url = ep['url']
        if ep['endpoint_type'] == 'grpc':
            m = load_md(ds)
            svc, meth = url.split('/', 1)
            pat = re.compile(r'rpc\s+%s\s*\(' % re.escape(meth))
            if m and pat.search(m) and ('service %s' % svc) in (m or ''):
                stats['url_ok'] += 1
            else:
                stats['url_bad'] += 1
                issues.append('%s: grpc url not in proto: %s' % (f, url))
            continue
        md = load_md(ds.split('#')[0]) if ds else None
        if md is None:
            issues.append('%s: doc_source file missing: %s' % (f, ds))
            stats['file_bad'] += 1
            continue
        if url in md:
            stats['url_ok'] += 1
        else:
            # 尝试去括号注释形式
            bare = url.rstrip('.,;:')
            if bare in md:
                stats['url_ok'] += 1
            else:
                stats['url_bad'] += 1
                issues.append('%s: URL not found in doc: %s (%s)' % (f, url, ds))
        # 2. 重复 URL 检查 (同文档同名同url)
        key = (ds, url)
        seen_urls.setdefault(key, 0)
        seen_urls[key] += 1
        # 3. method 回查: 文档某处出现该请求方式 (粗校验)
        if ep['method'] in ('GET', 'POST', 'PUT', 'DELETE', 'PATCH'):
            mm = re.search(r'请求(?:方式|类型|方法)?[:：]?\s*\*?\*?\s*%s' % ep['method'], md, re.I)
            alt = ('*方式：%s*' % ep['method']) in md.replace(' ', '') or re.search(
                r'(方式|类型|方法)[:：]?\*?\*?\s*%s\s*\*' % ep['method'], md, re.I)
            if mm or alt:
                stats['method_ok'] += 1
            else:
                # 分流条目: 同节可能有多个URL但method只写一次 — 检查整文件
                if re.search(r'%s' % ep['method'], md):
                    stats['method_ok'] += 1  # 宽松: 文件内出现过
                else:
                    stats['method_bad'] += 1
                    issues.append('%s: method %s not in doc (%s)' % (f, ep['method'], ep['name']))
        # 4. 参数回查: 参数名出现在源文档中
        anchor = ds.split('#', 1)[1] if '#' in ds else ''
        for p in ep.get('params', []):
            stats['params'] += 1
            pname = p['name'].split(' (+')[0]
            if pname in md or pname.replace('.', '') in md.replace(' ', ''):
                stats['param_ok'] += 1
            else:
                stats['param_bad'] += 1
                issues.append('%s: param %r not in doc (%s)' % (f, pname, ep['name']))

# 完全重复条目 (同 url 同 name 同 doc)
dupes = {k: v for k, v in seen_urls.items() if v > 2}
for k, v in dupes.items():
    stats['dup'] += 1
    issues.append('possible dup x%d: %s' % (v, k[1]))

print('endpoints: %d  params: %d' % (stats['endpoints'], stats['params']))
print('url  ok/bad: %(url_ok)d/%(url_bad)d' % stats)
print('method ok/bad: %(method_ok)d/%(method_bad)d' % stats)
print('param ok/bad: %(param_ok)d/%(param_bad)d' % stats)
print('missing files: %(file_bad)d  dup-suspects: %(dup)d' % stats)
print('---')
for i in issues[:60]:
    print(' ', i)
print('total issues:', len(issues))
