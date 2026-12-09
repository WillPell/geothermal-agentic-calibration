"""Build one forward run from a parameter file, check it against the limits, run AUTOUGH2, report.

usage: python -I make_run.py <params.json> --label <label> [--incon <SAVE or .incon>] [--interp <json>]
                             [--no-run] [--force] [--root <repo>]

params.json (multipliers on the REFERENCE model, not on a previous run):
  {"kh": {"N0021": 3.0, ...},          # scales k1 and k2 of that rock type
   "kv": {"BC021": 10.0, ...},         # scales k3
   "upflow": {"ary69": 12.5, ...},     # layer-69 MASS sources <col>77, kg/s
   "h": 1.25e6}                         # upflow enthalpy, J/kg, one value for all sources; required with
                                        # upflow (no default: choose it from the data and record why)
Expand any rock-type groups to rock names yourself and keep the expansion in the file, so the run folder
records exactly what was run.

Creates runs/<timestamp>_<label>/ with the .dat, .incon, exe, stdin.txt and params.json, runs
check_constraints.py on the .dat first (refuses on any violation unless --force), then runs AUTOUGH2 to the end
(a cold start takes ~6-8 min: start this with the shell tool's background option) and prints misfit.py's report.
--incon: a previous run's .SAVE for a warm start (converted to INCON) or an .incon; default is the reference
.incon, i.e. a cold start.
"""
import argparse, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ns_tools import *

ap = argparse.ArgumentParser()
ap.add_argument('params'); ap.add_argument('--label', required=True)
ap.add_argument('--incon'); ap.add_argument('--interp'); ap.add_argument('--root')
ap.add_argument('--no-run', action='store_true'); ap.add_argument('--force', action='store_true')
a = ap.parse_args()
prj = Project(a.root)
p = json.load(open(a.params))
L, idx = read_dat(prj.dat)
if p.get('upflow') and 'h' not in p:
    sys.exit('params file has upflow but no "h" (upflow enthalpy, J/kg): choose it from the data and add it')
new = edit_dat(L, idx, p.get('kh'), p.get('kv'), p.get('upflow'), p.get('h'))
f = new_run_folder(prj, a.label)
prep_run(prj, f, new, os.path.abspath(a.incon) if a.incon else prj.incon)
json.dump(dict(p, incon=os.path.abspath(a.incon) if a.incon else prj.incon), open(os.path.join(f, 'params.json'), 'w'), indent=1)
print('run folder', f, flush=True)
root_arg = ['--root', prj.root]
chk = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'check_constraints.py'), f] + root_arg)
if chk.returncode and not a.force:
    sys.exit('constraint check failed: not running (fix the parameters, or --force to run anyway and say so)')
if a.no_run:
    sys.exit(0)
t0 = time.time()
launch(prj, f).wait()
print('AUTOUGH2 finished in %.0f s' % (time.time() - t0), flush=True)
cmd = [sys.executable, '-I', os.path.join(HERE, 'misfit.py'), f] + root_arg
if a.interp:
    cmd += ['--interp', a.interp]
subprocess.run(cmd)
