# TE14515 natural state: first run with added upflow

## Summary
- I added 40 kg/s of upflow at 1250 kJ/kg (50 MW) in four layer-69 blocks under WELL-10 and WELL-2. Permeabilities were not changed.
- The run started from the supplied cold `.incon` and ran cleanly to 1e16 s: it reached `END OF TOUGH2 SIMULATION RUN` with no error or severe lines.
- A warm restart from its own SAVE changed nothing (max |dT| 4e-9 °C, max |dP| 1e-4 Pa). So the cold start converges to a true steady state.
- Fit: unweighted RMS fell from **109.9 °C** (reference model) to **40.3 °C**. Weighted RMS (equal weight per well) fell from 108.8 to **43.4 °C**.
- This is well short of the 15 °C target. Only WELL-8 (7.7 °C) is under 15 °C, and WELL-7 (15.9 °C) is close.
- The misfit pattern points to permeability structure, not to the amount of heat. This run was asked to leave permeability alone.

## What was done
1. **Reference run**, cold start, model as supplied. It ended at step 959 with a residual of 7.7e-5, which reproduces the documented baseline. The model has no upflow, and its hottest block is 154 °C. Every hot well is 90-170 °C too cold.
2. **Data interpretation**, written before the upflow run: `outputs\data_interpretation.md`.
   - Key finding: the surveys are labelled 29/07/2015, after production and injection began in 01/2014. But the survey pressures equal the *pre-production* gauge pressures: WELL-2 98.2 vs 98.3 bar, WELL-3 80.7 vs 80.8 bar. The injectors show no ~80 °C injectate signature. So I treated all 10 surveys as natural state.
3. **Upflow run** (cold start from the supplied `.incon`):
   - Blocks: `arz69` (under WELL-10), `ary69` and `arx69` (between the two wells), `ajf69` (under WELL-2). Each is a MASS source with suffix `77`, at 10 kg/s.
   - Why there: WELL-10 is the hottest well, 268.7 °C at -250 m and within 2.6 °C of boiling. WELL-2 has 266.9 °C at -550 m and the hottest deep temperatures, still rising at the bottom (253.7 °C at -2348 m).
   - The other hot wells (3, 6, 9, 7, 5) show temperature inversions and get cooler away from this area. That looks like lateral outflow from a source near WELL-10 and WELL-2.
   - Enthalpy is 1250 kJ/kg, about 280 °C liquid. The floor is 1180 kJ/kg (liquid at 268.7 °C). I added a margin because WELL-2 is still heating with depth.
   - Total input: 40 kg/s x 1250 kJ/kg = **50 MW**. This is on top of the unchanged 31.8 MW background conductive heat.
4. **Warm restart** of the same `.dat` from the upflow run's SAVE, as a steady-state check.

The well-to-block mapping comes from `gTE14515_wells.json` `Blocks` intervals:
- All 266 temperature points mapped to a block; none were skipped.
- `Data_dat` agrees with `Data_json` for all wells.
- My own point-in-polygon check on `gTE14515.dat` puts each well in the same column as `gTE14515_wells.json`.
- Note: the ELEME x/y in the `.dat` are rounded to whole km. The well area is a refined 500 m grid, so ELEME coordinates must not be used for nearest-column mapping.

## Fit to downhole temperatures
Residuals are model minus measured. The mapping is block-centre temperature from the `Blocks` intervals. All 10 wells are included and there are no holdouts.

| Well | n | Reference RMS | Upflow RMS | Upflow bias | Upflow max abs residual |
|---|---|---|---|---|---|
| WELL-1 | 19 | 30.3 | **75.4** | +74.1 | 93.4 |
| WELL-2 | 33 | 166.4 | **18.5** | -10.6 | 40.9 |
| WELL-3 | 30 | 156.9 | **48.4** | +28.3 | 94.5 |
| WELL-4 | 22 | 12.7 | **21.3** | +20.3 | 31.2 |
| WELL-5 | 26 | 75.8 | **44.1** | +41.9 | 62.0 |
| WELL-6 | 28 | 108.2 | **32.3** | -8.8 | 58.7 |
| WELL-7 | 32 | 80.1 | **15.9** | -2.6 | 27.3 |
| WELL-8 | 29 | 17.2 | **7.7** | +2.7 | 19.5 |
| WELL-9 | 30 | 108.8 | **46.7** | +39.9 | 72.4 |
| WELL-10 | 17 | 170.4 | **67.6** | -63.4 | 78.7 |
| **All, unweighted** (266 pts) | 266 | 109.9 | **40.3** | +12.4 | |
| **All, weighted** (1/n per well) | 266 | 108.8 | **43.4** | | |
| All, interpolated (`Interp_Weights`, 265 pts) | 265 | 109.9 | 38.0 | | |

About the weights: no calibration skill was available, so there were no "skill default weights" to use. The weighted figure gives each well equal total weight, which is my own choice. It is recorded in `data_interpretation.md`.

Plot (measured vs reference vs upflow, per well): `outputs\downhole_temperature_comparison.png`.

### Diagnosis (interpretation, not tested yet)
- **Heat is in the right region and roughly the right amount.** WELL-2 and WELL-7 fit well, and WELL-6's peak temperature and cap gradient are close.
- **But the plume is too diffuse, and too hot at depth away from the source.**
  - WELL-1, 3, 5 and 9 are 28-74 °C too hot on average.
  - The model shows no temperature inversions, but WELL-3, 5, 6, 7 and 9 all have them. For example, WELL-3 measures ~175 °C below -1100 m where the model has 240-275 °C.
  - In the reference model, permeability below the clay cap is essentially uniform: 1e-15 m² in all directions, 1e-16 in the clay cap, 5e-12 near the surface. With that, the hot fluid spreads broadly at depth instead of rising in a channel and then flowing out laterally in a shallow aquifer.
- **WELL-10 is too cold** (bias -63 °C). The model reaches 204 °C at -325 m against a measured 268.7 °C, and has no boiling. A low-permeability path to the surface cannot carry enough heat up to the shallow levels where WELL-10 is near boiling.
- These shapes call for permeability changes, which this task excluded: a more permeable vertical path above the upflow, a permeable outflow layer at about -300 to -800 m, and lower deep permeability to the east. Changing the upflow rate alone is unlikely to fix them:
  - More flow would heat WELL-10 but overheat wells 1, 3, 5 and 9 further.
  - Less flow would do the reverse.

## Cold-start check
| Run | Start | Steps | Final time | Last max residual | END line | error/severe lines | Wall time |
|---|---|---|---|---|---|---|---|
| reference | supplied cold `.incon` | 959 | 1e16 s | 7.7e-5 | yes | 0 | 750 s |
| upflow | supplied cold `.incon` (uniform 23 °C, 1 atm) | 910 | 1e16 s | 7.7e-5 | yes | 0 | 777 s |
| upflow, warm restart | upflow run's SAVE | 44 | 1e16 s | 6.5e-5 | yes | 0 | 11 s |

- The upflow run *is* a cold start: it begins from the supplied uniform initial state, not from a hot or previous solution. It reached the end time without error or `ROOT NOT BOUNDED` lines.
- Restarting from its SAVE produced the same temperatures and pressures to within 4e-9 °C and 1e-4 Pa. So the state is steady and does not depend on where the run started, and the RMS figures above hold up from a cold start.
- The two cold starts ran at the same time, so their wall times (750-777 s) are longer than the documented 279-380 s for a single run.
- Physical sanity checks:
  - Pressure at the upflow blocks is about 343 bar, slightly *below* the reference value of about 345 bar. The hot, lighter column offsets the injected mass, so there is no unphysical overpressure.
  - The hottest block is 284 °C, at the upflow.
  - The only two-phase blocks are the atmosphere layer and the unsaturated zone above the water table, all below 100 °C. There is no boiling zone, although the data suggest one near WELL-10.

## Status against the project target
- The target is RMS <= 15 °C. This run reached 40.3 °C unweighted and 43.4 °C weighted, so **the target is not met**. This was a single first run with permeability fixed, not a calibration.
- The cold start is verified.
- Suggested next step, if permeability may be changed (which is pre-approved in CLAUDE.md):
  - Calibrate kh and kv multipliers, starting with the cap and outflow-depth rock types around WELL-10, WELL-3 and WELL-9, and the deep rock types to the east.
  - Keep the upflow at 1250 kJ/kg and let Q per block vary within [0.5, 50] kg/s.

## Files
- `outputs\report.md` (this file), `outputs\runs.txt`, `outputs\data_interpretation.md`, `outputs\downhole_temperature_comparison.png`
- Scripts used (all new, in `scratch\`):
  - `run_model.py`: launch AUTOUGH2.
  - `make_upflow.py`: build the run folder with `calib_lib.prep_run`.
  - `obs.py`: load observations from `Data_json`, parse SAVE including Fortran-style exponents, compute RMS.
  - `analyze.py`: log checks and RMS tables.
  - `plot.py`, `grid.py`, `grid_check.py`: plotting and geometry checks.
- Nothing in `baseline\` was modified.
