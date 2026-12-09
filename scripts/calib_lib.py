import json, math, os, re, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
BASE = os.path.join(ROOT, r"baseline\Teaching_Model_3D\Teaching_Model_3D")
NS = os.path.join(BASE, r"Models\TE14515\NaturalState")
DAT = os.path.join(NS, "TE14515_NS_000.dat")

def read_lines(p):
    return open(p).read().split('\n')

def sections(L):
    idx = {}
    for i, l in enumerate(L):
        k = l[:5]
        if k in ('ROCKS','PARAM','RPCAP','LINEQ','MULTI','ELEME','CONNE','GENER','ENDCY') and l.strip()==k.strip() or l.startswith(('ROCKS','ELEME','CONNE','GENER','ENDCY')) and len(l.strip())<=6:
            idx.setdefault(l.strip(), i)
    return idx

def parse_eleme(L, idx):
    out = {}
    for l in L[idx['ELEME']+1: idx['CONNE']]:
        if not l.strip(): continue
        out[l[:5]] = dict(rock=l[15:20], x=float(l[50:60]), y=float(l[60:70]), z=float(l[70:80]))
    return out

def parse_save(p):
    L = [l.rstrip(chr(13)) for l in open(p).read().split(chr(10))]; res = {}; i = 1
    while i + 1 < len(L):
        if L[i].startswith('+++') or not L[i].strip(): break
        v = L[i+1]
        res[L[i][:5]] = tuple(float(v[k:k+20]) for k in (0,20,40))
        i += 2
    return res

def tsat(P):  # IAPWS-IF97 region 4, P in Pa
    n=[0.11670521452767e4,-0.72421316703206e6,-0.17073846940092e2,0.12020824702470e5,-0.32325550322333e7,
       0.14915108613530e2,-0.48232657361591e4,0.40511340542057e6,-0.23855557567849,0.65017534844798e3]
    b=(P/1e6)**0.25
    E=b*b+n[2]*b+n[5]; F=n[0]*b*b+n[3]*b+n[6]; G=n[1]*b*b+n[4]*b+n[7]
    D=2*G/(-F-math.sqrt(F*F-4*E*G))
    return (n[9]+D-math.sqrt((n[9]+D)**2-4*(n[8]+n[9]*D)))/2-273.15

def model_T(sv):
    return sv[2]  # EOS3/EWA: X3 is temperature

def load_obs(eleme):
    wl = json.load(open(os.path.join(BASE, r"Models\TE14515\gTE14515_wells.json")))
    obs = []
    for wname, w in wl.items():
        n = int(wname.split('-')[1])
        f = os.path.join(BASE, r"Data\Data_dat", ("Wel10" if n==10 else "Well%d"%n) + "_downhole_temperature.dat")
        for l in open(f):
            s = l.split()
            if len(s) < 2: continue
            T, z = float(s[0]), float(s[1])
            blk = None
            for b in w['Blocks']:
                hi, lo = max(b['interval']), min(b['interval'])
                if lo <= z <= hi: blk = b['block']; break
            if blk is None: continue
            obs.append(dict(well=wname, z=z, T=T, block=blk))
    return obs

def misfit(save, obs):
    r = []
    for o in obs:
        if o['block'] in save: r.append(model_T(save[o['block']]) - o['T'])
        else: r.append(float('nan'))
    return r

def rms(r):
    r=[x for x in r if x==x]; return math.sqrt(sum(x*x for x in r)/len(r))


# ---------------- model editing / running ----------------
import shutil, subprocess, time, datetime
EXE = os.path.join(ROOT, r"tim-0.7.2-388-g6536545-develop\_internal\AUTOUGH2.exe")
NAME = "TE14515_NS_000"
BASE_SAVE = os.path.join(ROOT, r"runs\20261119_103420_TE14515_NS_000\TE14515_NS_000.SAVE")

def rocks_block(L, idx):
    return L[idx['ROCKS']+1: idx['PARAM']]

def parse_rocks(L, idx):
    d = collections.OrderedDict()
    for l in rocks_block(L, idx):
        if len(l) >= 50 and l[:5].strip() and not l.startswith(' '):
            d[l[:5]] = [float(l[30:40]), float(l[40:50]), float(l[50:60])]
    return d

def edit_dat(L, idx, rock_mult, upflow):
    """rock_mult: {rock: multiplier on k1,k2,k3}; upflow: list of (block, rate kg/s, enthalpy J/kg)"""
    out = list(L)
    for i in range(idx['ROCKS']+1, idx['PARAM']):
        l = out[i]
        r = l[:5]
        if r in rock_mult and len(l) >= 60:
            ks = [float(l[30:40]), float(l[40:50]), float(l[50:60])]
            new = ''.join('%10.4e' % (k * rock_mult[r]) for k in ks)
            out[i] = l[:30] + new + l[60:]
    gen = out[idx['GENER']+1: idx['ENDCY']]
    tmpl = [g for g in gen if 'MASS' in g][0]
    add = []
    for blk, rate, h in upflow:
        g = list(tmpl)
        g[0:5] = blk; g[5:10] = blk[:3] + '77'
        s = ''.join(g)
        s = s[:40] + ('%10.3e' % rate) + ('%10.3e' % h) + s[60:]
        add.append(s)
    out[idx['ENDCY']:idx['ENDCY']] = []   # keep ENDCY in place
    e = idx['ENDCY']
    # find last non-blank generator line before ENDCY
    k = e
    while k > idx['GENER']+1 and not out[k-1].strip(): k -= 1
    out[k:k] = add
    return out

def make_incon_from_save(src, dst):
    L = [l.rstrip(chr(13)) for l in open(src).read().split(chr(10))]
    k = next(i for i, l in enumerate(L) if l.startswith('+++'))
    body = ['INCON'] + L[1:k] + ['', '']
    open(dst, 'w', newline='').write(chr(10).join(body))

def prep_run(folder, L, idx, rock_mult, upflow, incon_src):
    os.makedirs(folder, exist_ok=True)
    out = edit_dat(L, idx, rock_mult, upflow)
    open(os.path.join(folder, NAME + '.dat'), 'w', newline='').write('\n'.join(out))
    if incon_src.endswith('.SAVE'):
        make_incon_from_save(incon_src, os.path.join(folder, NAME + '.incon'))
    else:
        shutil.copy(incon_src, os.path.join(folder, NAME + '.incon'))
    shutil.copy(EXE, os.path.join(folder, 'AUTOUGH2.exe'))
    open(os.path.join(folder, 'stdin.txt'), 'w').write((NAME + '\n') * 3)

def launch(folder):
    fin = open(os.path.join(folder, 'stdin.txt'))
    fout = open(os.path.join(folder, NAME + '.log'), 'w')
    return subprocess.Popen([os.path.join(folder, 'AUTOUGH2.exe')], stdin=fin, stdout=fout, stderr=subprocess.STDOUT, cwd=folder)

def finished_ok(folder):
    p = os.path.join(folder, NAME + '.log')
    if not os.path.exists(p): return False
    with open(p, 'rb') as f:
        f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 4000)); t = f.read().decode('latin1')
    return 'END OF TOUGH2 SIMULATION RUN' in t
