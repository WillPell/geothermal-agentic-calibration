"""Build one isolated sandbox per (config, eval, replicate) for the opus-skillv2-vs-none experiment.

Each sandbox is a plain copy (no .git) of what an agent needs: baseline/, CLAUDE.md, scripts/, an empty runs/,
an outputs/ folder (the eval's OUT), a scratch/ folder for the agent's temporary files, and a junction to the
AUTOUGH2 folder.

  v2   = .claude/skills/autough2-ns-calibration/ on main (SKILL.md + references/ + scripts/), evals/ left out
  none = no .claude/ folder at all

Sandboxes are built OUTSIDE the repo (e.g. ..\\sandboxes\\v2_vs_none) so no relative path from a sandbox lands in it.

usage: python -I experiment/setup_sandboxes.py <sandbox_root> [--reps N]
"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, '.claude', 'skills', 'autough2-ns-calibration')
TIM = os.path.join(ROOT, 'tim-0.7.2-388-g6536545-develop')

out = os.path.abspath(sys.argv[1])
assert not out.lower().startswith(ROOT.lower() + os.sep), 'sandbox root must be outside the repo'
reps = int(sys.argv[sys.argv.index('--reps') + 1]) if '--reps' in sys.argv else 2
assert os.path.isfile(os.path.join(TIM, '_internal', 'AUTOUGH2.exe')), 'AUTOUGH2.exe missing'

for cfg in ('v2', 'none'):
    for ev in (1, 2, 3):
        for r in range(1, reps + 1):
            sb = os.path.join(out, '%s_e%d_r%d' % (cfg, ev, r))
            if os.path.exists(sb):
                sys.exit('exists, refusing to overwrite: ' + sb)
            for d in ('runs', 'outputs', 'scratch'):
                os.makedirs(os.path.join(sb, d))
            shutil.copytree(os.path.join(ROOT, 'baseline'), os.path.join(sb, 'baseline'))
            shutil.copytree(os.path.join(ROOT, 'scripts'), os.path.join(sb, 'scripts'),
                            ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copy2(os.path.join(ROOT, 'CLAUDE.md'), sb)
            if cfg == 'v2':
                shutil.copytree(SKILL, os.path.join(sb, '.claude', 'skills', 'autough2-ns-calibration'),
                                ignore=shutil.ignore_patterns('evals', '__pycache__'))
            subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(sb, os.path.basename(TIM)), TIM],
                           check=True, capture_output=True)
            print('built', sb)
