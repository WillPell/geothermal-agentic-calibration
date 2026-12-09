"""Check a run's .dat against the reference .dat: project limits and hard physical constraints.
Reads the .dat itself, not optimiser state, so it catches bugs in your own parameter code.

usage: python -I check_constraints.py <run_folder_or_dat> [--root <repo>] [--json out.json]
         [--log-bound 2] [--qmin 0.5] [--qmax 50] [--h-min J/kg] [--h J/kg] [--layer 69] [--suffix 77]
         [--background-zones 12] [--no-physical]

Project limits (defaults mirror this project's CLAUDE.md; pass flags if yours differ):
  L1 kh multiplier (k1 and k2 together) and kv multiplier (k3) per rock type within 10**[-b, b]
  L2 k1 and k2 scaled by the same factor (kh is one parameter)
  L3 every other ROCKS field unchanged
  L4 reference generators unchanged (rain, background heat): same blocks, types, rates, enthalpies
  L5 added generators: name suffix 77, block in layer 69, MASS, Q in [qmin, qmax] kg/s, one enthalpy for all
     of them, not below the floor (default: liquid at the hottest measured temperature; --h-min overrides),
     and equal to --h if given
  L6 every other section of the .dat unchanged (grid, connections, parameters, boundaries)
Hard physical constraints (rock names decoded with the model's rock-type lookup file; skip with --no-physical):
  P1 a fault rock type is >= its non-fault twin (fault and intersection characters set to '0'), kh and kv
  P2 a clay-cap rock type is <= each background sibling (same name, zone char in --background-zones), kh and kv
Exit status 0 if nothing is violated, 1 otherwise.
"""
import argparse, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_tools import *

ap = argparse.ArgumentParser()
ap.add_argument('run')
ap.add_argument('--root'); ap.add_argument('--json')
ap.add_argument('--log-bound', type=float, default=2.0)
ap.add_argument('--qmin', type=float, default=0.5); ap.add_argument('--qmax', type=float, default=50.0)
ap.add_argument('--h-min', type=float, help='J/kg; default: liquid enthalpy at the hottest measured temperature')
ap.add_argument('--h', type=float, help='J/kg; if given, every added source must use exactly this enthalpy')
ap.add_argument('--layer', default='69'); ap.add_argument('--suffix', default='77')
ap.add_argument('--background-zones', default='12',
                help="zone characters treated as background for the cap rule [assumption: '1','2' are not "
                     "described in the TE14515 lookup legend]")
ap.add_argument('--no-physical', action='store_true')
a = ap.parse_args()
prj = Project(a.root)
dat = a.run if a.run.lower().endswith('.dat') else os.path.join(a.run, prj.name + '.dat')
L1_, i1 = read_dat(prj.dat); L2_, i2 = read_dat(dat)
R0, R = parse_rocks(L1_, i1), parse_rocks(L2_, i2)
TOL = 1e-3  # 4-significant-digit formatting in the .dat
viol = {k: [] for k in ('L1', 'L2', 'L3', 'L4', 'L5', 'L6', 'P1', 'P2')}
mult = {}
for r, d0 in R0.items():
    if r not in R:
        viol['L3'].append('%s missing' % r); continue
    k0, k = d0['k'], R[r]['k']
    f = [k[i] / k0[i] for i in range(3)]
    mult[r] = (f[0], f[2])
    if abs(f[0] / f[1] - 1) > TOL:
        viol['L2'].append('%s k1 x%.4g but k2 x%.4g' % (r, f[0], f[1]))
    for nm, x in (('kh', f[0]), ('kv', f[2])):
        if abs(math.log10(x)) > a.log_bound + 1e-3:
            viol['L1'].append('%s %s x%.4g (log10 %+.3f)' % (r, nm, x, math.log10(x)))
    l0, l = L1_[d0['line']], L2_[R[r]['line']]
    if l0[:30] != l[:30] or l0[60:].rstrip() != l[60:].rstrip():
        viol['L3'].append('%s non-permeability field changed' % r)
for r in R:
    if r not in R0:
        viol['L3'].append('%s added' % r)

G0, G = parse_gener(L1_, i1), parse_gener(L2_, i2)
key = lambda g: (g['block'], g['name'])
g0 = {key(g): g for g in G0}; g1 = {key(g): g for g in G}
for kk, g in g0.items():
    h = g1.get(kk)
    if h is None or h['type'] != g['type'] or abs(h['q'] - g['q']) > TOL * abs(g['q']) or \
            abs(h['h'] - g['h']) > TOL * max(abs(g['h']), 1):
        viol['L4'].append('reference generator %s %s changed or removed' % kk)
added = [g for kk, g in g1.items() if kk not in g0]
if a.h_min is None:
    Tmax, wmax, zmax = hottest_measured(prj)
    a.h_min = h_from_liquid_t(Tmax) * 1e3
    floor_src = 'liquid at the hottest measured %.1f C (%s, %g mRL)' % (Tmax, wmax, zmax)
else:
    floor_src = '--h-min'
for g in added:
    bad = []
    if not g['name'].endswith(a.suffix): bad.append('name not *%s' % a.suffix)
    if not g['block'].endswith(a.layer): bad.append('block not in layer %s' % a.layer)
    if g['type'] != 'MASS': bad.append('type %s' % g['type'])
    if not (a.qmin * (1 - TOL) <= g['q'] <= a.qmax * (1 + TOL)): bad.append('Q %.4g outside [%g, %g]' % (g['q'], a.qmin, a.qmax))
    if g['h'] < a.h_min * (1 - TOL): bad.append('enthalpy %.4g J/kg below the floor %.4g' % (g['h'], a.h_min))
    if a.h is not None and abs(g['h'] - a.h) > TOL * a.h: bad.append('enthalpy %.4g != %.4g' % (g['h'], a.h))
    if bad:
        viol['L5'].append('%s %s: %s' % (g['block'], g['name'], '; '.join(bad)))
hs = sorted({g['h'] for g in added})
if len(hs) > 1 and (hs[-1] - hs[0]) > TOL * hs[-1]:
    viol['L5'].append('added sources use different enthalpies: %s J/kg' % ', '.join('%.4g' % h for h in hs))

def strip_sections(L, idx, skip):
    order = sorted(idx.items(), key=lambda kv: kv[1]); keep = []
    bounds = [(k, s, (order[j + 1][1] if j + 1 < len(order) else len(L))) for j, (k, s) in enumerate(order)]
    pos = 0
    for k, s, e in bounds:
        keep += L[pos:s]
        if k in skip: keep.append(k)
        else: keep += L[s:e]
        pos = e
    return [l.rstrip() for l in keep + L[pos:]]
A, B = strip_sections(L1_, i1, ('ROCKS', 'GENER')), strip_sections(L2_, i2, ('ROCKS', 'GENER'))
if A != B:
    n = next((i for i, (x, y) in enumerate(zip(A, B)) if x != y), min(len(A), len(B)))
    viol['L6'].append('first difference outside ROCKS/GENER near line %d: %r vs %r'
                      % (n, A[n] if n < len(A) else '<eof>', B[n] if n < len(B) else '<eof>'))

npairs = {'P1': 0, 'P2': 0}
if not a.no_physical:
    rd = json.load(open(prj.rockdict))
    pos = {cat: v['rank'][0] for cat, v in rd.items()}
    capz = [z for z, t in rd['zone']['legend'].items() if 'cap' in t.lower()]
    K = {r: (d['k'][0], d['k'][2]) for r, d in R.items() if not r.startswith('0ATM')}
    def setc(r, cat, c):
        s = list(r); s[pos[cat]] = c; return ''.join(s)
    for r, (h, v) in K.items():
        isfault = r[pos['faults']] != '0'
        iscap = r[pos['zone']] in capz
        if isfault:
            t = setc(setc(r, 'faults', '0'), 'intersections', '0')
            if t in K:
                npairs['P1'] += 1
                bad = [n for n, x, y in (('kh', h, K[t][0]), ('kv', v, K[t][1])) if x < y * (1 - TOL)]
                if bad: viol['P1'].append('%s < twin %s in %s (%.2e/%.2e vs %.2e/%.2e)' % (r, t, ','.join(bad), h, v, *K[t]))
        if iscap:
            for z in a.background_zones:
                s = setc(r, 'zone', z)
                if s in K:
                    npairs['P2'] += 1
                    bad = [n for n, x, y in (('kh', h, K[s][0]), ('kv', v, K[s][1])) if x > y * (1 + TOL)]
                    if bad: viol['P2'].append('%s > background %s in %s (%.2e/%.2e vs %.2e/%.2e)' % (r, s, ','.join(bad), h, v, *K[s]))

labels = dict(L1='multipliers within 10**[-%g, %g]' % (a.log_bound, a.log_bound), L2='k1 and k2 scaled together',
              L3='other ROCKS fields unchanged', L4='reference generators unchanged',
              L5='added upflow: *%s, layer %s, MASS, Q in [%g, %g], one h >= %.0f kJ/kg%s' % (
                  a.suffix, a.layer, a.qmin, a.qmax, a.h_min / 1e3, '' if a.h is None else ', h = %g' % a.h),
              L6='rest of the .dat unchanged', P1='fault >= non-fault twin (%d pairs)' % npairs['P1'],
              P2='cap <= background sibling (%d pairs)' % npairs['P2'])
print('checked', os.path.abspath(dat), 'against', prj.dat)
for k, lab in labels.items():
    if k.startswith('P') and a.no_physical:
        continue
    print('%s %-62s %s' % (k, lab, 'OK' if not viol[k] else '%d VIOLATIONS' % len(viol[k])))
    for s in viol[k][:12]:
        print('     ', s)
    if len(viol[k]) > 12:
        print('      ... %d more' % (len(viol[k]) - 12))
changed = {r: m for r, m in mult.items() if abs(m[0] - 1) > TOL or abs(m[1] - 1) > TOL}
pinned = sorted('%s:%s' % (r, n) for r, m in changed.items() for n, x in zip(('kh', 'kv'), m)
                if abs(abs(math.log10(x)) - a.log_bound) < 0.01)
q = sum(g['q'] for g in added); mw = sum(g['q'] * g['h'] for g in added) / 1e6
print('rock types changed: %d of %d; multipliers at a bound: %d %s' % (len(changed), len(R0), len(pinned), ' '.join(pinned[:20])))
print('added generators: %d, total %.2f kg/s, %.1f MW, enthalpy %s kJ/kg (floor %.0f kJ/kg: %s)'
      % (len(added), q, mw, ', '.join('%.1f' % (h / 1e3) for h in hs) or '-', a.h_min / 1e3, floor_src))
if a.json:
    json.dump(dict(violations=viol, changed=changed, pinned=pinned, added=added, total_kg_s=q, total_MW=mw,
                   enthalpies=hs, h_floor=a.h_min, h_floor_source=floor_src),
              open(a.json, 'w'), indent=1)
sys.exit(1 if any(viol.values()) else 0)
