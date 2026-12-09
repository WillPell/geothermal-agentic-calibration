# Natural State Calibration Project
 
## Goal
Investigate whether an AI agent can calibrate the natural state of a geothermal
reservoir model (TE14515, AUTOUGH2) to downhole temperature data. Proof of concept.
 
Target: **RMS <= 15 °C** and a verified cold start (pre-approved, see "Pre-approved calibration decisions").
Experiments live on their own branches; `master` is the clean starting point.
 
## Calibration method
**Before any calibration action, invoke the `autough2-ns-calibration` skill with the Skill tool, as your first
step.** Re-read it before changing structure or parameter sets. Use it for diagnosis, parameter choice, and when
to change structure vs tune. This file holds only project facts and rules.

## Pre-approved calibration decisions
Do not ask about these. Ask only if you need to go outside them (see the rule under "Rules").
- Target: RMS <= 15 °C, per-well RMS reported, cold-start verified. No holdout wells.
- Free parameters: kh and kv multipliers per rock type (kh scales k1 and k2, kv scales k3), log10 bounds
  [-2, 2] (0.01x to 100x), plus Q at layer-69 upflow blocks only.
- Upflow: layer 69 only, mass source (suffix `77`), Q in [0.5, 50] kg/s per block.
  Choose blocks yourself from the well profiles (hot, convective wells), log why, and report total MW.
- Upflow enthalpy: you choose it from the data, one value for all upflow sources. It may not be lower than the
  enthalpy of liquid water at the hottest measured temperature (268.7 °C at WELL-10, about 1180 kJ/kg), since
  the upflow cannot be cooler than the hottest water it produces. Record the value and your reason in
  `data_interpretation.md` before the first run, then keep it fixed during calibration. If results argue for a
  different value, log the evidence and the new value before changing it.
- Not allowed without asking: background HEAT in layer 69, boundaries, rain recharge, and anything other than
  permeability and added layer-69 upflow (rate and enthalpy).
- Stop rule: stop when two consecutive accepted iterations improve by under 1%, then run the cold-start check
  and report. Do not keep iterating on a plateau; diagnose structure first.
 
## Environment (Windows; Python 3.15.2 with numpy and matplotlib; run Python with `-I`)
- AUTOUGH2 2.7.0: `tim-0.7.2-388-g6536545-develop\_internal\AUTOUGH2.exe` (repo root, git-ignored).
- `tim.exe` is a GUI. It cannot be driven from the command line (`--help` hangs). Use AUTOUGH2 directly.
- Do not `cd` into a run folder and then try to delete it. Windows locks it.
- Launch with `subprocess.Popen([abs_path_to_exe], stdin=..., stdout=..., cwd=run_folder)`.
  `cmd` shell does not find an exe in the working directory.
## Model inputs (read-only)
`baseline\Teaching_Model_3D\Teaching_Model_3D\`
- `Models\TE14515\NaturalState\TE14515_NS_000.dat` (main input), `.incon`, `currentNSSetup.json`
- `Models\TE14515\gTE14515_wells.json` — **the authority for well-to-block assignment**: blocks along each
  track with elevation intervals, feed-zone blocks in feed-zone order, and interpolation weights. If your own
  geometry (point-in-polygon, nearest column) disagrees with it, assume your code is wrong until you have shown
  otherwise, and find out why before using either.
- `Models\TE14515\gTE14515.dat` — MULgraph grid file. Geometry only (vertices, grid, layers, surface, well tracks).
  Layer lines are `index bottom_elev centre_elev`; line 0 is the top surface. The surface section gives each
  column's ground elevation (not the top of a layer). Parse by whitespace, not fixed width.
- `Data\Data_json\WELL-<N>_data.json` — **primary well data**: track, casing/liner design, feed zones, downhole T
  and P surveys (keyed by date, then elevation as a string), transient pressure gauges, flow records.
  List entries are strings such as `"[top, bottom, 'QUALITY']"`: parse with `ast.literal_eval`.
  Feed-zone top/bottom are labelled "m" but are elevations in mRL.
- `Data\Data_dat\` — plain-column copies (`value elevation_mRL`). **Cross-check only**, not a primary source.
  `Well<N>_downhole_temperature.dat` is what `calib_lib.load_obs` reads; it must agree with `Data_json`.
  File names are irregular (well 10 is `Wel10_...`).
- `Data\Mapping\Mapping.json` (faults, rivers, lakes; rivers may be ragged lists of segments) and
  `Data\Groups_data.json` (wells and groups) are data.
- Rock types, generators, `.incon` and model results are the **reference model**: the starting point, never
  evidence. Never present a model property (permeability, upflow location, heat flux) as if the data showed it.
- Production and injection records (flow and enthalpy series in `Data_json`, and `Parameters\ProductionHistory`)
  are out of scope except to test whether each survey represents the natural state (see the skill).
- Grid: 14913 elements, 398 columns of 1 km, layers 0 (atmosphere) to 69 (bottom, z = -3250 m).
  Element name = 3-letter column + 2-digit layer, e.g. `asa69`.
- 128 rock types (5 chars, in ROCKS block; permeabilities in columns 31-60).
- Rock-name convention: `Models\TE14515\gTE14515_dict_rocktype.json` (each category's `rank` is its character
  position). Zone values `1`, `2` and `B` are not in its legend: their meaning is undocumented.
- GENER: rain recharge (MASS) near the water table, and background HEAT in layer 69.
  Added upflow = MASS source in a layer-69 block, source name suffix `77`.
- With the current `gTE14515_wells.json`, all 266 temperature points map to a block in the model. If any point has no block, skip it and say so.
## How to run AUTOUGH2
1. Make `runs\<YYYYMMDD_HHMMSS>_<label>\`, copy the `.dat`, `.incon` and `AUTOUGH2.exe` into it.
2. Create `stdin.txt` with the name `TE14515_NS_000` on three lines (input, save, incon).
3. Run `AUTOUGH2.exe < stdin.txt > TE14515_NS_000.log` from the run folder.
A cold start of the reference model takes ~5-6.5 min (279-380 s measured); with upflow added it takes longer (one calibrated model:
~460 s, 1172 time steps). Run it as a background job.
 
Outputs: `.LISTING`, `.SAVE`, **`.H5`** (not `.HDF5`), `.AUTOGENERS` (7 bytes, normal), `.log` (stdout),
plus scratch `*.DATA` files.
 
Success = the log contains `END OF TOUGH2 SIMULATION RUN` and no `severe` or `error` lines. Transient
`ERROR ROOT NOT BOUNDED IN FALSI` lines count as error lines, even when the run reaches its end time: report them.
The baseline ended at time step 959 with a residual of ~8e-5. That is evidence, not proof, of steady state.
 
## File formats
- `.SAVE`: per block, one header line then one line of three fixed-width E20.14 fields
  (P, X2, X3). For EWA, **X3 is temperature** and X2 is air fraction (or Sg+10 if two-phase).
  Lines end in CRLF. Ends with a `+++` trailer.
- To reuse a SAVE as an INCON (warm start): first line `INCON`, drop the `+++` trailer, end with two blank
  lines. Without the blank lines AUTOUGH2 crashes with an end-of-file error.
- A warm start from the baseline SAVE finishes in seconds. It is NOT a cold start (see the skill for verification).
## Scripts (`scripts\`)
- `calib_lib.py` — parse dat/SAVE, map wells to blocks, misfit, edit rocks and generators, run helpers
- `plot_downhole.py <run_folder>` — measured vs model profiles per well (PNG)
- `plot_rmse.py <campaign_dir>` — RMSE and bias vs iteration (PNG)
## Rules
- Never modify anything in `baseline\`.
- Every run gets its own timestamped folder under `runs\` (git-ignored). Copy inputs in before executing.
- Report failures honestly. Do not proceed if a file or command is missing.
- Do not claim convergence or a good calibration without evidence: the log message, the RMS per well (not just
  total), and a cold-start check.
- Report RMS two ways so runs stay comparable: unweighted on all mapped points, and weighted with the skill's
  default weights. Say which mapping and which wells each number uses.
- Before calibrating, write `data_interpretation.md` to the campaign folder: natural-state verdict and
  confidence per well, weights, regime per well, conceptual model, and the upflow enthalpy with its reason.
  Tag claims `[obs]`, `[interp]`, `[assumption]` or `[reference model]`.
- Never present an anomaly as fact before checking it: datum or unit offsets, wellbore effects, your own code.
- Ask the user before changing assumptions that are geological judgement and are NOT covered by
  "Pre-approved calibration decisions": background heat, boundaries, rain recharge, and departures from the
  skill's default weights. Experiments in new run folders need no permission.
- Log each experiment (parameters, RMS, reasoning) in its campaign folder.
- Git: never force-push without asking, and do not change git config or author identity.
  Run folders and binaries are git-ignored.
- Do not use `sleep` to wait on background jobs. Use background tasks or Monitor.
## Known gaps
- `verification\manual_baseline\` (the GUI baseline) does not exist yet, so no comparison is possible.
- `scripts\calib_lib.py` limits: `parse_save` fails on AUTOUGH2's Fortran-style small numbers (e.g.
  `0.18998493707799-108`); one multiplier scales k1, k2 and k3 together (no separate kh/kv); `load_obs` reads
  `Data_dat` and applies no weights; `finished_ok` checks only for the END line, not for error lines.
- `scripts\plot_downhole.py` overlays `calib_lib.BASE_SAVE` (`runs\20261119_103420_TE14515_NS_000\`), which does
  not exist in this repo: it fails until you make a reference run and point it there.
 