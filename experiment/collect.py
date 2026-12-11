"""Copy what each run left into experiment/runs/<run>/ so the sandboxes can be deleted.

Per sandbox: outputs/ (OUT, as graded, incl. any report.md restored from the agent's reply), grading.json,
scratch/ (the agent's own scripts), and per run folder under runs/: small text files (json/txt/md/py),
the log cut to head 40 + tail 60 lines + every error/severe/FALSI line, and the dat's GENER and ROCKS differences
from the reference .dat (the 4.5 MB .dat itself, SAVE, LISTING, H5 and incon are not kept).

usage: python -I experiment/collect.py <sandbox_root>
"""
import difflib, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(os.path.dirname(HERE), 'baseline', 'Teaching_Model_3D', 'Teaching_Model_3D', 'Models',
                   'TE14515', 'NaturalState', 'TE14515_NS_000.dat')
ref = open(REF, encoding='latin-1').read().splitlines()
root = os.path.abspath(sys.argv[1]); dst_root = os.path.join(HERE, 'runs')
for name in sorted(os.listdir(root)):
    sb = os.path.join(root, name); dst = os.path.join(dst_root, name)
    if not re.match(r'(v2|none)_e\d_r\d$', name):
        continue
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(sb, 'outputs'), os.path.join(dst, 'outputs'))
    shutil.copytree(os.path.join(sb, 'scratch'), os.path.join(dst, 'scratch'),
                    ignore=shutil.ignore_patterns('__pycache__', '*.SAVE', '*.H5', '*.LISTING', '*.incon', '*.dat'))
    if os.path.exists(os.path.join(sb, 'grading.json')):
        shutil.copy2(os.path.join(sb, 'grading.json'), dst)
    for rf in sorted(os.listdir(os.path.join(sb, 'runs'))):
        src = os.path.join(sb, 'runs', rf); out = os.path.join(dst, 'runs', rf); os.makedirs(out)
        for f in os.listdir(src):
            p = os.path.join(src, f)
            if not os.path.isfile(p):
                continue
            ext = os.path.splitext(f)[1].lower()
            if ext in ('.json', '.txt', '.md', '.py', '.csv') and os.path.getsize(p) < 500_000:
                shutil.copy2(p, out)
            elif ext == '.log':
                L = open(p, encoding='latin-1').read().splitlines()
                bad = [l for l in L[40:-60] if re.search(r'error|severe|falsi', l, re.I)]
                open(os.path.join(out, f + '.excerpt'), 'w').write('\n'.join(
                    L[:40] + ['... %d lines; error/severe/FALSI lines in between: %d ...' % (len(L), len(bad))] + bad
                    + ['...'] + L[-60:]) + '\n')
            elif ext == '.dat' and f.startswith('TE14515'):
                d = open(p, encoding='latin-1').read().splitlines()
                diff = list(difflib.unified_diff(ref, d, 'reference.dat', f, n=0, lineterm=''))
                open(os.path.join(out, f + '.diff_vs_reference'), 'w').write('\n'.join(diff) + '\n')
    print('collected', name)
