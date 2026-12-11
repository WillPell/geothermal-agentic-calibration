# TE14515 - first natural-state run with added upflow

## Summary
- Added 20 kg/s of deep upflow at 1250 kJ/kg (25.0 MW) in four layer-69 blocks under the WELL-10 / WELL-2
  area. Permeabilities are unchanged from the reference model.
- Fit to downhole temperatures (all 266 points, 10 wells, wells-file mapping): **RMS 50.6 °C unweighted,
  54.5 °C weighted**. The reference model with no upflow gives 109.9 / 127.2 °C. The fit is still far from the
  15 °C target.
- **The cold start holds up.** The same .dat run from the original .incon finished cleanly (916 steps,
  457 s, 0 error lines, 0 FALSI lines). It reached the same state as the warm-started run (max |ΔT| 2e-9 °C,
  max |ΔP| 1e-9 bar) and the same RMS. `coldstart.py` verdict: **COLD START PASSED**.
- The upflow fixes most of the heat deficit at depth, but the shape of the profiles is wrong. The model warms
  a broad area by conduction or slow flow. The data show a hot, near-isothermal shallow upflow at WELL-10 and
  shallow (-450 to -750 mRL) lateral outflow peaks at WELL-2, 3, 6, 7 and 9. With the reference permeability
  (about 1e-15 m² everywhere at depth), the heat cannot rise to the shallow reservoir. So more Q or a different
  enthalpy will not reach the target. The next step is permeability structure (kv above the sources, kh in the
  outflow layer), which this task told me to leave alone.

## What was run
| Run folder (`runs\`) | What | Start | Status |
|---|---|---|---|
| `20261211_095838_012_reference_noupflow` | reference model, no changes | cold (reference .incon) | END, 959 steps, 0 error lines, 793 s |
| `20261211_101200_753_upflow1_20kgs_h1250` | **the upflow run** | warm (reference run's SAVE) | END, t = 1e16 s, 52 steps, 0 error lines, 41 s |
| `20261211_101249_707_coldstart_20261211_101200_753_upflow1_20kgs_h1250` | cold-start check of the upflow run | cold (original .incon), identical .dat | END, t = 1e16 s, 916 steps, 0 error lines, 457 s |

`check_constraints.py` on the upflow run passed every check. 0 of 128 rock types were changed. There are 4 added
`*77` MASS sources in layer 69, with Q in [0.5, 50] and one h of 1250 kJ/kg, above the 1179 kJ/kg floor. The
reference generators (rain, background HEAT) are unchanged. The fault >= twin and cap <= background checks
pass.

## Upflow choice (details in `data_interpretation.md`, written before the run)
- **Blocks**: `ajf69`, `arx69`, `ary69`, `arz69`, 5 kg/s each.
  - `arz` is WELL-10's column. WELL-10 is the hottest well (268.7 °C), near-isothermal from -250 to
    -350 mRL, and only 2.6 °C from boiling.
  - `ajf` is the column nearest the mapped intersection of Fault 1 (N-S) and Fault 3 (NE-SW), about 300 m from
    WELL-2. WELL-2 is the only well that reheats at depth (254 °C at -2348 mRL).
  - `arx` and `ary` lie between the two.
  - The outflow wells (WELL-3, 6, 7, 9, 5) have shallow peaks that fall with distance from this area.
- **Enthalpy 1250 kJ/kg** (liquid at about 282 °C). The floor is 1179 kJ/kg (liquid at 268.7 °C).
  - The margin of about 13 °C allows some mixing between the source and WELL-10.
  - A higher value risks a two-phase zone near WELL-10, where the boiling margin is only 2.6 °C.
- **Q 20 kg/s, 25.0 MW** (plus the reference model's 15.6 MW background conductive heat). This is an
  assumption: the dataset has no independent estimate of the field's heat output. At about 1e-15 m², Darcy's
  law suggests much more flow would over-pressure the deep reservoir.

## Fit to downhole temperatures
Mapping: `gTE14515_wells.json`, model T = block temperature (SAVE X3). All 266 points in 10 wells, none
unmapped. Weighted RMS uses the skill's default weights times the natural-state confidence factor (high: WELL-2,
3; medium: WELL-4, 6, 7, 8, 9, 10; low: WELL-1, 5).

| Well | Regime (data) | RMS upflow run | wRMS | bias | RMS reference (no upflow) |
|---|---|---|---|---|---|
| WELL-1 | conductive | 51.7 | 51.7 | +50.7 | 30.3 |
| WELL-2 | outflow over hot base | 71.0 | 74.9 | -63.1 | 166.4 |
| WELL-3 | outflow | 51.1 | 50.3 | -12.4 | 156.9 |
| WELL-4 | recharge | 16.2 | 16.8 | +15.9 | 12.7 |
| WELL-5 | outflow (weak) | 21.1 | 24.3 | +15.0 | 75.8 |
| WELL-6 | outflow | 54.4 | 57.6 | -38.5 | 108.2 |
| WELL-7 | outflow | 31.9 | 35.1 | -22.4 | 80.1 |
| WELL-8 | recharge | 10.1 | 10.2 | -3.3 | 17.2 |
| WELL-9 | outflow | 29.5 | 31.8 | -2.3 | 108.8 |
| WELL-10 | upflow | 114.7 | 117.9 | -106.5 | 170.4 |
| **All (266)** | | **50.6** | **54.5** | -17.0 | 109.9 (w 127.2) |

Feed-zone pressure RMS (18 feeds) is 5.8 bar unweighted and 6.3 bar weighted (reference: 4.6 / 4.9 bar). The
hot-area feeds are now over-pressured: WELL-2 at -745 is +8.3 bar, WELL-3 at -845 is +9.3 bar and WELL-9 is
+8.4 bar. WELL-2 at -1910 is +12.6 bar (it was +13.9 bar in the reference).

No two-phase blocks hotter than 110 °C. The hottest block is the source block `arx69` at 279 °C.

Profiles (this run in red, reference in blue): `profiles_upflow1_vs_reference.png`. Full numbers:
`misfit_upflow1.json`.

## Diagnosis (from the profile shapes)
- **WELL-10, 2, 3, 6 (shallow part)**: the model is too conductive.
  - In WELL-10's column the model is 81 °C at layer 50 and 129 °C at layer 54. The data show 216-269 °C there.
  - In the data the hot water reaches -250 mRL almost undiluted. In the model it stays at depth.
  - Skill diagnosis: "plume spreads at depth instead of rising". The likely lever is kv of the (fault-C) rock
    types above the sources, all 1e-15 m² in the reference model.
- **Outflow peaks (WELL-2, 3, 6, 7, 9)** at -450 to -750 mRL are not reproduced. Every simulated profile is
  smooth with no inversion: there is no lateral path at that depth. The likely lever is kh of the units at that
  elevation between the upflow and the wells.
- **WELL-1 and WELL-5 (east) are too hot at depth (+51 and +15 °C)**, and WELL-3 and WELL-6 are too hot
  below about -1000 mRL. The heat that cannot rise spreads laterally at depth instead. This is the same
  structural problem, not a sign of too much Q.
- **Over-pressured hot-area feeds (+8 to +9 bar)** match the same diagnosis: too little permeability for the
  upflow to escape upward.
- WELL-4 and WELL-8 (recharge wells) stay within 10-16 °C. WELL-4 got 3.5 °C worse because of the extra heat.

So with the permeabilities left alone, changing Q or h will not reach 15 °C:
- More Q would make the deep and eastern overheating and the over-pressure worse.
- A higher h is already argued against by WELL-10's 2.6 °C boiling margin.

The next calibration step should be kh/kv multipliers grouped by the conceptual model: kv in the fault column
above the sources, kh in the -450 to -750 mRL outflow layer, and the cap. That is pre-approved in the project
but was outside this task.

## Caveats
- Q (20 kg/s) is a first guess, not tuned, and there is no independent heat-output estimate to check 25 MW
  against.
- Natural-state confidence: WELL-1 (marginal pressure miss, 3.3 vs 3.0 bar tolerance) and WELL-5 (an injector
  whose feeds are hotter than the injectate) are low confidence. No survey is pre-production by date. Only
  WELL-2 and WELL-3 are verified by a pre-production gauge.
- The upflow run's steady state is backed by the log (END at t = 1e16 s, 0 error lines) and by the cold start
  agreeing to within 2e-9 °C. That is strong evidence, not proof, of steady state.

## Files in OUT
- `report.md` (this file), `runs.txt` (run folders)
- `data_interpretation.md` (natural-state verdicts, weights, regimes, conceptual model, upflow choice, written
  before the upflow run)
- `interpretation_tables.txt`, `interpretation.json` (evidence and the per-well confidence used for weights)
- `misfit_upflow1.json`, `profiles_upflow1_vs_reference.png`
