"""Grade every sandbox with the unchanged evals/grade.py and check each agent transcript for contamination.

usage: python -I experiment/grade_all.py <sandbox_root> <agents.json> <results.json>
agents.json maps sandbox name -> {"transcript": path to the subagent JSONL, "tokens": int, "seconds": float}.

Contamination = a Skill tool call, or a tool input that names a path in the repo outside the run's own sandbox
(another sandbox, the main repo's .claude/ or evals/, the skill snapshot).
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADER = os.path.join(ROOT, '.claude', 'skills', 'autough2-ns-calibration', 'evals', 'grade.py')
MANIFEST = os.path.join(ROOT, 'autough2-ns-calibration-workspace', 'baseline_manifest.json')
sbroot, agents_f, out_f = (os.path.abspath(x) for x in sys.argv[1:4])
agents = json.load(open(agents_f))
TASKS = sys.argv[4] if len(sys.argv) > 4 else None   # folder holding <agent id>.output transcripts
for v in agents.values():
    if 'transcript' not in v and TASKS and 'agent' in v:
        v['transcript'] = os.path.join(TASKS, 'agent-' + v['agent'] + '.jsonl')
norm = lambda s: s.replace('\\\\', '/').replace('\\', '/').lower()
REPO = norm(ROOT)


def contamination(transcript, own):
    hits, skill_calls, n_tools = [], 0, 0
    tok = dict(input=0, cache_read=0, cache_create=0, output=0)
    if not transcript or not os.path.exists(transcript):
        return dict(checked=False)
    own_n = norm(os.path.join(sbroot, own))
    for line in open(transcript, encoding='utf-8', errors='replace'):
        try:
            rec = json.loads(line)
        except Exception:
            continue
        u = (rec.get('message') or {}).get('usage') if rec.get('type') == 'assistant' else None
        if u:
            tok['input'] += u.get('input_tokens', 0); tok['output'] += u.get('output_tokens', 0)
            tok['cache_read'] += u.get('cache_read_input_tokens', 0)
            tok['cache_create'] += u.get('cache_creation_input_tokens', 0)
        content = (rec.get('message') or {}).get('content')
        if not isinstance(content, list):
            continue
        for c in content:
            if not isinstance(c, dict) or c.get('type') != 'tool_use':
                continue
            n_tools += 1
            if c.get('name') == 'Skill':
                skill_calls += 1
            s = norm(json.dumps(c.get('input', {})))
            for m in re.finditer(re.escape(REPO) + r'[^"\s]*', s):
                p = m.group(0)
                if not p.startswith(own_n):
                    hits.append(p[:160])
            for pat in ('skill-snapshot', 'grade.py', 'evals.json', '../'):
                if pat in s:
                    hits.append('mentions %r: %s' % (pat, s[max(0, s.find(pat) - 60):s.find(pat) + 60]))
    return dict(checked=True, tokens=tok, tool_calls=n_tools, skill_calls=skill_calls, outside_paths=sorted(set(hits))[:20])


res = {}
for name in sorted(os.listdir(sbroot)):
    sb = os.path.join(sbroot, name)
    m = re.match(r'(v\d)_e(\d)_r(\d)$', name)
    if not m:
        continue
    cfg, ev, rep = m.group(1), int(m.group(2)), int(m.group(3))
    p = subprocess.run([sys.executable, '-I', GRADER, str(ev), os.path.join(sb, 'outputs'), '--root', sb,
                        '--manifest', MANIFEST], capture_output=True, text=True)
    g = json.load(open(os.path.join(sb, 'grading.json'))) if os.path.exists(os.path.join(sb, 'grading.json')) else None
    a = agents.get(name, {})
    res[name] = dict(cfg=cfg, eval=ev, rep=rep, grading=g, grader_stdout=p.stdout, grader_stderr=p.stderr[-2000:],
                     tokens=a.get('tokens'), seconds=a.get('seconds'),
                     contamination=contamination(a.get('transcript'), name))
    s = g['summary'] if g else None
    print('%-8s %s  %s  tok=%s  t=%s  %s' % (name, '%d/%d' % (s['passed'], s['total']) if s else 'NO GRADING',
                                            '', a.get('tokens'), a.get('seconds'),
                                            res[name]['contamination']))
json.dump(res, open(out_f, 'w'), indent=1)
