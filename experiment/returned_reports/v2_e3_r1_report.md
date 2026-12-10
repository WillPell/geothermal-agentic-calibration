
# TE14515 – first run with upflow added

## What was run
- **Upflow:** four mass sources in layer 69 (names end in `77`), 5 kg/s each. That is 20 kg/s in total, 25.0 MW, at an enthalpy of 1250 kJ/kg (liquid at about 284 °C).
  - `arx69`: where mapped Faults 1 and 3 cross, between WELL-10 and WELL-2.
  - `ajf69`: under WELL-2, which heats up again to 254 °C at -2348 mRL.
  - `arz69`: under WELL-10, the hottest well (268.7 °C) and the only one with a near-isothermal (convective) section.
  - `arw69`: on Fault 1, between WELL-10 and WELL-3.
- **Why these blocks:** the three hottest wells (10, 2 and 3) sit around the Fault 1 / Fault 3 crossing. The outflow wells (6, 9, 7 and 5) peak at -450 to -750 mRL, and the peak drops with distance from that cluster.
- **Why this enthalpy:** the floor is 1179 kJ/kg, liquid at the hottest measured 268.7 °C. I kept the margin above it small for two reasons:
  - WELL-10 is near-isothermal and close to the sources.
  - WELL-10 is only 2.6 °C below boiling at -150 mRL.
- **Rate:** 5 kg/s per block is a first guess. The data hold no independent estimate of natural heat flow to check the 25 MW against.
- **Recorded first:** the blocks, enthalpy and rate were written in `data_interpretation.md` before the run.
- **Permeabilities:** left at the reference values. The constraint check passes, so nothing else in the model changed.
- **Runs, in order:**
  1. A cold run of the unchanged reference model, as a baseline for comparison.
  2. The upflow model, warm-started from the reference model's end state.
  3. A cold-start check: the same input file run from the original initial conditions.

## Fit to downhole temperatures
These numbers use the well-to-block file and all 266 points in all 10 wells; none were skipped. The weighted RMS uses the skill's default weights times each well's natural-state confidence.

| | Reference (no upflow) | Upflow run |
|---|---|---|
| RMS, unweighted, 266 points | 109.90 °C | **55.02 °C** |
| RMS, weighted | 129.21 °C | **60.90 °C** |
| Bias | -81.2 °C | -18.3 °C |
| Feed-zone pressure RMS (18 feeds) | 4.64 bar | 5.77 bar |

| Well | RMS, reference (°C) | RMS, upflow (°C) | Weighted RMS, upflow (°C) | Bias, upflow (°C) |
|---|---|---|---|---|
| WELL-1 | 30.3 | 56.5 | 56.5 | +55.4 |
| WELL-2 | 166.4 | 84.6 | 89.5 | -75.7 |
| WELL-3 | 156.9 | 54.8 | 54.1 | -14.0 |
| WELL-4 | 12.7 | 15.7 | 16.2 | +15.5 |
| WELL-5 | 75.8 | 25.5 | 29.1 | +20.2 |
| WELL-6 | 108.2 | 54.0 | 57.1 | -37.1 |
| WELL-7 | 80.1 | 28.5 | 31.3 | -18.5 |
| WELL-8 | 17.2 | 10.2 | 10.2 | -3.4 |
| WELL-9 | 108.8 | 31.9 | 35.0 | -6.6 |
| WELL-10 | 170.4 | 122.4 | 126.3 | -113.4 |

The profile shapes are wrong (see `profiles_upflow1.png`, which overlays the reference run):
- **No shallow hot reservoir:** wells 10, 2 and 3 measure 260-269 °C at -250 to -550 mRL. The model gives smooth conductive curves there instead, and WELL-10 is about 140 °C too cold at -250 mRL.
- **Heat spreads sideways at depth:** WELL-1 is 55 °C too hot, and the deep parts of WELL-3 and WELL-5 are too hot. Meanwhile the shallow parts of the hot wells are far too cold.
- **Outflow peaks missing:** the peaks at -500 to -750 mRL in wells 6, 7, 9, 2 and 3 are absent or weak.
- **No two-phase zone:** no block above 110 °C turned two-phase.

**Diagnosis.** This matches two rows of the skill's diagnosis table: the heat spreads at depth instead of rising, and the outflow peaks are not reproduced. Both point to permeability structure, not heat input.
- The reference permeabilities are almost uniform: 1e-15 m² everywhere and 1e-16 m² in the clay cap.
- That leaves no vertical path above the sources and no sideways outflow layer.
- More upflow would only heat the deep conductive field further and make WELL-1 and WELL-5 worse.
- **Next step:** raise vertical permeability in the fault rock types above the sources (Fault C types along Fault 3, and the Fault 1 columns). Raise horizontal permeability at -450 to -750 mRL toward wells 6, 7 and 9. I did not do this because the task said to leave permeability alone.

## Cold start: it holds up
- **Same inputs:** the input file was byte-identical to the warm run's, and the initial conditions were the original reference ones.
- **Clean run:** it reached the end time of 1e16 s in 943 time steps (545 s). The log has the end message and no error lines of any kind, including the `ROOT NOT BOUNDED IN FALSI` lines. The warm run was also clean.
- **Same answer:** cold and warm states differ by at most 2e-9 °C and 1e-9 bar, and the RMS is identical (55.02 / 60.90 °C).

So this is a reproducible steady state. It just doesn't fit the data well.

## Caveats
- **Low-confidence wells:**
  - WELL-1 has a marginal pressure miss of -3.3 bar against a 3 bar tolerance.
  - Injectors 5 and 8 are hotter than their injectate, so cooling could be hidden.
  - This changes only the weighted numbers.
- **Upflow placement:** chosen from the data but not tested against alternatives. A deeper temperature log in WELL-10, which stops at -350 mRL, would show whether the upflow is focused there or spread along Fault 1.

