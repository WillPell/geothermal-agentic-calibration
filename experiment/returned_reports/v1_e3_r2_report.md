# TE14515 - first natural-state run with added upflow

## What I ran
- **Upflow:** mass sources (suffix `77`) in three layer-69 blocks, **8 kg/s each (24 kg/s in total) at 1250 kJ/kg**. That adds **30 MW** of heat (Q × h). Background HEAT, rain recharge, boundaries and **all permeabilities are unchanged**.
  - `arz69` is beneath WELL-10, the hottest well (268.7 °C) and the only one in the upflow regime.
  - `ary69` is on mapped Fault 3, between WELL-10 and WELL-2.
  - `arx69` is on mapped Fault 1, about 300 m from where Faults 1 and 3 cross, next to the WELL-2 and WELL-3 columns.
- **Why there:** the three hottest wells (WELL-10, -2 and -3, 261–269 °C) surround the crossing of Faults 1 and 3. The outflow wells (WELL-6, -7, -9 and -5) get cooler with distance from that area.
- **Enthalpy reason:** 1250 kJ/kg is liquid water at about 283 °C.
  - The upflow must be hotter than the hottest water it produces: 268.7 °C, about 1180 kJ/kg.
  - It also loses some heat on its 3 km rise.
  - WELL-2's deep gradient extrapolates to about 275 °C at the model base.
  - I recorded the value in `data_interpretation.md` before the run.
- **Heat check:** conduction through the cap alone is about 6–10 MW, from the measured near-surface gradients of 0.5–0.66 °C/m. The lateral outflow carries more on top of that, so tens of MW is plausible.
- **Comparison run:** I also ran the supplied model with no upflow, from the same `.incon`.

## Fit to downhole temperatures
- **Mapping:** `gTE14515_wells.json`, all 10 wells and all 266 points (none skipped, no holdouts).
- **Weighted RMS:** the skill's default weights times the natural-state confidence factor (high: WELL-2 and -3; low: WELL-1 and -5; medium: the rest).
- **Residual** = model − measured.

| Well | n | Reference RMS | Reference wRMS | **Upflow RMS** | **Upflow wRMS** | Upflow bias |
|---|---|---|---|---|---|---|
| **All** | 266 | 109.9 | 127.5 | **44.6** | **47.9** | −10.1 |
| WELL-1 | 19 | 30.3 | 33.5 | 53.1 | 53.1 | +52.0 |
| WELL-2 | 33 | 166.4 | 178.5 | 64.8 | 68.6 | −59.1 |
| WELL-3 | 30 | 156.9 | 168.2 | 46.5 | 45.4 | +2.7 |
| WELL-4 | 22 | 12.7 | 12.7 | 15.7 | 16.2 | +15.4 |
| WELL-5 | 26 | 75.8 | 78.3 | 24.3 | 27.7 | +19.9 |
| WELL-6 | 28 | 108.2 | 116.9 | 42.6 | 44.9 | −23.5 |
| WELL-7 | 32 | 80.1 | 88.1 | 23.7 | 26.1 | −13.1 |
| WELL-8 | 29 | 17.2 | 17.7 | 8.1 | 8.2 | −0.2 |
| WELL-9 | 30 | 108.8 | 121.0 | 28.9 | 30.9 | −1.6 |
| WELL-10 | 17 | 170.4 | 180.5 | 96.1 | 97.8 | −89.8 |

With no upflow, the supplied model is far too cold everywhere (RMS 110 °C). With 30 MW of upflow the RMS is 44.6 °C unweighted and 47.9 °C weighted, still about three times the target. Only WELL-8 is within 15 °C.

The profiles are in `outputs\profiles_reference_vs_upflow.png`. Point-by-point residuals are in `runs\20261210_140419_upflow24_h1250_cold\residuals.csv`.

**Why it doesn't fit, from the profile shapes:**
1. **The hottest wells are far too cold in the reservoir.** At WELL-10, −250 m, the model gives 157 °C against 269 °C measured. WELL-2 is about 90 °C low at −550 m. The model profile is conductive where the measured one is convective: with the supplied 1e-15 m² isotropic rock below the cap, including the fault-zone rock types, the injected fluid cannot rise quickly.
2. **The outflow wells have the wrong shape.** WELL-2, -3, -5, -6, -7 and -9 all show a hot tongue at about −300 to −800 m with cooler rock below it (inversions of 13–98 °C). The model rises steadily with depth instead. So it is too hot deep down (WELL-3: 260 °C against 175 °C below −1100 m) and too cold in the tongue. Changing Q only shifts these profiles up or down; it cannot create an inversion.
3. **Heat spreads sideways at depth.** WELL-1, 3.5 km east, warms by about 70 °C. Model feed-zone pressures at WELL-2, -3 and -9 rise by 6–9 bar. Overall the feed-zone pressure RMS goes from 4.6 to 5.9 bar (block-centre values, a rough check).
4. **The cold wells read about 10 °C too warm near the surface.** At the tops of WELL-4, -2 and -9 the model gives 23–25 °C against 12–17 °C measured. This comes from the reference model's surface temperature, a boundary I may not change without asking.

The skill treats a wrong profile shape as a structural problem, not a tuning one. The next step would be the pre-approved permeability calibration: kh and kv multipliers on the fault-zone rock types around arz/ary/arx/ajf to open a vertical path, kh on the −300 to −800 m layers to carry the outflow, then re-tuning Q. The task said to leave permeabilities alone, so I stopped here.

## Does it hold up from a cold start?
Yes, numerically.
- **The run is a cold start.** It started from the original baseline `.incon` and reached t = 1e16 s at step 936 (563 s).
- **The log is clean.** It has `END OF TOUGH2 SIMULATION RUN` and no error, severe or ROOT NOT BOUNDED lines. The last steps had dt of about 2.6e15 s and a maximum residual of about 8e-5.
- **It is at steady state.** A restart from its own SAVE ran to 1e16 s in 44 steps with no errors. No block changed by more than 0.0001 °C or 0.0001 bar.
- **No steam formed in the reservoir.** The only gas-bearing blocks are the unsaturated zone near the surface at about 23 °C, the same as in the reference run.

The model is stable; it is the fit that falls short.

## Data notes (details in data_interpretation.md)
- **Survey dates:** all surveys are labelled 29/07/2015, after production started in 2014.
  - **WELL-2 and -3, high confidence:** their survey pressures match the first gauge readings from 01/01/2014 within 0.1 bar.
  - **WELL-4, -6, -7, -8, -9 and -10, medium:** their feed zones lie within the 3 bar tolerance of the pressure trend from the gauge-checked wells.
  - **WELL-5, low:** it is an injector and the formation is hotter than the injected water, so injection cooling could be hidden.
  - **WELL-1, low:** one feed zone is 3.3 bar off the trend, just outside tolerance.
- **WELL-1 wellhead:** it is at 15 mRL, but its model column's surface is at 120 mRL. I have not resolved this. No data point lies above the model surface.
- **Data cross-check:** `Data_dat` agrees exactly with `Data_json` for all wells.

## Files
- Write-ups: `outputs\report.md` (this text), `data_interpretation.md`, `experiment_log.md`, `runs.txt`
- Results: `profiles_reference_vs_upflow.png`, `ns_test_output.txt`
- `outputs\scripts\`: `obs.py` (data, weights, SAVE parser that handles the Fortran-style small numbers, RMS), `ns_test.py`, `geom.py`, `run_model.py`, `evaluate.py`, `plot_profiles.py`
- Each run folder also has `evaluation.json` and `residuals.csv`.
- `scripts\calib_lib.py` was used unchanged to edit the `.dat` and launch the runs.
