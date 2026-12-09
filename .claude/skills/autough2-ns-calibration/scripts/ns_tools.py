"""Shared helpers for AUTOUGH2 natural-state calibration (used by the other scripts in this folder).

Import from a script elsewhere:
    import sys; sys.path.insert(0, r'<repo>/.claude/skills/autough2-ns-calibration/scripts')
    from ns_tools import *

Paths default to the TE14515 project layout (see CLAUDE.md); Project(root) finds the repo root by walking up
from the current folder until it sees a `baseline` folder. Pass root= explicitly if that fails.
Nothing here writes outside `runs/` or the folder you name.
"""
import ast, collections, datetime, json, math, os, re, shutil, subprocess

# ---------------------------------------------------------------- project layout

DEFAULT_LAYOUT = dict(
    base=r"baseline/Teaching_Model_3D/Teaching_Model_3D",
    dat=r"Models/TE14515/NaturalState/TE14515_NS_000.dat",
    incon=r"Models/TE14515/NaturalState/TE14515_NS_000.incon",
    wells=r"Models/TE14515/gTE14515_wells.json",
    rockdict=r"Models/TE14515/gTE14515_dict_rocktype.json",
    data_json=r"Data/Data_json",
    exe=r"tim-0.7.2-388-g6536545-develop/_internal/AUTOUGH2.exe",
    name="TE14515_NS_000",
)


def find_root(start=None):
    d = os.path.abspath(start or os.getcwd())
    while True:
        if os.path.isdir(os.path.join(d, 'baseline')):
            return d
        up = os.path.dirname(d)
        if up == d:
            raise FileNotFoundError('no folder with a baseline/ subfolder above %s; pass --root' % start)
        d = up


class Project:
    def __init__(self, root=None, **over):
        self.root = os.path.abspath(root) if root else find_root()
        lay = dict(DEFAULT_LAYOUT, **over)
        self.base = os.path.join(self.root, lay['base'])
        self.dat = os.path.join(self.base, lay['dat'])
        self.incon = os.path.join(self.base, lay['incon'])
        self.wells = os.path.join(self.base, lay['wells'])
        self.rockdict = os.path.join(self.base, lay['rockdict'])
        self.data_json = os.path.join(self.base, lay['data_json'])
        self.exe = os.path.join(self.root, lay['exe'])
        self.name = lay['name']
        self.runs = os.path.join(self.root, 'runs')

    def well_names(self):
        return sorted(json.load(open(self.wells)), key=lambda w: int(re.sub(r'\D', '', w) or 0))

    def well_data(self, w):
        return json.load(open(os.path.join(self.data_json, '%s_data.json' % w)))

    def wells_map(self):
        return json.load(open(self.wells))


# ---------------------------------------------------------------- number parsing

_FNUM = re.compile(r'^([+-]?\d*\.?\d*)([+-]\d+)$')


def ffloat(s):
    """float() that also reads AUTOUGH2's Fortran style with no E, e.g. '0.18998493707799-108'."""
    s = s.strip()
    try:
        return float(s)
    except ValueError:
        m = _FNUM.match(s)
        if m:
            return float(m.group(1) + 'e' + m.group(2))
        raise


def lit(s):
    """Well-file list entries are strings like "[top, bottom, 'HIGH']"."""
    return ast.literal_eval(s) if isinstance(s, str) else s


def ddate(s):
    """'dd/mm/yyyy' -> date."""
    return datetime.datetime.strptime(s, '%d/%m/%Y').date()


# ---------------------------------------------------------------- .dat / SAVE

SECTIONS = ('ROCKS', 'PARAM', 'RPCAP', 'LINEQ', 'MULTI', 'ELEME', 'CONNE', 'GENER', 'INCON', 'ENDCY')


def read_dat(path):
    L = open(path).read().split('\n')
    idx = {}
    for i, l in enumerate(L):
        k = l.strip()
        if k in SECTIONS and k not in idx:
            idx[k] = i
    return L, idx


def parse_rocks(L, idx):
    """{name: dict(line=i, k=[k1,k2,k3])}; permeabilities are columns 31-60."""
    d = collections.OrderedDict()
    for i in range(idx['ROCKS'] + 1, idx['PARAM']):
        l = L[i]
        if l[:5].strip() and not l.startswith(' ') and len(l) >= 60:
            d[l[:5]] = dict(line=i, k=[ffloat(l[30:40]), ffloat(l[40:50]), ffloat(l[50:60])])
    return d


def parse_eleme(L, idx):
    out = collections.OrderedDict()
    for l in L[idx['ELEME'] + 1: idx['CONNE']]:
        if l.strip():
            out[l[:5]] = dict(rock=l[15:20], vol=ffloat(l[20:30]), x=ffloat(l[50:60]), y=ffloat(l[60:70]),
                              z=ffloat(l[70:80]))
    return out


def parse_gener(L, idx):
    """list of dict(block, name, type, q, h, line)."""
    out = []
    end = min(i for k, i in idx.items() if i > idx['GENER'])
    for i in range(idx['GENER'] + 1, end):
        l = L[i]
        if not l.strip():
            continue
        q = ffloat(l[40:50]) if l[40:50].strip() else 0.0
        h = ffloat(l[50:60]) if l[50:60].strip() else 0.0
        out.append(dict(block=l[:5], name=l[5:10], type=l[35:39].strip(), q=q, h=h, line=i))
    return out


def parse_save(path):
    """{block: (P [Pa], X2, X3)}. For EWA X3 is temperature (degC); X2 is air fraction, or Sg+10 if two-phase."""
    L = [l.rstrip('\r') for l in open(path).read().split('\n')]
    res = {}
    i = 1
    while i + 1 < len(L):
        if L[i].startswith('+++') or not L[i].strip():
            break
        v = L[i + 1]
        res[L[i][:5]] = tuple(ffloat(v[k:k + 20]) for k in (0, 20, 40))
        i += 2
    return res


def make_incon_from_save(src, dst):
    """Warm start: SAVE -> INCON (first line INCON, drop +++ trailer, end with two blank lines)."""
    L = [l.rstrip('\r') for l in open(src).read().split('\n')]
    k = next(i for i, l in enumerate(L) if l.startswith('+++'))
    open(dst, 'w', newline='').write('\n'.join(['INCON'] + L[1:k] + ['', '']))


# ---------------------------------------------------------------- editing

def edit_dat(L, idx, kh=None, kv=None, upflow=None, h=None):
    """Return new .dat lines.
    kh/kv: {rock: multiplier}; kh scales k1 and k2, kv scales k3.
    upflow: {layer-69 block: Q kg/s}; adds MASS sources named <col>77 at enthalpy h (J/kg), which has no default:
    choose it from the data (see h_from_liquid_t and the project's rules)."""
    kh, kv, upflow = kh or {}, kv or {}, upflow or {}
    if upflow and h is None:
        raise ValueError('upflow given without an enthalpy h (J/kg)')
    out = list(L)
    rocks = parse_rocks(L, idx)
    for r in set(kh) | set(kv):
        if r not in rocks:
            raise KeyError('rock type %r not in ROCKS' % r)
        i = rocks[r]['line']; l = out[i]
        k1, k2, k3 = rocks[r]['k']
        a, c = kh.get(r, 1.0), kv.get(r, 1.0)
        out[i] = l[:30] + '%10.4e%10.4e%10.4e' % (k1 * a, k2 * a, k3 * c) + l[60:]
    add = []
    for blk, q in upflow.items():
        if not blk.endswith('69'):
            raise ValueError('upflow block %s is not in layer 69' % blk)
        add.append('%5s%5s%20s%5s%4s %10.3e%10.3e' % (blk, blk[:3] + '77', '0', '', 'MASS', q, h))
    if add:
        end = min(i for k, i in idx.items() if i > idx['GENER'])
        k = end
        while k > idx['GENER'] + 1 and not out[k - 1].strip():
            k -= 1
        out[k:k] = add
    return out


# ---------------------------------------------------------------- running

def new_run_folder(prj, label):
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]
    f = os.path.join(prj.runs, ts + '_' + label)
    os.makedirs(f)
    return f


def prep_run(prj, folder, dat_lines, incon_src):
    """Write .dat, .incon (from a SAVE or an .incon), AUTOUGH2.exe and stdin.txt into folder."""
    if not os.path.exists(prj.exe):
        raise FileNotFoundError(prj.exe)
    open(os.path.join(folder, prj.name + '.dat'), 'w', newline='').write('\n'.join(dat_lines))
    dst = os.path.join(folder, prj.name + '.incon')
    if incon_src.upper().endswith('.SAVE'):
        make_incon_from_save(incon_src, dst)
    else:
        shutil.copy(incon_src, dst)
    shutil.copy(prj.exe, os.path.join(folder, 'AUTOUGH2.exe'))
    open(os.path.join(folder, 'stdin.txt'), 'w').write((prj.name + '\n') * 3)


def launch(prj, folder):
    """Start AUTOUGH2 in folder (non-blocking). Returns the Popen; call .wait() or poll it."""
    fin = open(os.path.join(folder, 'stdin.txt'))
    fout = open(os.path.join(folder, prj.name + '.log'), 'w')
    return subprocess.Popen([os.path.join(folder, 'AUTOUGH2.exe')], stdin=fin, stdout=fout,
                            stderr=subprocess.STDOUT, cwd=folder)


def run_status(prj, folder, tstop=1e16):
    """dict(ok_strict, ok_lenient, end, t, steps, n_error, n_falsi, error_lines).
    ok_strict: END message, final time >= tstop, SAVE written, and no line matching severe|error.
    ok_lenient: the same but ignoring transient 'ROOT NOT BOUNDED IN FALSI' lines (acceptable inside an
    optimiser's Jacobian; never for a reported or cold-start run)."""
    p = os.path.join(folder, prj.name + '.log')
    if not os.path.exists(p):
        return dict(ok_strict=False, ok_lenient=False, end=False, t=0.0, steps=0, n_error=0, n_falsi=0,
                    error_lines=['no log'])
    t = open(p, 'rb').read().decode('latin1')
    end = 'END OF TOUGH2 SIMULATION RUN' in t
    bad = [l.strip() for l in t.splitlines() if re.search(r'severe|error', l, re.I)]
    falsi = [l for l in bad if 'ROOT NOT BOUNDED IN FALSI' in l]
    st = re.findall(r'\(\s*(\d+),\s*\d+\) ST =\s*([0-9.E+\-]+)', t)
    tend = ffloat(st[-1][1]) if st else 0.0
    nstep = int(st[-1][0]) if st else 0
    save = os.path.exists(os.path.join(folder, prj.name + '.SAVE'))
    base_ok = end and save and tend >= 0.99 * tstop
    return dict(ok_strict=base_ok and not bad, ok_lenient=base_ok and len(bad) == len(falsi), end=end, t=tend,
                steps=nstep, n_error=len(bad), n_falsi=len(falsi), error_lines=bad[:10])


# ---------------------------------------------------------------- physics

def tsat(P):
    """IAPWS-IF97 region 4 saturation temperature (degC) from pressure (Pa). NaN above the critical point."""
    if P >= 22.064e6 or P <= 611.2:
        return float('nan')
    n = [0.11670521452767e4, -0.72421316703206e6, -0.17073846940092e2, 0.12020824702470e5, -0.32325550322333e7,
         0.14915108613530e2, -0.48232657361591e4, 0.40511340542057e6, -0.23855557567849, 0.65017534844798e3]
    b = (P / 1e6) ** 0.25
    E = b * b + n[2] * b + n[5]; F = n[0] * b * b + n[3] * b + n[6]; G = n[1] * b * b + n[4] * b + n[7]
    D = 2 * G / (-F - math.sqrt(F * F - 4 * E * G))
    return (n[9] + D - math.sqrt((n[9] + D) ** 2 - 4 * (n[8] + n[9] * D))) / 2 - 273.15


_SAT_LIQ_H = [(0.0, 0.0), (50.0, 209.3), (100.0, 419.1), (150.0, 632.2), (200.0, 852.3), (250.0, 1085.8),
              (275.0, 1210.8), (300.0, 1344.8), (350.0, 1671.2)]   # (degC, kJ/kg), IAPWS saturated liquid


def t_from_liquid_h(h_kJ):
    """Temperature (degC) of saturated liquid with enthalpy h (kJ/kg), interpolated from IAPWS table values.
    Good to ~1 degC; pressure effect on liquid enthalpy is ignored. 1200 kJ/kg -> ~273 degC."""
    for (t1, h1), (t2, h2) in zip(_SAT_LIQ_H, _SAT_LIQ_H[1:]):
        if h1 <= h_kJ <= h2:
            return t1 + (t2 - t1) * (h_kJ - h1) / (h2 - h1)
    return float('nan')


def h_from_liquid_t(T):
    """Enthalpy (kJ/kg) of saturated liquid at T (degC), from the same IAPWS table. 268.7 degC -> ~1179 kJ/kg."""
    for (t1, h1), (t2, h2) in zip(_SAT_LIQ_H, _SAT_LIQ_H[1:]):
        if t1 <= T <= t2:
            return h1 + (h2 - h1) * (T - t1) / (t2 - t1)
    return float('nan')


def hottest_measured(prj):
    """(T degC, well, elevation) of the hottest downhole temperature in the well data."""
    best = None
    for w in prj.well_names():
        for z, t in well_static(prj, w)['T']:
            if best is None or t > best[0]:
                best = (t, w, z)
    return best


# ---------------------------------------------------------------- wells, observations, weights

CONF_FACTOR = {'high': 1.0, 'medium': 0.75, 'low': 0.5}


def interp_profile(prof, z):
    """prof: [(z, v)] sorted by z descending; linear interpolation, NaN outside."""
    for (z1, v1), (z2, v2) in zip(prof, prof[1:]):
        if z2 <= z <= z1:
            return v1 if z1 == z2 else v1 + (v2 - v1) * (z - z1) / (z2 - z1)
    return float('nan')


def block_at(wmap_w, z):
    for b in wmap_w['Blocks']:
        if min(b['interval']) <= z <= max(b['interval']):
            return b['block']
    return None


def well_static(prj, w):
    """Everything about one well that does not depend on the model: profiles, feeds, casing shoe, wellhead."""
    d = prj.well_data(w)
    tdate = list(d['Downhole_Temperature'])[0]
    T = sorted(((float(z), v) for z, v in d['Downhole_Temperature'][tdate]['Data'].items()), key=lambda t: -t[0])
    P = []
    if d.get('Downhole_Pressure'):
        pdate = list(d['Downhole_Pressure'])[0]
        P = sorted(((float(z), v) for z, v in d['Downhole_Pressure'][pdate]['Data'].items()), key=lambda t: -t[0])
    feeds = [lit(x) for x in d.get('Feed_Zones', {}).get('Data', [])]
    design = [lit(x) for x in d.get('Well_Design', {}).get('Data', [])]
    solid = [r for r in design if not r[3]]
    shoe = min(r[1] for r in solid) if solid else None          # bottom of solid casing (mRL)
    track = [lit(x) for x in d['Well_Track']['Data']]
    return dict(well=w, d=d, tdate=tdate, T=T, P=P, feeds=feeds, shoe=shoe, whz=track[0][2])


def column_top_blocks(el, atm_rock='0ATM1'):
    top = {}
    for b, e in el.items():
        if e['rock'] == atm_rock:
            continue
        c = b[:3]
        if c not in top or e['z'] > el[top[c]]['z']:
            top[c] = b
    return set(top.values())


def point_weight(z, blk, el, tops, ws, iso):
    """Skill default temperature weight (before the natural-state confidence factor) and the reason."""
    if blk is None:
        return 0.0, 'above model surface / no block'
    if blk not in el:
        return 0.0, 'block not in model'
    if ws['whz'] - z <= 30 or blk in tops:
        return 0.3, 'near wellhead / top block'
    if any(min(a, b) <= z <= max(a, b) for a, b, *_ in ws['feeds']):
        return 1.0, 'feed zone'
    if ws['shoe'] is not None and z >= ws['shoe']:
        return 0.5, 'behind casing'
    if any(min(a, b) <= z <= max(a, b) for a, b in iso):
        return 0.5, 'open hole isothermal'
    return 0.8, 'open hole'


def load_interpretation(path):
    """interpretation.json written by interpret.py (edit its 'confidence' after review). None if missing."""
    return json.load(open(path)) if path and os.path.exists(path) else None


def load_obs(prj, el, interp=None):
    """Temperature observations from Data_json, mapped with the wells file, with default weights.
    interp: dict from interpretation.json (confidence + isothermal sections per well). Without it every well
    gets confidence 1.0 and no isothermal sections, and the weighted RMS says so."""
    wm = prj.wells_map(); tops = column_top_blocks(el)
    obs = []
    for w in prj.well_names():
        ws = well_static(prj, w)
        wi = (interp or {}).get('wells', {}).get(w, {})
        conf = wi.get('confidence', 'high' if interp is None else None)
        if conf not in CONF_FACTOR:
            raise ValueError('%s: confidence %r not in high/medium/low (fix interpretation.json)' % (w, conf))
        iso = [tuple(x) for x in wi.get('isothermal_open_hole', [])]
        for z, T in ws['T']:
            blk = block_at(wm[w], z)
            wt, why = point_weight(z, blk, el, tops, ws, iso)
            obs.append(dict(well=w, z=z, T=T, block=blk if blk in el else None, wbase=wt,
                            w=wt * CONF_FACTOR[conf], why=why))
    return obs


def temperature_stats(save, obs):
    """{'ALL'|well: dict(rms, wrms, bias, n, n_unmapped)} with model T = block X3."""
    r = [(save[o['block']][2] - o['T']) if o['block'] in save else None for o in obs]

    def agg(sel):
        pts = [(x, o) for x, o in zip(r, obs) if sel(o)]
        u = [x for x, o in pts if x is not None]
        ww = [(x, o['w']) for x, o in pts if x is not None and o['w'] > 0]
        sw = sum(wt for _, wt in ww)
        return dict(rms=math.sqrt(sum(x * x for x in u) / len(u)) if u else float('nan'),
                    wrms=math.sqrt(sum(wt * x * x for x, wt in ww) / sw) if sw else float('nan'),
                    bias=sum(u) / len(u) if u else float('nan'), n=len(u), n_unmapped=len(pts) - len(u))
    res = collections.OrderedDict(ALL=agg(lambda o: True))
    for w in sorted({o['well'] for o in obs}, key=lambda w: int(re.sub(r'\D', '', w) or 0)):
        res[w] = agg(lambda o, w=w: o['well'] == w)
    return res


QUALITY_W = {'HIGH': 1.0, 'MEDIUM': 0.8}   # anything else (LOW, 'Synthetic', ...) 0.5


def feed_pressures(prj, save, interp=None):
    """Model vs observed survey pressure at each feed-zone midpoint: list of dict(well, z, obs, model, w)."""
    wm = prj.wells_map(); out = []
    for w in prj.well_names():
        ws = well_static(prj, w)
        conf = (interp or {}).get('wells', {}).get(w, {}).get('confidence', 'high')
        for top, bot, q, *_ in ws['feeds']:
            zm = 0.5 * (top + bot)
            po = interp_profile(ws['P'], zm)
            blk = block_at(wm[w], zm)
            if blk in save and po == po:
                out.append(dict(well=w, z=zm, obs=po, model=save[blk][0] / 1e5,
                                w=QUALITY_W.get(str(q).upper(), 0.5) * CONF_FACTOR.get(conf, 1.0)))
    return out


def upflow_summary(L, idx, suffix='77'):
    up = [g for g in parse_gener(L, idx) if g['name'].endswith(suffix)]
    q = sum(g['q'] for g in up)
    mw = sum(g['q'] * g['h'] for g in up) / 1e6
    return dict(sources=[(g['block'], g['q'], g['h']) for g in up], total_kg_s=q, total_MW=mw)
