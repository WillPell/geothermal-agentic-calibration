# TE14515 natural state: first run with added upflow

## Summary
- Added three layer-69 mass upflow sources beneath the mapped Fault 1 / Fault 3 intersection:
  **ajf69 8 kg/s, arx69 2 kg/s, arz69 25 kg/s = 35 kg/s at h = 1300 kJ/kg, 45.5 MW** (plus the reference
  model's 15.6 MW background conductive heat, unchanged). Permeabilities untouched.
- Fit to downhole temperatures: **RMS 38.2 °C unweighted, 38.4 °C weighted** (all 266 points, 10 wells,
  mapped with `gTE14515_wells.json`), down from 109.9 / 127.2 °C for the unmodified reference model.
  That is well above the 15 °C project target. Only WELL-8 (9.4 °C) is inside the target.
- **Cold start: PASSED.** Rerunning the same .dat from the original .incon reached t = 1e16 s in 921 steps,
  with no error or FALSI lines. It matches the warm run to 3e-9 °C and 1e-9 bar, with an identical RMS.
- The leftover misfit follows a clear pattern: the plume spreads laterally at depth instead of rising. A
  structural cause is consistent with this (the fault-zone rock types above the sources are as tight as their
  surroundings, 1e-15 m²), but no run here tested it. Changing permeability was outside this task. More upflow
  cannot fix the fit: the next lever is permeability (kv above the sources, kh of the outflow aquifer).

## Method
1. I read the data before running anything. I used the skill's `interpret.py` for natural-state tests,
   regimes and weights, then wrote `data_interpretation.md` (in OUT) before the first upflow run. That file
   holds the per-well natural-state verdicts, weights, regimes, conceptual model, and the upflow blocks and
   enthalpy with reasons.
2. I made a cold reference run (no changes) to get a baseline RMS and a SAVE to warm-start from.
3. I screened upflow rates with warm starts from the reference SAVE, keeping enthalpy and blocks fixed.
4. I cold-started the chosen case from the original `.incon` (`coldstart.py`) and ran `check_constraints.py`
   on it. All project limits passed: only `*77` MASS sources in layer 69, Q within [0.5, 50] kg/s, one
   h >= 1179 kJ/kg, no other changes.

### Upflow placement and enthalpy (from the data, see data_interpretation.md)
- The three hottest wells sit within about 1 km of the mapped Fault 1 (N-S) / Fault 3 (NE-SW) intersection:
  WELL-10 (268.7 °C, the only well in the upflow regime), WELL-2 (266.9 °C, warming again below -1900 mRL) and
  WELL-3 (261.4 °C). Outflow wells WELL-6, -9, -7 and -5 have peaks at -450 to -750 mRL with inversions below,
  and they get cooler with distance from the intersection. [interp]
- Blocks: ajf69 (under WELL-2, 150 m from the intersection), arx69 (on Fault 1 between WELL-2 and WELL-10) and
  arz69 (under WELL-10). There is no source under WELL-3, because its inversion points to lateral supply.
- h = 1300 kJ/kg (saturated liquid at about 292 °C). The floor is 1179 kJ/kg, the liquid enthalpy at the
  hottest measured temperature. The extra margin allows for mixing and conductive loss over the roughly 3 km
  rise from -3250 mRL. I kept the margin small because WELL-10 is only 2.6 °C from boiling at -150 mRL.
  I fixed h before the first run and did not change it.
- No independent estimate of natural heat discharge is in the data, so the 45.5 MW cannot be checked against
  one.

## Results

### Screening (warm starts from the reference SAVE; all runs ended cleanly with 0 error lines)
| Run | ajf69 / arx69 / arz69 (kg/s) | Total | MW | RMS | wRMS | Feed-P RMS (bar) |
|---|---|---|---|---|---|---|
| reference (cold) | - | 0 | 0 | 109.90 | 127.19 | 4.64 |
| q5x3 | 5 / 5 / 5 | 15 | 19.5 | 59.31 | 65.37 | 5.55 |
| q10x3 | 10 / 10 / 10 | 30 | 39.0 | 42.59 | 42.62 | 6.22 |
| q20x3 | 20 / 20 / 20 | 60 | 78.0 | 51.04 | 48.45 | 7.64 |
| mixA | 10 / 5 / 20 | 35 | 45.5 | 39.44 | 39.02 | 6.46 |
| **mixB (chosen)** | **8 / 2 / 25** | **35** | **45.5** | **38.23** | **38.45** | **6.43** |

RMS is in °C. "Unweighted" uses all 266 mapped points. "Weighted" uses the skill's default point weights times
the natural-state confidence factor (high 1.0 for WELL-2 and WELL-3; low 0.5 for WELL-1 and WELL-5; medium 0.75
for the rest). Both use the wells-file mapping and all 10 wells.

At 60 kg/s (q20x3), 27 blocks hotter than 110 °C became two-phase near the surface, and the eastern wells
overheated. The chosen case has no hot two-phase blocks.

### Chosen run, per well (identical in the warm and cold runs)
| Well | RMS | wRMS | bias | n | Comment |
|---|---|---|---|---|---|
| WELL-1 | 66.45 | 65.89 | +65.2 | 19 | far too hot at depth: heat spreads east at depth |
| WELL-2 | 38.56 | 41.06 | -33.3 | 33 | too cold at -200 to -1000 (peak missed); deep end about right |
| WELL-3 | 50.80 | 49.68 | +29.8 | 30 | shallow part good; inversion below -600 not reproduced (model far too hot at depth) |
| WELL-4 | 17.28 | 18.05 | +16.9 | 22 | cold recharge well, model slightly warm |
| WELL-5 | 39.63 | 43.07 | +37.4 | 26 | too hot below -500 |
| WELL-6 | 31.22 | 32.90 | +5.6 | 28 | outflow peak at -550 under-predicted; deep part too hot |
| WELL-7 | 15.77 | 17.14 | +5.2 | 32 | shape roughly right; deep inversion too weak |
| WELL-8 | 9.36 | 10.04 | +6.5 | 29 | good |
| WELL-9 | 31.26 | 29.87 | +19.6 | 30 | right shape above -900; too hot below |
| WELL-10 | 61.27 | 61.44 | -57.7 | 17 | about 55-60 °C too cold at -250 mRL (model ~215 °C vs 269 °C observed) |
| **All** | **38.23** | **38.45** | +9.4 | 266 | |

Feed-zone pressure RMS is 6.43 bar unweighted (6.91 weighted), against 4.64 bar for the reference. The hot
area is over-pressured: WELL-2 +8.8 and +11.7 bar, WELL-3 +9.5 and +10.3 bar, WELL-9 +9.5 and +8.6 bar.
That means the upflow has too little permeability to escape.

Profile plot (warm run, which is identical to the cold run, against the reference in blue):
`OUT/profiles_mixB_warm.png`.

### Cold-start verification (`coldstart.py`, verdict as printed)
```
wall time 479 s; cold: END=True t=1e+16 steps=921 errors=0 (FALSI 0); warm: errors=0 (FALSI 0)
cold RMS 38.23 / wRMS 38.45   warm RMS 38.23 / wRMS 38.45
max |T cold - warm| 2.84e-09 C (aqz44), max |P| diff 1.44e-09 bar
  dat identical to warm run        PASS
  incon identical to reference     PASS
  cold run clean (strict)          PASS
  cold = warm steady state         PASS
COLD START PASSED
```
The model with this upflow reaches the same steady state from the original initial conditions. The cold run's
log has `END OF TOUGH2 SIMULATION RUN` and no severe, error or FALSI lines.

## Diagnosis: why upflow alone stops at about 38 °C
- **Upflow rate plateaus.** Total RMS bottoms out at about 30-35 kg/s. Adding more heats the eastern and deep
  wells (WELL-1, -5, -9, -3) faster than it heats the shallow hot wells (WELL-10, upper WELL-2). Moving heat to
  arz69 under WELL-10 gained only 42.6 to 38.2 °C.
- **The plume spreads at depth instead of rising.** Deep sections are too hot everywhere, and the model shows
  none of the observed inversions below the outflow peaks (WELL-3, -6, -5). WELL-10 and the -250 to -750 mRL
  peaks are too cold. In the skill's diagnosis table this is "plume spreads at depth instead of rising" plus
  "hot-area feed zones over-pressured".
- **Likely structural cause (not tested in any run).** [reference model] The fault-zone rock types above the
  sources (BC021, IC021, RC021, GC021, DC0A1/DC011) are 1e-15 m² isotropic, the same as their non-fault twins.
  The cap-zone types are 1e-16 m². So there is no vertical conduit up the fault intersection and no permeable
  outflow aquifer at -450 to -750 mRL.
- **Suggested next step (outside this task's scope).** Raise kv in the fault-C/fault-A column above ajf, arx
  and arz. Raise kh of the rock types at -450 to -750 mRL between the upflow and WELL-6, -9 and -7, keeping
  fault >= twin and cap <= background. Then re-tune Q. Keep h = 1300 kJ/kg unless the evidence argues for a
  change; if it does, log the evidence first.

## Caveats
- Every survey post-dates the 2014 field start. Only WELL-2 and WELL-3 are verified natural state by a
  pre-production gauge. WELL-1 (possibly disturbed) and WELL-5 (injector, cooling could be hidden) have low
  confidence; see `data_interpretation.md`.
- The screens are single forward runs, not an optimisation. The stop rule does not apply because no
  calibration iterations were run.
- The 45.5 MW heat input has no independent estimate to compare against.

## Files (OUT = outputs\)
- `report.md` (this file), `runs.txt` (all run folders), `data_interpretation.md`, `interpretation.json`
  (verdicts and confidences used for the weights), `interpretation_tables.txt`, `profiles_mixB_warm.png`.
- Parameters of the chosen run: `runs\20261211_101329_780_upflow_mixB_h1300_warm\params.json`.
