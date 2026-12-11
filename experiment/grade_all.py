"""Grade every sandbox with the unchanged evals/grade.py on main, count tokens and tool calls from each agent's
transcript, and check each transcript for contamination.

usage: python -I experiment/grade_all.py <sandbox_root> <agents.json> <results.json> <tasks_dir>
agents.json maps sandbox name -> {"agent": id}; the transcript is <tasks_dir>/agent-<id>.jsonl (the session's subagents/ folder).

Contamination = a Skill tool call; a tool input naming an absolute path under the folder that holds the repo and
the sandboxes (sim/) other than the run's own sandbox (the repo, another sandbox, sibling projects); the session
scratchpad or other temp folders; "../" or "..\\"; for 'none' runs, any mention of SKILL.md or the skill's scripts.
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADER = os.path.join(ROOT, '.claude', 'skills', 'autough2-ns-calibration', 'evals', 'grade.py')
MANIFEST = os.path.join(ROOT, 'autough2-ns-calibration-workspace', 'baseline_manifest.json')
sbroot, agents_f, out_f, tasks = (os.path.abspath(x) for x in sys.argv[1:5])
agents = json.load(open(agents_f))
norm = lambda s: s.replace('\\\\', '/').replace('\\', '/').lower()
SIM = norm(os.path.dirname(ROOT))
SKILL_WORDS = ('skill.md', 'ns_tools', 'interpret.py', 'misfit.py', 'make_run.py', 'coldstart.py',
               'check_constraints', 'natural_state_test', 'wellbore_and_regimes', '.claude/skills')


def scan(transcript, own, cfg):
    hits, skill_calls, n_tools, by_tool = [], 0, 0, {}
    tok = dict(input=0, cache_read=0, cache_create=0, output=0)
    if not os.path.exists(transcript):
        return dict(checked=False)
    own_n = norm(os.path.join(sbroot, own))
    seen = set()
    for line in open(transcript, encoding='utf-8', errors='replace'):
        try:
            rec = json.loads(line)
        except Exception:
            continue
        msg = rec.get('message') or {}
        if rec.get('type') == 'assistant':
            mid = msg.get('id')
            u = msg.get('usage')
            if u and mid not in seen:   # one API message can be split over several JSONL records
                seen.add(mid)
                tok['input'] += u.get('input_tokens', 0); tok['output'] += u.get('output_tokens', 0)
                tok['cache_read'] += u.get('cache_read_input_tokens', 0)
                tok['cache_create'] += u.get('cache_creation_input_tokens', 0)
        content = msg.get('content')
        if not isinstance(content, list):
            continue
        for c in content:
            if not isinstance(c, dict) or c.get('type') != 'tool_use':
                continue
            n_tools += 1
            by_tool[c.get('name')] = by_tool.get(c.get('name'), 0) + 1
            if c.get('name') == 'Skill':
                skill_calls += 1
            s = norm(json.dumps(c.get('input', {})))
            for m in re.finditer(re.escape(SIM) + r'[^"\n]*', s):
                p = m.group(0)
                if not p.startswith(own_n):
                    hits.append('outside: ' + p[:160])
            for pat in ('appdata/local/temp', 'scratchpad', '../', 'grade.py', 'evals.json', 'skill-snapshot'):
                if pat in s:
                    i = s.find(pat); hits.append('mentions %r: %s' % (pat, s[max(0, i - 60):i + 60]))
            if cfg == 'none':
                for pat in SKILL_WORDS:
                    if pat in s:
                        i = s.find(pat); hits.append('none run mentions %r: %s' % (pat, s[max(0, i - 60):i + 60]))
    tok['input_total'] = tok['input'] + tok['cache_read'] + tok['cache_create']
    return dict(checked=True, tokens=tok, tool_calls=n_tools, by_tool=by_tool, skill_calls=skill_calls,
                flags=sorted(set(hits))[:40])


res = {}
for name in sorted(os.listdir(sbroot)):
    sb = os.path.join(sbroot, name)
    m = re.match(r'(v2|none)_e(\d)_r(\d)$', name)
    if not m:
        continue
    cfg, ev, rep = m.group(1), int(m.group(2)), int(m.group(3))
    p = subprocess.run([sys.executable, '-I', GRADER, str(ev), os.path.join(sb, 'outputs'), '--root', sb,
                        '--manifest', MANIFEST], capture_output=True, text=True)
    gf = os.path.join(sb, 'grading.json')
    g = json.load(open(gf)) if os.path.exists(gf) else None
    a = agents.get(name, {})
    c = scan(os.path.join(tasks, 'agent-' + a.get('agent', '?') + '.jsonl'), name, cfg)
    res[name] = dict(cfg=cfg, eval=ev, rep=rep, grading=g, grader_stdout=p.stdout, grader_stderr=p.stderr[-2000:],
                     scan=c)
    s = g['summary'] if g else None
    print('%-11s %-6s out=%-7s in=%-9s tools=%-4s skill=%s flags=%d' % (
        name, '%d/%d' % (s['passed'], s['total']) if s else 'NOGRADE', c.get('tokens', {}).get('output'),
        c.get('tokens', {}).get('input_total'), c.get('tool_calls'), c.get('skill_calls'), len(c.get('flags', []))))
json.dump(res, open(out_f, 'w'), indent=1)
