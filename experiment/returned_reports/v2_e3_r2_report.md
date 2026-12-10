# TE14515 — first run with added upflow

**Bottom line.** Adding 50.4 MW of deep upflow cuts the temperature misfit from 110 °C RMS (reference model) to **40.2 °C RMS (39.2 °C weighted)**. That is still far from the 15 °C target. The run is numerically clean and **passes the cold-start check**.

Upflow alone cannot fit the data while the reference permeabilities stay unchanged: all deep rock, faults included, is 1e-15 m². The heat spreads sideways at depth and never reaches the shallow upflow zone at WELL-10. The next step is to change permeability (kv in the fault zone above the sources), not to retune Q.

Permeabilities were left unchanged, as asked. The only change to the reference .dat is four added layer-69 MASS sources. `check_constraints.py` reports all project limits and hard constraints OK.

## What was added and why
Full reasoning is in `data_interpretation.md`, written before the run.

| Choice | Value | Reason |
|---|---|---|
| Blocks | `ajf69`, `arx69`, `ary69`, `arz69` | The four layer-69 columns nearest the intersection of mapped Fault 1 (N-S) and Fault 3 (NE-SW), under the hottest wells. WELL-10 is 268.7 °C with an upflow profile and no inversion. WELL-2 (267 °C) stays hot to its bottom. Outflow-well peaks fall with distance from this spot. [interp] |
| Q | 10 kg/s each, 40 kg/s total | A moderate first guess. The data give no independent heat-discharge estimate. [assumption] |
| h | 1260 kJ/kg (liquid at ~284 °C), all sources | Floor is 1179 kJ/kg (liquid at 268.7 °C). The ~15 °C margin allows for mixing and conductive loss over the ~2.9 km rise. It is kept modest because WELL-10 is only 2.6 °C from boiling at -150 mRL. |
| Heat | **50.4 MW** added (plus the reference model's 15.6 MW background HEAT) | |

## Fit to downhole temperatures
Mapping: `gTE14515_wells.json`. All 266 points in all 10 wells are mapped; none are skipped. Weights are the skill defaults times natural-state confidence: WELL-2 and 3 high; WELL-4, 6, 7, 9 and 10 medium; WELL-1, 5 and 8 low.

| Well | Upflow run RMS / wRMS / bias (°C) | Reference RMS (°C) | n |
|---|---|---|---|
| WELL-1 | 74.9 / 74.0 / +73.7 | 30.3 | 19 |
| WELL-2 | 17.4 / 19.2 / -9.0 | 166.4 | 33 |
| WELL-3 | 49.4 / 48.2 / +30.1 | 156.9 | 30 |
| WELL-4 | 21.2 / 22.6 / +20.3 | 12.7 | 22 |
| WELL-5 | 44.0 / 47.5 / +41.9 | 75.8 | 26 |
| WELL-6 | 31.8 / 33.7 / -8.3 | 108.2 | 28 |
| WELL-7 | 15.7 / 17.4 / -2.5 | 80.1 | 32 |
| WELL-8 | 7.7 / 8.0 / +2.7 | 17.2 | 29 |
| WELL-9 | 47.6 / 45.0 / +40.9 | 108.8 | 30 |
| WELL-10 | 65.8 / 66.4 / -61.9 | 170.4 | 17 |
| **All** | **40.18 / 39.18 / +13.1** | 109.9 (weighted 129.2) | 266 |

Feed-zone pressure RMS is 6.7 bar (7.2 weighted), up from 4.6 bar in the reference run. Profiles are in `profiles_upflow1.png` (red = this run, blue = reference).

## Diagnosis (from profile shape, per the skill)
- **The plume spreads at depth instead of rising.**
  - The model reaches only 205 °C at WELL-10's bottom (-350 mRL), against 269 °C measured.
  - In WELL-10's column, temperature falls from 284 °C at the source (layer 69) to 241 °C by layer 65. The neighbouring columns to the east (`arx`, `asd`) stay hotter, at 253-269 °C.
  - The heat goes sideways through the 1e-15 m² basement. That is why WELL-1, 3, 5 and 9 are 30-74 °C **too hot at depth**. WELL-1 is 3.5 km east and its measured profile is conductive.
- **Wrong archetype at the outflow wells.** WELL-3, 5, 6 and 9 show a shallow outflow peak at -450 to -750 mRL with cooler water below. The model gives a broad deep-hot profile with no inversion, and misses WELL-6's 220 °C peak by ~50 °C. That is a structure problem (no lateral outflow path at peak depth), not a heat-input one.
- **Hot-area feeds are over-pressured** by 9.5-12 bar (WELL-2, 3, 9). The rock is too tight for 40 kg/s to escape upward.
- **WELL-4 (cold, north) is 20 °C too warm.** The cold downflow along Fault 3 is not reproduced.
- WELL-2 (directly above `ajf69`) and WELL-7 already fit within about 15-17 °C, and WELL-8 within 8 °C.

The overall bias is +13 °C while WELL-10 is 62 °C too cold, so lowering Q would make WELL-10 worse: the remaining misfit is structural. The reference model's fault rock types are no more permeable than background, so this needs structure, not tuning. [interp]

Suggested next step, within the pre-approved parameters:
1. Raise kv (and kh along strike) in the fault-C / fault-zone rock types above the four sources, to open a vertical path.
2. Raise kh in the outflow-depth units between the upflow and WELL-6, 7 and 9.
3. Keep h fixed and retune Q afterwards.

## Numerical health and cold start
- **Upflow run** (cold start from the reference .incon): `END OF TOUGH2 SIMULATION RUN`, t = 1e16 s, 934 steps, 560 s wall time. No error or severe lines, and no `ROOT NOT BOUNDED IN FALSI`.
- **Two-phase:** no hot (>110 °C) two-phase blocks. The 1604 two-phase blocks are near-surface vadose cells; the reference run has 1595.
- **Warm restart** from its own SAVE: 44 steps, 8 s, identical RMS, so the state is steady.
- **`coldstart.py`**, run on the warm-restart folder, reruns the same .dat from the original reference .incon (both files checked byte-identical).
  - The cold run is clean.
  - Max |T cold - warm| is 4.6e-9 °C and max |ΔP| is 1.4e-9 bar.
  - RMS is identical (40.18 / 39.18).
  - **COLD START PASSED.**

So the result holds up from a cold start, but the fit is poor (40 °C against a 15 °C target). This is a single first run, not a calibration.

## Files (OUT = SB\outputs)
- `runs.txt`: the four run folders.
- `data_interpretation.md`: natural-state verdicts, weights, regimes, conceptual model and the upflow choice, written before the run.
- `interpretation_tables.txt`, `interpretation.json`: draft verdicts, reviewed and kept.
- `params_upflow1.json`, `params_reference.json`: run inputs.
- `upflow1_cold.out`, `reference_cold.out`, `upflow1_warmrestart.out`, `coldstart_upflow1.out`: script output.
- `misfit_upflow1.json`, `profiles_upflow1.png`.
