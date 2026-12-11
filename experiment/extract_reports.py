"""Pull files an agent returned as text (between ===BEGIN <name>=== and ===END <name>===) out of its final hand-back
in the transcript, verbatim, into experiment/returned_reports/<run>_<name> and into the sandbox's OUT (only if
OUT has no such file).

usage: python -I experiment/extract_reports.py <sandbox_root> <agents.json> <tasks_dir>
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sbroot, agents_f, tasks = sys.argv[1:4]
dst = os.path.join(HERE, 'returned_reports'); os.makedirs(dst, exist_ok=True)
PAT = re.compile(r'^===BEGIN (\S+)===\n(.*?)\n===END \1===', re.S | re.M)


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)


for name, a in json.load(open(agents_f)).items():
    t = os.path.join(tasks, 'agent-' + a['agent'] + '.jsonl')
    if not os.path.exists(t):
        print(name, 'no transcript'); continue
    found = {}
    for line in open(t, encoding='utf-8', errors='replace'):
        try:
            rec = json.loads(line)
        except Exception:
            continue
        if rec.get('type') != 'assistant':
            continue
        for s in strings((rec.get('message') or {}).get('content')):
            for m in PAT.finditer(s.replace('\r\n', '\n')):
                found[m.group(1)] = m.group(2) + '\n'      # last occurrence = final hand-back
    for fn, body in found.items():
        open(os.path.join(dst, '%s_%s' % (name, fn)), 'w', encoding='utf-8', newline='\n').write(body)
        out = os.path.join(sbroot, name, 'outputs', fn)
        state = 'exists in OUT, not overwritten' if os.path.exists(out) else 'saved into OUT'
        if not os.path.exists(out):
            open(out, 'w', encoding='utf-8', newline='\n').write(body)
        print(name, fn, len(body), 'chars;', state)
    if not found:
        print(name, 'nothing returned as text')
