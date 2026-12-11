# TE14515 natural state: first run with added upflow

## Summary
- I added a deep mass upflow at 4 layer-69 blocks under and between WELL-10 and WELL-2, with an enthalpy of
  1250 kJ/kg. Permeabilities are unchanged from the reference model. I ran two rates as a bracket, 5 and
  10 kg/s per block.
- **Best run: 10 kg/s per block** (40 kg/s total, **50 MW** relative to the enthalpy datum, about 46 MW above
  25 °C recharge water).
  - Unweighted RMS: **40.3 °C** on all 266 points (bias +12.4 °C).
  - The reference model (no upflow) gives 109.9 °C.
  - The project target of RMS ≤ 15 °C is **not met**. Only WELL-8 (7.7 °C) is below 15 °C. WELL-7 (15.9 °C)
    is close.
- **Cold start: yes.** Every run is a cold start from the reference `TE14515_NS_000.incon`.
  - Each cold start ran to t = 1e16 s with `END OF TOUGH2 SIMULATION RUN` in the log. There were no `error` or
    `severe` lines and no `FALSI` lines.
  - I restarted the 10 kg/s model from its own final state. It ran another 1e16 s in 44 steps and changed no
    block by more than 5e-9 °C or 0.0 Pa, so the cold-start result is a true steady state.
- The remaining misfit comes from the model's structure, not from the upflow rate:
  - Because the deep rock is tight (1e-15 to 1e-16 m² in the reference model), the added heat spreads widely by
    conduction and slow flow. The margin wells (WELL-1, -5, -9, deep WELL-3) become too hot.
  - Meanwhile the shallow upflow at WELL-10 and the sharp outflow tongues (temperature reversals in WELL-3, -6,
    -7, -9) are not reproduced.
  - Raising the rate further cannot fix both problems at once. The next step is the permeability calibration,
    which this task excluded.

## What was done
1. **Data check and interpretation**, written before the first upflow run to `outputs\data_interpretation.md`.
   - All 10 surveys are dated 29/07/2015, before any production or injection (records start Dec 2019 or later),
     so all are natural state.
   - `Data_dat` matches `Data_json` exactly (266 points).
   - All 266 points map to blocks through `gTE14515_wells.json`. My own point-in-polygon check of the wellheads
     against the GRID section of `gTE14515.dat` gives the same columns.
   - The ELEME x/y in the .dat are rounded to 3 significant figures, so I took the geometry from the GRID file
     instead.
2. **Reference run** (no upflow, cold): 959 time steps to 1e16 s, the same as the documented baseline.
   - RMS 109.9 °C. The hottest block in the whole model is 154 °C, so the reference model has no hot system at
     all.
3. **Upflow choice** (reasons in `data_interpretation.md`):
   - Blocks: `arz69`, `ary69`, `arx69`, `ajf69`. These are the 1 km² block of 500 m columns under WELL-10 (arz)
     and WELL-2 (ajf) and between them.
   - Why there: WELL-10 is the hottest well (268.7 °C) and is within 2-12 °C of boiling point for depth from -25
     to -350 mRL. WELL-2 is 267 °C at -550 mRL and heats up again below -1500 mRL, to 254 °C at -2348.
   - WELL-3 and WELL-6 cool off strongly at depth, so they sit over lateral outflow, not over the upflow.
   - Source name suffix `77`, mass source, one enthalpy for all blocks.
   - Enthalpy 1250 kJ/kg (liquid at about 283 °C). This is above the 1180 kJ/kg floor, and the fluid has to stay
     hotter than 268.7 °C after conductive losses on its way up from -3250 mRL.
   - The enthalpy was fixed before the runs and not changed.
4. **Two cold runs** with 5 and 10 kg/s per block. Both are inside the allowed range of 0.5-50 kg/s.
5. **Steady-state check:** a restart of the 10 kg/s model from its own SAVE.

## Results
Mapping: `gTE14515_wells.json` `Blocks` elevation intervals, model temperature of the containing block, all 266
points in all 10 wells.

Weights: no calibration skill was available, so I could not apply its default weights. Every well has weight 1,
so **the weighted RMS equals the unweighted RMS** below. "Mean of well RMS" is given as a third, per-well-balanced
number.

| Run | Upflow | Steps | RMS all (°C) | Bias | Mean of well RMS | Max T in model |
|---|---|---|---|---|---|---|
| reference_cold | none | 959 | 109.9 | -81.2 | 92.7 | 154 °C |
| upflow_q5_cold | 4 x 5 kg/s, 25 MW | 916 | 50.6 | -17.0 | 45.2 | 279 °C |
| **upflow_q10_cold** | 4 x 10 kg/s, 50 MW | 910 | **40.3** | **+12.4** | 37.8 | 284 °C |

Per-well RMS in °C (bias in brackets; positive means the model is too hot):

| Well | n | Reference | Q5 | **Q10** | Comment on Q10 |
|---|---|---|---|---|---|
| WELL-1 | 19 | 30.3 (-26.6) | 51.7 (+50.7) | **75.4 (+74.1)** | conductive margin, far too hot |
| WELL-2 | 33 | 166.4 (-151.0) | 71.0 (-63.1) | **18.5 (-10.6)** | good below -1000 m; outflow peak at -550 m about 30 °C too cold |
| WELL-3 | 30 | 156.9 (-144.4) | 51.1 (-12.4) | **48.4 (+28.3)** | shallow part good; deep reversal (≈175 °C) missing, model ≈260 °C |
| WELL-4 | 22 | 12.7 (+12.7) | 16.2 (+15.9) | **21.3 (+20.3)** | cold recharge well, slightly too warm |
| WELL-5 | 26 | 75.8 (-67.3) | 21.1 (+15.0) | **44.1 (+41.9)** | too hot at depth |
| WELL-6 | 28 | 108.2 (-93.7) | 54.4 (-38.5) | **32.3 (-8.8)** | outflow peak too cold, deep part too hot |
| WELL-7 | 32 | 80.1 (-66.8) | 31.9 (-22.4) | **15.9 (-2.6)** | close |
| WELL-8 | 29 | 17.2 (-10.4) | 10.1 (-3.3) | **7.7 (+2.7)** | good |
| WELL-9 | 30 | 108.8 (-86.8) | 29.5 (-2.3) | **46.7 (+39.9)** | too hot below -1000 m |
| WELL-10 | 17 | 170.4 (-154.6) | 114.7 (-106.5) | **67.6 (-63.4)** | shallow upflow zone 60-80 °C too cold |

Profiles: `outputs\downhole_profiles.png` (measured points, with model curves for the reference, Q5 and Q10 runs).

## Cold-start and convergence evidence (upflow_q10)
- Cold start from the reference `.incon`, the same initial state as the reference model:
  - 910 time steps to t = 1.0e16 s.
  - The log contains `END OF TOUGH2 SIMULATION RUN`, with 0 `error` or `severe` lines and 0
    `ROOT NOT BOUNDED IN FALSI` lines.
  - 261 time-step reductions during the run (normal for these models; the reference had 277).
  - The last Newton residual was 7.7e-5.
  - Wall time was 751 s with three runs in parallel.
- Restart from that SAVE (`20261211_101450_upflow_q10_restart_from_cold_save`): 44 steps to 1e16 s, maximum change
  of 4.4e-9 °C and 0.0 Pa over all 14913 blocks, and an identical RMS (40.29 °C). The cold-start state is
  stationary.
- Two-phase blocks: 2002 in Q10 against 1993 in the reference. Almost all are in the unsaturated zone near the
  surface (EWA air-water). Only 1-2 mapped observation points per well sit in two-phase blocks.
- The maximum pressure did not increase (364 bar, against 365 bar in the reference), so the 40 kg/s does not
  cause a deep overpressure problem.

## Interpretation [interp]
- The rate bracket shows a trade-off that rate alone cannot resolve:
  - Going from 5 to 10 kg/s fixes WELL-2, -6 and -7 and improves WELL-10.
  - The same step overheats WELL-1, -5, -9 and the deep part of WELL-3.
  - The best total RMS for this structure is probably around 8-10 kg/s per block, still near 40 °C.
- The model profiles are broad, smooth curves. The data show a near-boiling column at WELL-10 and thin, hot outflow
  tongues at -300 to -800 mRL, with cooler rock below them (WELL-3, -6, -7, -9).
  - Reproducing that needs a permeable vertical path above the upflow, through the 1e-16 m² layers at about -150
    to -550 mRL in these columns [reference model].
  - It also needs a permeable lateral outflow layer at about -500 m, and tighter deep rock under the outflow
    wells. These are permeability changes (pre-approved kh/kv multipliers), which this task excluded.
- WELL-1 (east margin) becomes too hot because heat from the upflow spreads east at depth. This is consistent with
  too much deep horizontal permeability or transmissivity relative to vertical in that direction.

## Recommended next step
- Keep these 4 blocks and 1250 kJ/kg, with about 8-10 kg/s per block, as the starting point.
- Calibrate kh/kv multipliers per rock type. Priorities:
  1. Vertical permeability of the fault-C columns (arz, ary, arx, ajf) through the 1e-16 caps.
  2. Horizontal permeability at the -300 to -800 mRL outflow level toward WELL-3, -6, -7, -9.
  3. Lower deep permeability on the east side (WELL-1, -5).
- Then run a new cold-start check.

## Files
- `outputs\report.md` (this file), `outputs\data_interpretation.md`, `outputs\downhole_profiles.png`,
  `outputs\runs.txt`.
- Each run folder holds the input .dat (upflow lines `arz77`, `ary77`, `arx77`, `ajf77` appended to GENER), the
  log, SAVE, LISTING, H5, `walltime.txt`, `upflow.txt` and `misfit.json` (per-point residuals).
- Helper scripts are in `scratch\`:
  - `prep_upflow.py`, `run_one.py`: build and run.
  - `evalrun.py`: misfit and log checks. Its SAVE parser handles Fortran-style exponents.
  - `plot_cmp.py`: profile plot.
  - `geom.py`: column geometry from the GRID file.
  - `wells_summary.py`: data checks.
- Nothing in `baseline\` was modified.
