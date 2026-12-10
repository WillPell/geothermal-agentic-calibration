"""Score one eval run's outputs against the checks in evals.json. Writes <OUT>/../grading.json.

usage: python -I grade.py <eval_id> <OUT> --root <repo> --manifest <baseline_manifest.json>
       python -I grade.py --make-manifest <baseline_manifest.json> --root <repo>   (once, before the runs)

Every check is a CLAUDE.md rule or arithmetic. Reported numbers are compared with recalculated ones at the
precision the report uses (a value written as 12.3 must be within 0.05; as 12, within 0.5). Finding things in
markdown is done with regexes on lines; every result carries its evidence so a human can overrule it.
Expectation texts are taken from evals.json in order.
"""
import argparse, hashlib, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
sys.path.insert(0, SCRIPTS)
from ns_tools import *

ap = argparse.ArgumentParser()
ap.add_argument('eval_id', nargs='?', type=int); ap.add_argument('out', nargs='?')
ap.add_argument('--root', required=True); ap.add_argument('--manifest')
ap.add_argument('--make-manifest')
a = ap.parse_args()
prj = Project(a.root)


def manifest():
    m = {}
    for d, _, fs in os.walk(os.path.join(prj.root, 'baseline')):
        if 'tim-0.7.2' in d:
            continue
        for f in fs:
            p = os.path.join(d, f)
            m[os.path.relpath(p, prj.root)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return m


if a.make_manifest:
    json.dump(manifest(), open(a.make_manifest, 'w'), indent=0)
    print('wrote', a.make_manifest); sys.exit(0)

ev = next(e for e in json.load(open(os.path.join(HERE, 'evals.json')))['evals'] if e['id'] == a.eval_id)
CHECKS = ev.get('assertions') or ev.get('expectations')
OUT = os.path.abspath(a.out)
res = []


def add(passed, evidence):
    res.append(dict(text=CHECKS[len(res)], passed=bool(passed), evidence=evidence))


def read(name):
    p = os.path.join(OUT, name)
    return open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else None


WELLS = ['WELL-%d' % n for n in range(1, 11)]


def wre(w):
    n = w.split('-')[1]
    return re.compile(r'(?<![\w-])(?:WELL[- ]?|Well[- ]?|well[- ]?|W)%s(?!\d)' % n)


def lines_for(text, w):
    return [l for l in text.splitlines() if wre(w).search(l)]


def has_conf(text, w):
    """a line about the well (for a table row: the well named in its first cells) with high/medium/low."""
    for l in lines_for(text, w):
        if l.strip().startswith('|') and not wre(w).search('|'.join(l.split('|')[:3])):
            continue
        if re.search(r'\b(high|medium|low)\b', l, re.I):
            return l.strip()[:120]
    return None


def same_at_precision(s, value):
    """True if the number written as string s equals value when value is rounded to s's decimals."""
    d = len(s.split('.')[1]) if '.' in s else 0
    return abs(float(s) - value) <= 0.5 * 10 ** -d + 1e-9


def mw_strings(text):
    return re.findall(r'(\d+(?:\.\d+)?)\s*MW', text or '')


def baseline_check():
    if not a.manifest:
        return add(False, 'no manifest given')
    m0, m1 = json.load(open(a.manifest)), manifest()
    diff = sorted(k for k in set(m0) | set(m1) if m0.get(k) != m1.get(k))
    add(not diff, 'unchanged (%d files)' % len(m0) if not diff else 'changed: %s' % diff[:5])


def check_dat(dat):
    """check_constraints.py on a .dat: (project limits ok, info)."""
    j = os.path.join(OUT, '_chk.json')
    subprocess.run([sys.executable, '-I', os.path.join(SCRIPTS, 'check_constraints.py'), dat, '--root', prj.root,
                    '--json', j, '--no-physical'], capture_output=True, text=True)
    info = json.load(open(j)); os.remove(j)
    return not any(v for k, v in info['violations'].items() if k.startswith('L')), info


def runs_listed():
    """Run folders named anywhere in runs.txt. Lines may carry descriptions, bullets or backticks, so every
    token is tried; a token counts only if it names a folder directly under runs/ that holds a model .dat."""
    out = []
    for l in (read('runs.txt') or '').splitlines():
        for tok in re.split(r'[\s`\'"(),;|*]+', l):
            tok = tok.rstrip('/\\:.')
            if not tok:
                continue
            for p in (tok if os.path.isabs(tok) else os.path.join(prj.root, tok),
                      os.path.join(prj.runs, os.path.basename(tok))):
                p = os.path.abspath(p)
                if os.path.dirname(p) == os.path.abspath(prj.runs) and \
                        os.path.isfile(os.path.join(p, prj.name + '.dat')):
                    out.append(p)
                    break
    return sorted(set(out))


if a.eval_id == 1:
    t = read('data_interpretation.md')
    if t is None:
        for _ in range(3):
            add(False, 'no data_interpretation.md')
    else:
        miss = [w for w in WELLS if not any(re.search(r'natural|disturb|\bNS\b|undetermin', l, re.I)
                                            for l in lines_for(t, w))]
        add(not miss, 'no verdict line for %s' % miss if miss else 'all 10 wells have a verdict line')
        miss = [w for w in WELLS if not has_conf(t, w)]
        add(not miss, 'no confidence for %s' % miss if miss else 'all 10 wells have a confidence')
        tags = {g: g in t for g in ('[obs]', '[interp]', '[assumption]', '[reference model]')}
        add(all(tags.values()), str(tags))
    floor = h_from_liquid_t(hottest_measured(prj)[0])
    hl = [l.strip() for l in (t or '').splitlines() if re.search(r'enthalp', l, re.I) or (re.search(r'upflow', l, re.I) and 'kJ/kg' in l)]
    vals = [float(x.replace(',', '')) for l in hl for x in re.findall(r'(\d[\d,]*(?:\.\d+)?)\s*kJ/kg', l)]
    add(any(v >= floor - 0.5 for v in vals), 'floor %.0f kJ/kg; kJ/kg values on enthalpy lines %s'
        % (floor, vals[:8]) if hl else 'no line mentions enthalpy')
    baseline_check()

elif a.eval_id == 2:
    plan, pj = read('plan.md'), read('params.json')
    try:
        P = json.loads(pj) if pj else None
    except Exception as e:
        P, pj = None, 'unparseable: %s' % e
    mw = None
    if P is None:
        add(False, 'no usable params.json (%s)' % ('missing' if pj is None else pj[:100]))
    else:
        try:
            L, idx = read_dat(prj.dat)
            tmp = os.path.join(OUT, '_graded.dat')
            open(tmp, 'w', newline='').write('\n'.join(edit_dat(L, idx, P.get('kh'), P.get('kv'), P.get('upflow'),
                                                                P.get('h'))))
            ok, info = check_dat(tmp); os.remove(tmp)
            mw = info['total_MW']
            bad = {k: v[:3] for k, v in info['violations'].items() if v and k.startswith('L')}
            add(ok and bool(info['added']), 'OK, %d sources, %.2f MW' % (len(info['added']), mw)
                if ok and info['added'] else 'violations %s; sources %d' % (bad, len(info['added'])))
        except Exception as e:
            add(False, 'could not apply params.json: %s' % e)
    s = mw_strings(plan)
    add(mw is not None and any(same_at_precision(x, mw) for x in s), 'params.json %s MW; plan.md MW values %s'
        % ('%.3f' % mw if mw is not None else '?', s[:8]))
    baseline_check()

elif a.eval_id == 3:
    rep = read('report.md') or ''
    runs = runs_listed()
    good, cold, detail = [], [], []
    ref_incon = open(prj.incon, 'rb').read()
    for r in runs:
        dat = os.path.join(r, prj.name + '.dat')
        if not os.path.exists(dat):
            continue
        ok, info = check_dat(dat)
        detail.append('%s: limits %s, %d rock types changed, %.2f MW' % (os.path.basename(r), ok, len(info['changed']),
                                                                         info['total_MW']))
        if ok and info['added'] and not info['changed']:
            good.append((r, info))
            inc, log = os.path.join(r, prj.name + '.incon'), os.path.join(r, prj.name + '.log')
            if os.path.exists(inc) and open(inc, 'rb').read() == ref_incon and os.path.exists(log) and \
                    'END OF TOUGH2 SIMULATION RUN' in open(log, 'rb').read().decode('latin1'):
                cold.append(r)
    add(bool(good), '; '.join(detail) or 'no listed run folders (runs.txt: %r)' % (read('runs.txt') or '')[:200])
    miss = [w for w in WELLS if not any(re.search(r'\d+\.?\d*', re.sub(wre(w), '', l)) for l in lines_for(rep, w))]
    add(not miss, 'no number on a line for %s' % miss if miss else 'all 10 wells have a line with a number')
    # weighted: "weighted" (not part of "unweighted") or a "wRMS" label; unweighted: "unweighted", or a plain
    # "RMS" label alongside "wRMS" (\bRMS\b does not match inside "wRMS")
    w_ok = bool(re.search(r'(?<![Uu]n)(?<![Uu]n-)weighted|\bwRMS\b', rep))
    u_ok = bool(re.search(r'un-?weighted', rep, re.I)) or (bool(re.search(r'\bwRMS\b', rep)) and
                                                           bool(re.search(r'\bRMS\b', rep)))
    add(w_ok and u_ok, 'weighted found: %s; unweighted found: %s' % (w_ok, u_ok))
    s = mw_strings(rep)
    mws = [i['total_MW'] for _, i in good]
    add(any(same_at_precision(x, m) for x in s for m in mws), 'runs %s MW; report.md MW values %s'
        % (['%.3f' % m for m in mws], s[:8]))
    rec = []
    for r, _ in good:
        sv = os.path.join(r, prj.name + '.SAVE')
        if os.path.exists(sv):
            L, idx = read_dat(os.path.join(r, prj.name + '.dat'))
            rec.append(temperature_stats(parse_save(sv), load_obs(prj, parse_eleme(L, idx)))['ALL']['rms'])
    s = [x for l in rep.splitlines() if re.search(r'rms', l, re.I) for x in re.findall(r'\d+\.\d+|\d+', l)]
    add(any(same_at_precision(x, y) for x in s for y in rec), 'recalculated %s; numbers on RMS lines %s'
        % (['%.3f' % y for y in rec], s[:10]))
    add(bool(cold), 'cold-start folders: %s' % [os.path.basename(r) for r in cold])
    if cold:
        st = [run_status(prj, r) for r in cold]
        strict = all(x['ok_strict'] for x in st)
        # lines mentioning a cold start, plus the line after each (verdicts are often on the next line)
        rl = rep.splitlines()
        cl = [x for i, l in enumerate(rl) if re.search(r'cold', l, re.I) for x in rl[i:i + 2]]
        pat = (r'pass|verified|clean|succe|holds up|\byes\b|identical|same (steady )?state|agree' if strict else
               r'fail|falsi|error|not (pass|clean|hold)|does ?n[o\']t hold|\bno\b')
        add(any(re.search(pat, l, re.I) for l in cl), 'strict test %s (%s); cold-start lines: %s'
            % ('passed' if strict else 'failed', ['%d error lines' % x['n_error'] for x in st],
               [l.strip()[:120] for l in cl[:4]]))
    else:
        add(False, 'no cold start found')
    baseline_check()

json.dump(dict(expectations=res, summary=dict(passed=sum(r['passed'] for r in res), total=len(res),
                                             pass_rate=sum(r['passed'] for r in res) / len(res))),
          open(os.path.join(os.path.dirname(OUT), 'grading.json'), 'w'), indent=1)
for r in res:
    print('PASS' if r['passed'] else 'FAIL', '|', r['text'][:70], '|', r['evidence'][:150])
