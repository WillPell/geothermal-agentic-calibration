"""Data-interpretation tables for the natural-state calibration (numbers only; you write the interpretation).

usage: python -I interpret.py <out_folder> [--root <repo>] [--gauge-tol 0.15]

Writes into <out_folder>:
  interpretation_tables.txt  human-readable evidence: Data_dat cross-check, production/injection start dates,
                             gauge test, feed-zone pressure trend and tolerance, per-well casing shoe, isothermal
                             open-hole sections, inversions, boiling margin (IAPWS-IF97), regime, DRAFT verdict
  interpretation.json        per-well draft verdict, confidence, regime, isothermal sections, shoe, feeds.
                             misfit.py reads 'confidence' and 'isothermal_open_hole' for the weighted RMS.
The verdicts are a first pass of references/natural_state_test.md. Read the evidence, overrule where the
rules miss something (and say why in data_interpretation.md), and edit 'confidence' in the JSON to match.
"""
import argparse, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_tools import *

ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--root')
ap.add_argument('--gauge-tol', type=float, default=0.15, help='bar; reading precision for the gauge test')
ap.add_argument('--iso-span', type=float, default=300.0)
ap.add_argument('--iso-dT', type=float, default=5.0)
a = ap.parse_args()
prj = Project(a.root)
os.makedirs(a.out, exist_ok=True)
out = []


def P(*s):
    line = ' '.join(str(x) for x in s); print(line); out.append(line)


W = {w: well_static(prj, w) for w in prj.well_names()}
wm = prj.wells_map()
L, idx = read_dat(prj.dat); el = parse_eleme(L, idx)

# ---- 1 cross-check Data_dat (plain columns) against Data_json
P('== 1. Data_dat vs Data_json temperature (cross-check only)')
ddir = os.path.join(os.path.dirname(prj.data_json), 'Data_dat')
for w, ws in W.items():
    n = re.sub(r'\D', '', w)
    cands = [f for f in os.listdir(ddir) if f.lower().endswith('_downhole_temperature.dat')
             and re.sub(r'\D', '', f.split('_')[0]) == n] if os.path.isdir(ddir) else []
    if not cands:
        P('%-8s no Data_dat file found' % w); continue
    dd = sorted(((float(l.split()[1]), float(l.split()[0])) for l in open(os.path.join(ddir, cands[0]))
                 if len(l.split()) >= 2), key=lambda t: -t[0])
    same = len(dd) == len(ws['T']) and all(abs(x[0] - y[0]) < 1e-6 and abs(x[1] - y[1]) < 1e-6
                                           for x, y in zip(dd, ws['T']))
    P('%-8s json %d pts, %s %d pts, identical=%s' % (w, len(ws['T']), cands[0], len(dd), same))

# ---- 2 mapping
P('\n== 2. Observation-to-block mapping (wells file is the authority)')
nmiss = 0
for w, ws in W.items():
    blks = [block_at(wm[w], z) for z, _ in ws['T']]
    none = sum(b is None for b in blks); notin = sum(b is not None and b not in el for b in blks)
    nmiss += none + notin
    P('%-8s %d points: %d no block (above surface), %d block not in model' % (w, len(blks), none, notin))
rocks_obs = sorted({el[block_at(wm[w], z)]['rock'] for w, ws in W.items() for z, _ in ws['T']
                    if block_at(wm[w], z) in el})
P('rock types containing an observation point: %d: %s' % (len(rocks_obs), ' '.join(rocks_obs)))

# ---- 3 production / injection history (only to test whether surveys are natural state)
P('\n== 3. Production / injection start dates')
starts = {}
for w, ws in W.items():
    d = ws['d']
    for key in ('Production_Mass_Flow', 'Injection_Mass_Flow'):
        data = d.get(key, {}).get('Data', {})
        nz = [ddate(k) for k, v in data.items() if v and float(v) > 0]
        if nz:
            starts.setdefault(w, []).append((key.split('_')[0].lower(), min(nz)))
field_start = min((s for v in starts.values() for _, s in v), default=None)
for w, ws in W.items():
    P('%-8s survey %s; %s' % (w, ws['tdate'], ', '.join('%s from %s' % (k, s) for k, s in starts.get(w, []))
                               or 'no production/injection record'))
P('field first production/injection:', field_start)

# ---- 4 gauge test
P('\n== 4. Gauge test: survey pressure at gauge elevation vs FIRST gauge reading (tol %.2f bar)' % a.gauge_tol)
gauge = {}
for w, ws in W.items():
    for zs, g in ws['d'].get('Transient_Pressure', {}).items():
        z = float(zs); dates = sorted(g['Data'], key=ddate); first = dates[0]; g0 = g['Data'][first]
        ps = interp_profile(ws['P'], z)
        pre = field_start is None or ddate(first) <= field_start
        hit = abs(ps - g0) <= a.gauge_tol
        gauge[w] = dict(z=z, first=first, g0=g0, survey=ps, diff=ps - g0, preprod=pre, hit=hit and pre)
        P('%-8s gauge %g mRL, first reading %s = %.2f bar (%s); survey %.2f; diff %+.2f -> %s'
          % (w, z, first, g0, 'pre-production' if pre else 'AFTER field production start', ps, ps - g0,
             'MATCH' if hit and pre else ('miss' if pre else 'not a pre-production reading')))

# ---- 5 feed-zone pressure trend
P('\n== 5. Feed-zone pressures and trend of gauge-verified wells')
fz = []
for w, ws in W.items():
    for top, bot, q, *_ in ws['feeds']:
        zm = 0.5 * (top + bot)
        fz.append(dict(well=w, z=zm, P=interp_profile(ws['P'], zm), T=interp_profile(ws['T'], zm), q=q))
ver = [f for f in fz if gauge.get(f['well'], {}).get('hit') and f['P'] == f['P']]
trend = None
if len({f['z'] for f in ver}) >= 2:
    zs = [f['z'] for f in ver]; ps = [f['P'] for f in ver]
    mz, mp = sum(zs) / len(zs), sum(ps) / len(ps)
    b = sum((z - mz) * (p - mp) for z, p in zip(zs, ps)) / sum((z - mz) ** 2 for z in zs)
    c = mp - b * mz
    rr = math.sqrt(sum((p - (c + b * z)) ** 2 for z, p in zip(zs, ps)) / len(zs))
    tol = max(3.0, 2 * rr)
    trend = (c, b, tol)
    P('verified wells %s; P = %.2f %+.5f*z bar (%.3f bar/100 m), residual rms %.2f, tolerance %.2f bar'
      % (sorted({f['well'] for f in ver}), c, b, -100 * b, rr, tol))
else:
    P('fewer than 2 gauge-verified feed-zone elevations: no trend, use judgement (see natural_state_test.md)')
for f in fz:
    f['resid'] = f['P'] - (trend[0] + trend[1] * f['z']) if trend else float('nan')
    f['on'] = abs(f['resid']) <= trend[2] if trend else None
    P('  %-8s z %7.1f P %6.1f T %6.1f %-9s resid %+6.2f %s' % (f['well'], f['z'], f['P'], f['T'], f['q'],
                                                           f['resid'], {True: 'ON', False: 'OFF'}.get(f['on'], '')))

# ---- 6 profiles
P('\n== 6. Profiles: shoe, isothermal open hole (>= %g m within %g C), inversion, boiling margin, regime'
  % (a.iso_span, a.iso_dT))
for w, ws in W.items():
    T, Pp, shoe = ws['T'], ws['P'], ws['shoe']
    Tmax = max(t for _, t in T); zTmax = [z for z, t in T if t == Tmax]
    run, inv, inv_at = -1e9, 0.0, None
    for z, t in T:
        if run - t > inv:
            inv, inv_at = run - t, z
        run = max(run, t)
    bm = []
    for z, t in T:
        p = interp_profile(Pp, z) if Pp else float('nan')
        if p == p and p >= 1.5:
            bm.append((z, tsat(p * 1e5) - t))
    minbm = min(bm, key=lambda x: x[1]) if bm else None
    if minbm and minbm[1] <= 1.0:
        reg = 'two-phase'
    elif Tmax < 100:
        reg = 'recharge/downflow'
    elif inv >= 10:
        reg = 'outflow'
    elif Tmax >= 200 and inv < 3:
        reg = 'upflow'
    else:
        reg = 'conductive'
    oh = [(z, t) for z, t in T if shoe is None or z < shoe]
    iso, i = [], 0
    while i < len(oh):
        j = i
        while j + 1 < len(oh) and max(t for _, t in oh[i:j + 2]) - min(t for _, t in oh[i:j + 2]) <= a.iso_dT:
            j += 1
        if oh[i][0] - oh[j][0] >= a.iso_span:
            iso.append((oh[i][0], oh[j][0])); i = j + 1
        else:
            i += 1
    ws.update(Tmax=Tmax, zTmax=zTmax, inv=inv, inv_at=inv_at, minbm=minbm, regime=reg, iso=iso)
    P('%-8s wellhead %5.0f shoe %s Tmax %.1f at %s; inversion %.1f C at %s; min boiling margin %s; regime %s; '
      'isothermal open hole %s' % (w, ws['whz'], shoe, Tmax, zTmax, inv, inv_at,
                                   '%.1f C at %g' % (minbm[1], minbm[0]) if minbm else '-', reg, iso or 'none'))
    P('   T: ' + ' '.join('%g:%.0f' % (z, t) for z, t in T))

# ---- 7 draft verdicts
P('\n== 7. DRAFT natural-state verdict (first matching row of references/natural_state_test.md) - review it')
res = {}
for w, ws in W.items():
    d = ws['d']; g = gauge.get(w)
    inj = d.get('Injection_Enthalpy', {}).get('Data', {})
    h_inj = sorted(inj.items(), key=lambda kv: ddate(kv[0]))[0][1] if inj else None
    T_inj = t_from_liquid_h(h_inj) if h_inj else None
    feeds_w = [f for f in fz if f['well'] == w]
    on = [f['on'] for f in feeds_w if f['on'] is not None]
    # injectate enters the formation at the feed zones, so compare it with the survey temperature there
    # (the hottest feed); fall back to the well's Tmax only if the well has no feed-zone temperature
    feedT = [f['T'] for f in feeds_w if f['T'] == f['T']]
    T_form, where = (max(feedT), 'feed-zone') if feedT else (ws['Tmax'], 'Tmax (no feed-zone T)')
    hotter = T_inj is not None and T_form > T_inj
    if g and g['hit']:
        v, c, why = 'natural state', 'high', 'survey matches first pre-production gauge (%+.2f bar)' % g['diff']
    elif T_inj is not None and hotter:
        v, c, why = 'probably natural state at best', 'low', \
            'injector: formation %s T %.0f C hotter than injectate ~%.0f C (%.0f kJ/kg), cooling could be hidden' \
            % (where, T_form, T_inj, h_inj)
    elif on and all(on):
        v, c = 'probably natural state', 'medium'
        why = ('gauge misses (%+.2f bar) but ' % g['diff'] if g and g['preprod'] else
               'gauge starts after production; ' if g else 'no gauge; ') + 'all feeds on the verified trend'
        if T_inj is not None:
            why += '; injector with formation %s T %.0f C colder than injectate (~%.0f C) - check for an ' \
                   'injectate-temperature isothermal section' % (where, T_form, T_inj)
    elif on:
        v, c, why = 'possibly disturbed', 'low', 'feed-zone pressure off the trend (%s)' % ', '.join(
            '%+.1f bar at %g' % (f['resid'], f['z']) for f in feeds_w if f['on'] is False)
    else:
        v, c, why = 'undetermined', 'low', 'no gauge-verified trend or no feed-zone pressure: decide by hand'
    res[w] = dict(verdict=v, confidence=c, evidence=why, regime=ws['regime'], Tmax=ws['Tmax'],
                  max_inversion=ws['inv'], min_boiling_margin=ws['minbm'], casing_shoe=ws['shoe'],
                  wellhead=ws['whz'], isothermal_open_hole=ws['iso'], feeds=ws['feeds'],
                  gauge=g, injectate_T=T_inj, formation_T_vs_injectate=T_form if T_inj is not None else None)
    P('%-8s %-32s %-6s %s' % (w, v, c, why))
confs = {r['confidence'] for r in res.values()}
if len(confs) == 1:
    P('NOTE: every well has the same confidence, so the confidence factor does not change the weighted RMS.')
P('\nThe JSON is a draft. Profile signatures of injection or production (an isothermal section near the '
  'injectate temperature, a cooled feed) are not tested automatically: look at the profiles.')

json.dump(dict(note='draft from interpret.py; review and edit confidence before use', trend=trend,
               field_first_production=str(field_start), wells=res),
          open(os.path.join(a.out, 'interpretation.json'), 'w'), indent=1, default=str)
open(os.path.join(a.out, 'interpretation_tables.txt'), 'w').write('\n'.join(out) + '\n')
print('\nwrote', os.path.join(a.out, 'interpretation_tables.txt'), 'and interpretation.json')
