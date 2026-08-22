#!/usr/bin/env python3
"""从 grpc_api proto 文件抽取 service/rpc 为 JSON 注册表。"""
import json
import re
import sys
import glob
import os
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))
RPC_RE = re.compile(r'\s*rpc\s+(\w+)\s*\(([\w.]+)\)\s*returns\s*\(([\w.]+)\)')
SVC_RE = re.compile(r'\s*service\s+(\w+)\s*\{')
PKG_RE = re.compile(r'\s*package\s+([\w.]+)')


def extract_proto(path):
    with open(path, encoding='utf-8') as f:
        text = f.read()
    pkg_m = PKG_RE.search(text)
    pkg = pkg_m.group(1) if pkg_m else ''
    endpoints = []
    cur_svc = None
    for line in text.splitlines():
        sm = SVC_RE.match(line)
        if sm:
            cur_svc = sm.group(1)
            continue
        rm = RPC_RE.match(line)
        if rm and cur_svc:
            endpoints.append({
                'name': '%s/%s' % (cur_svc, rm.group(1)),
                'method': 'GRPC',
                'url': '%s/%s' % (cur_svc, rm.group(1)),
                'description': '',
                'endpoint_type': 'grpc',
                'doc_source': os.path.relpath(path, '/opt/bilibili-api-collect'),
                'grpc_package': pkg,
                'request_type': rm.group(2),
                'response_type': rm.group(3),
            })
    return pkg, endpoints


def main():
    base = '/opt/bilibili-api-collect/grpc_api'
    out_dir = '/opt/bilibili-api-collect-api-registry/grpc'
    os.makedirs(out_dir, exist_ok=True)
    # 按顶层分组输出
    groups = {}
    for proto in [p for p in glob.glob(base + "/**/*.proto", recursive=True) if os.path.isfile(p)]:
        pkg, eps = extract_proto(proto)
        if not eps:
            continue
        top = os.path.relpath(proto, base).split(os.sep)[0]
        groups.setdefault(top, []).append((proto, pkg, eps))
    for top, items in sorted(groups.items()):
        all_eps = []
        sources = []
        for proto, pkg, eps in sorted(items):
            sources.append(os.path.relpath(proto, base))
            all_eps.extend(eps)
        # 细分: bilibili 组按 grpc package 拆文件
        if top == 'bilibili' and len(all_eps) > 50:
            by_pkg = {}
            for proto, pkg, eps in items:
                short = pkg or 'nopkg'
                by_pkg.setdefault(short, []).extend(eps)
            for pkg, eps in sorted(by_pkg.items()):
                fname = pkg.replace('.', '_') + '.json'
                out = {
                    'category': 'grpc',
                    'subtopic': pkg,
                    'source': ['grpc_api/' + os.path.relpath(p, base) for p, _, _ in items],
                    'generated_at': datetime.now(TZ).isoformat(timespec='seconds'),
                    'endpoints': eps,
                }
                with open(os.path.join(out_dir, fname), 'w', encoding='utf-8') as f:
                    json.dump(out, f, ensure_ascii=False, indent=2)
                print('%s: %d rpc' % (pkg, len(eps)))
            continue
        out = {
            'category': 'grpc',
            'subtopic': top,
            'source': ['grpc_api/' + s for s in sources],
            'generated_at': datetime.now(TZ).isoformat(timespec='seconds'),
            'endpoints': all_eps,
        }
        path = os.path.join(out_dir, top + '.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print('%s: %d rpc' % (top, len(all_eps)))


if __name__ == '__main__':
    main()
