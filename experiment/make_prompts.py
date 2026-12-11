"""Fill prompt_template.txt for every sandbox. usage: python -I experiment/make_prompts.py <sandbox_root> <out.json>"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
evals = {e['id']: e['prompt'] for e in json.load(open(os.path.join(
    ROOT, '.claude', 'skills', 'autough2-ns-calibration', 'evals', 'evals.json')))['evals']}
tpl = open(os.path.join(HERE, 'prompt_template.txt'), encoding='utf-8').read()
lines = json.load(open(os.path.join(HERE, 'skill_lines.json')))
root = os.path.abspath(sys.argv[1]); out = {}
for cfg in ('v2', 'none'):
    for ev in (1, 2, 3):
        for r in (1, 2):
            name = '%s_e%d_r%d' % (cfg, ev, r); sb = os.path.join(root, name)
            out[name] = tpl.replace('{SKILL_LINE}', lines[cfg]).replace('{SB}', sb).replace('{PROMPT}', evals[ev]).strip()
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), indent=1)
