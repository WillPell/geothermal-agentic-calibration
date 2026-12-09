r"""Observed vs modelled downhole temperature per well (matplotlib PNG).
usage: python scripts\plot_downhole.py <calibrated_run_folder> [out.png]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from calib_lib import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

run = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(run)), 'downhole_temperature_comparison.png')
L = read_lines(DAT); idx = sections(L); el = parse_eleme(L, idx)
obs = load_obs(el)
wl = json.load(open(os.path.join(BASE, r"Models\TE14515\gTE14515_wells.json")))
base = parse_save(BASE_SAVE); cal = parse_save(os.path.join(run, NAME + '.SAVE'))

def prof(sv, w):
    p = sorted(((model_T(sv[b['block']]), el[b['block']]['z']) for b in wl[w]['Blocks'] if b['block'] in sv and b['block'] in el), key=lambda t: -t[1])
    return [t for t, _ in p], [z for _, z in p]

names = sorted(wl, key=lambda x: int(x.split('-')[1]))
fig, axs = plt.subplots(2, 5, figsize=(20, 9), sharex=True, sharey=True)
for ax, w in zip(axs.flat, names):
    n = int(w.split('-')[1])
    f = os.path.join(BASE, r"Data\Data_dat", ("Wel10" if n == 10 else "Well%d" % n) + "_downhole_temperature.dat")
    d = [(float(a.split()[0]), float(a.split()[1])) for a in open(f) if len(a.split()) >= 2]
    ax.plot(*prof(base, w), color='tab:blue', label='baseline model')
    ax.plot(*prof(cal, w), color='tab:red', label='calibrated model')
    ax.scatter([t for t, _ in d], [z for _, z in d], c='k', s=14, label='measured', zorder=3)
    r = [model_T(cal[o['block']]) - o['T'] for o in obs if o['well'] == w and o['block'] in cal]
    ax.set_title('%s  (RMS %.0f °C)' % (w, rms(r))); ax.grid(alpha=.3)
for ax in axs[1]: ax.set_xlabel('Temperature (°C)')
for ax in axs[:, 0]: ax.set_ylabel('Elevation (m)')
axs[0, 0].legend(loc='lower right')
fig.suptitle('Downhole temperature: measured vs model (%s)' % os.path.basename(run))
fig.tight_layout(); fig.savefig(out, dpi=110); print('wrote', out)
