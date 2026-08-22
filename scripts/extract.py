#!/usr/bin/env python3
import json
import re
import sys
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))
METHOD_RE = re.compile(r'(?:请求)?(?:方式|类型|方法)[:：]?\s*(GET|POST|PUT|DELETE|PATCH)', re.I)
TYPE_MAP = {'字符串': 'str', '数字': 'num', '数字型': 'num', '布尔': 'bool',
            '数组': 'array', '对象': 'object', '整数': 'num',
            'int': 'num', 'float': 'num', 'str': 'str', 'num': 'num',
            'bool': 'bool', 'array': 'array', 'object': 'object',
            'list': 'array', 'dict': 'object',
            'boll': 'bool', 'bol': 'bool', 'boolean': 'bool', 'nums': 'array', 'strs': 'array', 'obj': 'object', 'string': 'str', 'strings': 'str', 'number': 'num',
            'strin': 'str', 'json': 'object', 'date / string': 'str', 'date': 'str', 'file': 'str'}


def parse_params(table_lines):
    params = []
    if not table_lines:
        return params
    header = [c.strip().lower() for c in table_lines[0].strip('|').split('|')]
    idx = {'name': None, 'type': None, 'desc': None, 'required': None, 'note': None}
    for i, h in enumerate(header):
        if ('参数名' in h or '字段名' in h or '名称' in h) and idx['name'] is None:
            idx['name'] = i
        elif ('类型' in h) and idx['type'] is None:
            idx['type'] = i
        elif ('内容' in h) and idx['desc'] is None:
            idx['desc'] = i
        elif ('必要' in h or '必填' in h) and idx['required'] is None:
            idx['required'] = i
        elif ('备注' in h) and idx['note'] is None:
            idx['note'] = i
    if idx['name'] is None:
        return params
    ncols = len(header)
    for line in table_lines[2:]:
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) < ncols:
            cells += [''] * (ncols - len(cells))
        name = cells[idx['name']]
        if not name or name == '-':
            continue
        if name.count('.') > 1:
            parts = name.split('.')
            name = '.'.join(parts[:2]) + ' (+%d nested)' % (len(parts) - 2)
        raw_type = cells[idx['type']] if idx['type'] is not None else ''
        if '或' in raw_type or '/' in raw_type:
            raw_type = raw_type.split('或')[0].split('/')[0].strip()
        raw_l = raw_type.lower()
        if raw_l.endswith('[]') or raw_l.startswith('array'):
            ptype = 'array'
        elif raw_l in ('file', 'base64'):
            ptype = 'str'
        else:
            ptype = TYPE_MAP.get(raw_l, 'unknown')
        # 参数级覆写: 文档类型列残缺但语义明确
        OVERRIDE = {'update_baseline': 'str', 'dynamic_id': 'str', 'offset': 'num',
                    'pn': 'num', 'ps': 'num', 'is_only_self': 'num', 'topic_id': 'num',
                    'mission_id': 'num', 'site': 'num', 'resources': 'array'}
        if ptype == 'unknown' and name in OVERRIDE:
            ptype = OVERRIDE[name]
        if ptype == 'unknown':
            ptype = 'unknown' if raw_type else 'str'
        req_raw = cells[idx['required']] if idx['required'] is not None else ''
        req_txt = req_raw + '必填'
        required = ('必要' in req_txt) and ('不必要' not in req_raw) and ('非必要' not in req_raw) and ('不必填' not in req_raw)
        p = {
            'name': name,
            'type': ptype,
            'required': required,
            'description': cells[idx['desc']] if idx['desc'] is not None else '',
        }
        note = cells[idx['note']] if idx['note'] is not None else ''
        if note:
            p['note'] = note
        params.append(p)
    return params


def extract(md_path, category, subtopic):
    with open(md_path, encoding='utf-8') as f:
        text = f.read()
    lines = text.split(chr(10))
    endpoints = []
    cur = None
    in_response = False
    sec = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if line.startswith('## ') or line.startswith('### '):
            sec += 1
            if cur:
                endpoints.append(cur)
            cur = {
                'name': line.lstrip('#').strip(),
                'method': 'OTHER',
                'url': '',
                'description': '',
                'endpoint_type': 'rest',
                'doc_source': 'docs/%s/%s.md' % (category, subtopic),
                '_tables': [],
                'sec': sec,
            }
            in_response = False
        elif line.startswith('## '):
            if cur:
                endpoints.append(cur)
                cur = None
            section = line[3:].strip()
            in_response = False
        elif cur is not None:
            m = re.match(r'^~{0,2}>?\s*<?(https?://[^\s<>]+|wss?://[^\s<>]+?)(\s*\(.*?\))?>?\s*~{0,2}$', s)
            if m and s.startswith('~~'):
                i += 1
                continue
            if m:
                url = m.group(1).rstrip('.,;:')
                if url != cur['url']:
                    if cur['url']:
                        # 多URL节: 旧条目收尾, 开新条目
                        endpoints.append(cur)
                        cur = {
                            'name': cur['name'],
                            'method': 'OTHER',
                            'url': '',
                            'description': cur.get('description', ''),
                            'endpoint_type': 'rest',
                            'doc_source': cur['doc_source'],
                            '_tables': [],
                            'sec': sec,
                        }
                    cur['url'] = url
                    if m.group(2):
                        cur.setdefault('notes', m.group(2).strip(' ()'))
                if url.startswith('ws') and url != cur['url']:
                    pass
                if m.group(1).startswith('ws'):
                    cur['endpoint_type'] = 'websocket'
                    cur['method'] = 'WS'
                i += 1
                continue
            mm = METHOD_RE.search(s.replace('*', '').replace('请求类型', '请求方式'))
            if mm:
                cur['method'] = mm.group(1).upper()
                i += 1
                continue
            if 'json回复' in s or ('回复' in s and s.endswith('：')):
                in_response = True
            # 认证/鉴权信息捕获
            if ('认证方式' in s or '鉴权方式' in s or '授权方式' in s) and len(s) < 120:
                cur.setdefault('notes', '')
                note = s.replace('**', '').strip()
                cur['notes'] = (cur['notes'] + '; ' + note).strip('; ') if cur['notes'] else note
            if s.startswith('|') and not in_response and ('参数' in s or '字段' in s):
                tbl = [s]
                j = i + 1
                while j < len(lines) and lines[j].strip().startswith('|'):
                    tbl.append(lines[j].strip())
                    j += 1
                parsed = parse_params(tbl)
                if parsed:
                    cur['_tables'].append(parsed)
                i = j
                continue
        i += 1
    if cur:
        endpoints.append(cur)
    # 同一 section 的多 URL 分流条目共享 method
    sec_method = {}
    for ep in endpoints:
        m = ep.get('method')
        if m and m != 'OTHER':
            sec_method.setdefault(ep['sec'], m)
    for ep in endpoints:
        if ep.get('method') == 'OTHER' and ep['sec'] in sec_method:
            ep['method'] = sec_method[ep['sec']]
    result = []
    for ep in endpoints:
        ep.pop('sec', None)
        tables = ep.pop('_tables', [])
        merged = []
        for t in tables:
            merged.extend(t)
        ep['params'] = merged
        if ep['url']:
            ep['doc_source'] = 'docs/%s/%s.md#%s' % (category, subtopic, ep['name'])
            result.append(ep)
    return {
        'category': category,
        'subtopic': subtopic,
        'source': ['docs/%s/%s.md' % (category, subtopic)],
        'generated_at': datetime.now(TZ).isoformat(timespec='seconds'),
        'endpoints': result,
    }


if __name__ == '__main__':
    md, cat, sub = sys.argv[1], sys.argv[2], sys.argv[3]
    out = extract(md, cat, sub)
    if len(sys.argv) > 4:
        with open(sys.argv[4], 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print('%d endpoints -> %s' % (len(out['endpoints']), sys.argv[4]))
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2))
