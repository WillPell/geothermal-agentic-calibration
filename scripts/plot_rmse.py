r"""Plot calibration RMSE (deg C) vs iteration from a campaign's calibration_log.txt.
usage: python scripts\plot_rmse.py <campaign_folder> [out.png]"""
import sys, os, re
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

camp = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(camp, 'rmse_vs_iteration.png')
it, rmse, bias = [], [], []
for line in open(os.path.join(camp, 'calibration_log.txt')):
    m = re.match(r'iter (\d+):? RMS = ([\d.]+)\s+bias = (-?[\d.]+)', line)
    if m:
        it.append(int(m.group(1))); rmse.append(float(m.group(2))); bias.append(float(m.group(3)))
if not it: sys.exit('no iteration lines found in log')

fig, ax = plt.subplots(figsize=(7, 4.5))
ax.plot(it, rmse, 'o-', color='tab:red', label='RMSE')
ax.plot(it, bias, 's--', color='tab:gray', label='mean bias (model - measured)')
for x, y in zip(it, rmse): ax.annotate('%.1f' % y, (x, y), textcoords='offset points', xytext=(0, 7), ha='center', fontsize=8)
ax.axhline(0, color='k', lw=.5)
ax.set_xlabel('Iteration (0 = bottom-layer upflow added, permeabilities unchanged)'); ax.set_ylabel('Temperature misfit (°C)')
ax.set_title('Calibration progress: %s' % os.path.basename(os.path.abspath(camp))); ax.grid(alpha=.3); ax.legend()
fig.tight_layout(); fig.savefig(out, dpi=120); print('wrote', out)
