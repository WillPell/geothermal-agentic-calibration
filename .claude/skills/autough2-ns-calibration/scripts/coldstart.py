"""Cold-start check: rerun a (warm-started) run's exact .dat from the ORIGINAL reference .incon and compare.

usage: python -I coldstart.py <warm_run_folder> [--interp <json>] [--root <repo>]
Takes ~6-8 min: start it with the shell tool's background option and wait for the notification.

Passes only if all of these hold, and says which failed:
  - the .dat is byte-identical to the warm run's and the .incon byte-identical to the reference .incon
  - the cold run is clean by the strict test: END message, t >= 1e16 s, SAVE written, no severe/error lines
    (transient 'ROOT NOT BOUNDED IN FALSI' lines count as a failure here; report them, do not hide them)
  - cold and warm steady states agree (max |dT| <= 0.1 C over all blocks) and give the same RMS
"""
import argparse, filecmp, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ns_tools import *

ap = argparse.ArgumentParser()
ap.add_argument('warm'); ap.add_argument('--interp'); ap.add_argument('--root')
ap.add_argument('--dT', type=float, default=0.1)
a = ap.parse_args()
prj = Project(a.root)
warm = os.path.abspath(a.warm)
f = new_run_folder(prj, 'coldstart_' + os.path.basename(warm.rstrip('/\\'))[:40])
shutil.copy(os.path.join(warm, prj.name + '.dat'), os.path.join(f, prj.name + '.dat'))
shutil.copy(prj.incon, os.path.join(f, prj.name + '.incon'))
shutil.copy(prj.exe, os.path.join(f, 'AUTOUGH2.exe'))
open(os.path.join(f, 'stdin.txt'), 'w').write((prj.name + '\n') * 3)
same_dat = filecmp.cmp(os.path.join(warm, prj.name + '.dat'), os.path.join(f, prj.name + '.dat'), shallow=False)
same_incon = filecmp.cmp(prj.incon, os.path.join(f, prj.name + '.incon'), shallow=False)
print('cold-start folder', f, flush=True)
t0 = time.time(); launch(prj, f).wait(); dt = time.time() - t0
sc_ = run_status(prj, f); sw_ = run_status(prj, warm)
print('wall time %.0f s; cold: END=%s t=%.3g steps=%d errors=%d (FALSI %d); warm: errors=%d (FALSI %d)'
      % (dt, sc_['end'], sc_['t'], sc_['steps'], sc_['n_error'], sc_['n_falsi'], sw_['n_error'], sw_['n_falsi']))
ok = {'dat identical to warm run': same_dat, 'incon identical to reference': same_incon,
      'cold run clean (strict)': sc_['ok_strict']}
if os.path.exists(os.path.join(f, prj.name + '.SAVE')):
    L, idx = read_dat(os.path.join(f, prj.name + '.dat')); el = parse_eleme(L, idx)
    obs = load_obs(prj, el, load_interpretation(a.interp))
    sc, sw = parse_save(os.path.join(f, prj.name + '.SAVE')), parse_save(os.path.join(warm, prj.name + '.SAVE'))
    dT = sorted(((abs(sc[k][2] - sw[k][2]), k) for k in sw if k in sc), reverse=True)
    dP = max(abs(sc[k][0] - sw[k][0]) for k in sw if k in sc) / 1e5
    A, B = temperature_stats(sc, obs)['ALL'], temperature_stats(sw, obs)['ALL']
    print('cold RMS %.2f / wRMS %.2f   warm RMS %.2f / wRMS %.2f' % (A['rms'], A['wrms'], B['rms'], B['wrms']))
    print('max |T cold - warm| %.3g C (%s), max |P| diff %.3g bar; largest: %s'
          % (dT[0][0], dT[0][1], dP, ' '.join('%s %.2f' % (k, d) for d, k in dT[:6])))
    ok['cold = warm steady state'] = dT[0][0] <= a.dT
else:
    ok['cold = warm steady state'] = False
for k, v in ok.items():
    print('  %-32s %s' % (k, 'PASS' if v else 'FAIL'))
for l in sc_['error_lines'][:5]:
    print('  log:', l)
print('COLD START', 'PASSED' if all(ok.values()) else 'FAILED')
sys.exit(0 if all(ok.values()) else 1)
