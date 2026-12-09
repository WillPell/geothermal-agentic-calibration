"""Report one finished run: status, temperature RMS (unweighted and weighted, total and per well), feed-zone
pressure misfit, upflow total in kg/s and MW, hot two-phase blocks. Optionally plot profiles.

usage: python -I misfit.py <run_folder> [--interp <campaign>/interpretation.json] [--plot out.png]
                           [--compare <other_run_folder>] [--json out.json] [--root <repo>]

Unweighted RMS: every observation point that maps to a model block (wells-file mapping, model T = block X3).
Weighted RMS: skill default point weights x natural-state confidence from interpretation.json. Without
--interp every well counts as confidence 'high' and no isothermal sections are known; the report says so.
"""
import argparse, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_tools import *

ap = argparse.ArgumentParser()
ap.add_argument('run')
ap.add_argument('--interp')
ap.add_argument('--plot')
ap.add_argument('--compare')
ap.add_argument('--json')
ap.add_argument('--root')
a = ap.parse_args()
prj = Project(a.root)
run = os.path.abspath(a.run)
st = run_status(prj, run)
L, idx = read_dat(os.path.join(run, prj.name + '.dat')); el = parse_eleme(L, idx)
interp = load_interpretation(a.interp)
obs = load_obs(prj, el, interp)
sv = parse_save(os.path.join(run, prj.name + '.SAVE'))
ts = temperature_stats(sv, obs)
fp = feed_pressures(prj, sv, interp)
up = upflow_summary(L, idx)
two = [b for b, v in sv.items() if v[1] > 10.0 and el.get(b, {}).get('rock') != '0ATM1']
hot2 = [b for b in two if sv[b][2] > 110.0]

print('run', run)
print('status: %s; strict pass=%s (END=%s, t=%.3g s, steps %d, %d error lines of which %d FALSI)'
      % ('OK' if st['ok_strict'] else 'NOT CLEAN', st['ok_strict'], st['end'], st['t'], st['steps'],
         st['n_error'], st['n_falsi']))
for l in st['error_lines'][:3]:
    print('   ', l)
nw = len({o['well'] for o in obs})
print('Temperature RMS, all %d mapped points, %d wells, wells-file mapping: unweighted %.2f C, weighted %.2f C, '
      'bias %+.2f C%s' % (ts['ALL']['n'], nw, ts['ALL']['rms'], ts['ALL']['wrms'], ts['ALL']['bias'],
                          '' if interp else '  [weighted uses confidence 1.0 for every well: no --interp]'))
if ts['ALL']['n_unmapped']:
    print('  %d observation points have no model block and are skipped' % ts['ALL']['n_unmapped'])
print('  %-8s %7s %7s %7s %4s' % ('well', 'RMS', 'wRMS', 'bias', 'n'))
for w, s in ts.items():
    if w != 'ALL':
        print('  %-8s %7.2f %7.2f %+7.2f %4d' % (w, s['rms'], s['wrms'], s['bias'], s['n']))
if fp:
    u = math.sqrt(sum((p['model'] - p['obs']) ** 2 for p in fp) / len(fp))
    sw = sum(p['w'] for p in fp)
    wr = math.sqrt(sum(p['w'] * (p['model'] - p['obs']) ** 2 for p in fp) / sw)
    print('Feed-zone pressure RMS (%d feeds): unweighted %.2f bar, weighted %.2f bar' % (len(fp), u, wr))
    print('   ' + '  '.join('%s@%g %+.1f' % (p['well'].replace('WELL-', 'W'), p['z'], p['model'] - p['obs'])
                            for p in fp))
print('Upflow (suffix 77): %d sources, %.2f kg/s, %.1f MW: %s' % (
    len(up['sources']), up['total_kg_s'], up['total_MW'],
    ' '.join('%s=%.2f kg/s@%.0f kJ/kg' % (b, q, h / 1e3) for b, q, h in up['sources'])))
print('Two-phase blocks: %d (incl. vadose near-surface); hot (T > 110 C): %d %s' % (len(two), len(hot2), hot2[:15]))

if a.json:
    json.dump(dict(run=run, status=st, temperature=ts, feed_pressure=fp, upflow=up, hot_two_phase=hot2,
                   weighted_with_interp=bool(interp)), open(a.json, 'w'), indent=1, default=str)

if a.plot:
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    wm = prj.wells_map(); wells = [w for w in ts if w != 'ALL']
    cmp_sv = parse_save(os.path.join(a.compare, prj.name + '.SAVE')) if a.compare else None
    ncol = 5; nrow = (len(wells) + ncol - 1) // ncol
    fig, axs = plt.subplots(nrow, ncol, figsize=(4 * ncol, 4.5 * nrow), sharex=True, sharey=True, squeeze=False)
    for ax, w in zip(axs.flat, wells):
        def prof(s):
            p = sorted(((s[b['block']][2], 0.5 * sum(b['interval'])) for b in wm[w]['Blocks'] if b['block'] in s),
                       key=lambda t: -t[1])
            return [t for t, _ in p], [z for _, z in p]
        if cmp_sv:
            ax.plot(*prof(cmp_sv), color='tab:blue', label='compare')
        ax.plot(*prof(sv), color='tab:red', label='this run')
        oo = [o for o in obs if o['well'] == w]
        ax.scatter([o['T'] for o in oo], [o['z'] for o in oo], c=[o['w'] for o in oo], cmap='Greys', vmin=-0.3,
                   vmax=1, s=14, edgecolors='k', linewidths=.3, zorder=3, label='measured (shade = weight)')
        ax.set_title('%s RMS %.1f / w %.1f' % (w, ts[w]['rms'], ts[w]['wrms'])); ax.grid(alpha=.3)
    for ax in axs[-1]:
        ax.set_xlabel('Temperature (C)')
    for ax in axs[:, 0]:
        ax.set_ylabel('Elevation (mRL)')
    axs[0, 0].legend(loc='lower left', fontsize=7)
    fig.suptitle('%s  RMS %.1f C (weighted %.1f), upflow %.1f MW' % (os.path.basename(run), ts['ALL']['rms'],
                                                                    ts['ALL']['wrms'], up['total_MW']))
    fig.tight_layout(); fig.savefig(a.plot, dpi=100)
    print('wrote', a.plot)
