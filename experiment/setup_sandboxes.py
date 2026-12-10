"""Build one isolated sandbox per (skill version, eval, replicate) for the opus-skillv1-v2 experiment.

Each sandbox is a plain copy (no .git) of what an agent needs: baseline/, CLAUDE.md, scripts/, an empty runs/,
an outputs/ folder (the eval's OUT), a junction to the AUTOUGH2 folder, and ONE skill version at
.claude/skills/autough2-ns-calibration/ with its evals/ folder left out (so the agent cannot see the grader).

  v1 = autough2-ns-calibration-workspace/skill-snapshot/SKILL.md (SKILL.md only, as snapshotted)
  v2 = .claude/skills/autough2-ns-calibration/ on main @ 364b059 (SKILL.md + references/ + scripts/)

usage: python -I experiment/setup_sandboxes.py <sandbox_root> [--reps N]
"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, '.claude', 'skills', 'autough2-ns-calibration')
SNAP = os.path.join(ROOT, 'autough2-ns-calibration-workspace', 'skill-snapshot', 'SKILL.md')
TIM = os.path.join(ROOT, 'tim-0.7.2-388-g6536545-develop')

out = os.path.abspath(sys.argv[1])
reps = int(sys.argv[sys.argv.index('--reps') + 1]) if '--reps' in sys.argv else 2
assert os.path.isfile(os.path.join(TIM, '_internal', 'AUTOUGH2.exe')), 'AUTOUGH2.exe missing'

for cfg in ('v1', 'v2'):
    for ev in (1, 2, 3):
        for r in range(1, reps + 1):
            sb = os.path.join(out, '%s_e%d_r%d' % (cfg, ev, r))
            if os.path.exists(sb):
                sys.exit('exists, refusing to overwrite: ' + sb)
            os.makedirs(os.path.join(sb, 'runs')); os.makedirs(os.path.join(sb, 'outputs'))
            shutil.copytree(os.path.join(ROOT, 'baseline'), os.path.join(sb, 'baseline'))
            shutil.copytree(os.path.join(ROOT, 'scripts'), os.path.join(sb, 'scripts'),
                            ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copy2(os.path.join(ROOT, 'CLAUDE.md'), sb)
            dst = os.path.join(sb, '.claude', 'skills', 'autough2-ns-calibration')
            if cfg == 'v1':
                os.makedirs(dst); shutil.copy2(SNAP, os.path.join(dst, 'SKILL.md'))
            else:
                shutil.copytree(SKILL, dst, ignore=shutil.ignore_patterns('evals', '__pycache__'))
            subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(sb, os.path.basename(TIM)), TIM],
                           check=True, capture_output=True)
            print('built', sb)
