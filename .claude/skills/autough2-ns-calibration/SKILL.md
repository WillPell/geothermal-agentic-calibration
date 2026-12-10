---
name: autough2-ns-calibration
description: Method and tested helper scripts for calibrating an AUTOUGH2/TOUGH2 geothermal natural-state model to downhole temperature data. Load it as the first step of ANY natural-state calibration work, even a small part, including writing the data interpretation (natural-state test per well, wellbore effects, regimes, weights, conceptual model), choosing upflow blocks or permeability groups, running or warm-starting a forward run, computing per-well RMS, checking parameter constraints, running an optimiser iteration, diagnosing misfit from profile shapes, and cold-start verification. Use it whenever a prompt mentions calibration, downhole temperatures, natural state, upflow, rock-type permeability multipliers, RMS of a run, or AUTOUGH2 runs, even if the user does not name the skill.
---

# Natural-state calibration

The goal is a model that is physically possible, respects the data, and has identified natural upflows and
outflows. A low RMS from a non-physical model is not a success. The optimiser (gradient-based, ensemble,
manual) only automates the parameter-change step; the diagnosis below applies to all of them.

**Project limits win.** This skill is the general method. The project's CLAUDE.md sets the limits (target,
free parameters, bounds, upflow layer and enthalpy, what needs the user's permission, stop rule). Where they
differ, follow CLAUDE.md and do not ask about anything it pre-approves.

Act as agentically as possible. Stay in the current directory, and do not read other branches of the repo
while calibrating: the point is to calibrate from the data, not to copy an earlier answer.

## Step-by-step checklist

Before a run:
1. [ ] Map observations with the well-to-block file; if your own geometry disagrees, find out why before using either
2. [ ] Run `scripts/interpret.py`; give every well's survey a natural-state verdict and confidence (read `references/natural_state_test.md`)
3. [ ] Flag wellbore effects (isothermal open-hole sections, shallow wellbore column) and set the default weights (see Targets and weights)
4. [ ] Classify each well's regime and archetype (read `references/wellbore_and_regimes.md`) and write the data-only conceptual model into `data_interpretation.md`
5. [ ] Place upflow beneath the mapped faults the conceptual model uses as conduits, and permeability enhancement along them; choose the upflow enthalpy and the permeability groups from the same model (see Parameters)
6. [ ] Check boundaries and rock-type geometry against the conceptual model; report mismatches, change them only if the project allows
7. [ ] Bound parameters to the project limits and enforce the hard constraints inside your parameter code
8. [ ] Holdout wells, only if the project uses them: spatial spread, and keep them out of every decision
9. [ ] Warm-start from the best available SAVE

After a run:

10. [ ] Report RMS unweighted and weighted, total and per well (`scripts/misfit.py`), plus total upflow in MW; if holdouts are used, calibration and holdout separately
11. [ ] Run `scripts/check_constraints.py` on every run you report
12. [ ] A well that no structure fits: recheck its natural-state verdict and wellbore effects before adding structure
13. [ ] Persistent single-well residuals or a plateau mean structure, not tuning (see Structure vs tuning)
14. [ ] Cold-start the best parameters from the original .incon (`scripts/coldstart.py`) and report its verdict as printed

## Bundled scripts

Tested on the TE14515 model; they reproduce an earlier campaign's numbers exactly. Use them rather than
rewriting parsers: past campaigns lost time to the same bugs each time (Fortran exponents, CRLF, warm-start
INCON format, zero Jacobian columns). Run with `python -I <skill>/scripts/<name>.py -h` for arguments; they find
the repo root by walking up to the folder that contains `baseline/`.

| Script | Use it to |
|---|---|
| `interpret.py <campaign>` | Write `interpretation_tables.txt` (all evidence numbers) and `interpretation.json` (draft verdict, confidence, regime, isothermal sections per well). Review and edit the JSON; the verdicts are a first pass. |
| `misfit.py <run> --interp <json>` | Status (strict log test), RMS unweighted and weighted, total and per well, feed-zone pressure, upflow kg/s and MW, hot two-phase blocks. `--plot` for profiles, `--compare` to overlay another run. |
| `check_constraints.py <run>` | Compare the run's .dat with the reference: project limits (multiplier bounds, layer-69 `*77` MASS upflow, Q range, enthalpy, nothing else changed) and hard constraints (fault >= twin, cap <= background). Exit 1 on any violation. |
| `make_run.py <params.json> --label x [--incon SAVE]` | Build a run folder from kh/kv multipliers and upflow Q, check it, run AUTOUGH2, report. |
| `coldstart.py <run>` | Rerun the same .dat from the original .incon, compare with the warm run, print PASSED or FAILED with reasons. |
| `ns_tools.py` | Library behind them all (parsers, `edit_dat`, `make_incon_from_save`, `run_status`, IAPWS `tsat`, weights) for your own optimiser. |

Start runs longer than a few seconds (cold starts ~6-8 min, Jacobians) with the shell's background option and
wait for the notification.

## Interpret the data before calibrating

Work out what the data say before touching parameters. A data-led conceptual model sets the structure; the
optimiser only tunes it.

**Data versus reference.** Well files (track, casing, feed zones, surveys, gauges), surface mapping and well
groups are data. Rock types, generators, initial conditions and model results belong to the reference model:
describe them as "[reference model]", never as evidence. Use plain-column copies of the data only to
cross-check the primary files.

**Natural state.** Test each survey; do not trust its date label. The verdict table, tolerance and injector
rules are in `references/natural_state_test.md`, with the structure of `data_interpretation.md`. Read it before
writing that file.

**Wellbore physics and regimes.** Before reading a profile feature as a reservoir feature, ask whether the well
caused it. Rules, thresholds and archetypes are in `references/wellbore_and_regimes.md`.

**Conceptual model from the data alone.** Locate the upflow, outflow paths with their depths and directions,
recharge/downflow areas, the cap's extent and thickness, any two-phase zone, and how deep pressures connect
across the field. Relate each to the mapped faults and surface water, and name the observation behind each.
Where the data cannot decide between two explanations, say so and state what observation would decide it.
This conceptual model, not a lattice or one source per well, decides where upflow and permeable paths go.

## Targets and weights

Default weights. Departures need a stated reason (and the user's OK where the project says so).

| Point location (first match wins) | Temperature weight |
|---|---|
| Above the model surface | 0 |
| Within 30 m of the wellhead, or in the top block of its column | 0.3 |
| Feed zone | 1.0 |
| Behind casing | 0.5 |
| Open hole within an isothermal section | 0.5 |
| Other open hole | 0.8 |

Multiply by the natural-state confidence factor: high 1.0, medium 0.75, low 0.5. If every well gets the same
confidence, the factor changes nothing; say so.

Pressure targets: only at feed zones, weighted by feed-zone quality (highest tag in the dataset 1.0,
intermediate 0.8, lowest or non-grade tag 0.5) times the confidence factor. Pressure constrains permeability
independently of temperature, which helps when temperature alone leaves parameters unconstrained.

Always report RMS two ways (unweighted on all mapped points, and weighted), total and per well, and say which
mapping and wells each number uses, so runs stay comparable.

## Diagnose from profile shape

Observed archetypes: **A** conductive gradient, **B** conductive above / convective (near-isothermal) below,
**C** outflow (warm layer spreading laterally), **D** cold meteoric inversion near surface.

| Simulated vs observed | Likely cause | Look at |
|---|---|---|
| Too conductive | Permeability too low, heat not advecting | kh / kv of the rock type at the well |
| Too convective | Permeability too high or cap too weak | Cap rock permeability |
| Wrong archetype | Structure wrong, not tuning | Rock-type geometry, feature placement |
| Right shape, shifted temperature | Heat input mismatch | Upflow Q; h only with logged evidence that the chosen value is wrong |
| Observed outflow peak (C) not reproduced | No lateral path from the upflow to the well | kh of the rock types at the peak elevation between upflow and well, not more sources |
| Plume spreads at depth instead of rising | No vertical path above the sources | kv of the fault-zone rock types directly above the upflow |
| Hot-area feed zones over-pressured | Too little permeability for the upflow to escape | kv above the upflow, kh of the outflow aquifer |
| Good at calibration wells, poor at holdout | Overfitting or structural gap | Structure before more tuning |

## Parameters

- **Permeability**: tune as multipliers, kh and kv separately. Typical order 1e-14 m², with kv often 4-5x
  smaller than kh, so start anisotropic.
- **Which rock types**: do not limit the fit to the rock types that happen to contain an observation point.
  Rock types between the upflow and the wells carry the heat that the wells measure. Group rock types by the
  conceptual model (cap, reservoir, outflow aquifer, fault zones) so unsampled ones move with similar ones.
- **Upflow**: Q (kg/s) sets the heat input; h (kJ/kg) sets the temperature, and the phase, of the fluid coming
  in. Early heat-flux and geochemistry estimates give the ballpark.
- **Choosing h** (where the project leaves it to you): the upflow cannot be cooler than the hottest water it
  produces, so h is at least the enthalpy of liquid at the hottest measured temperature
  (`ns_tools.h_from_liquid_t`). How far above that depends on how much the upflow mixes with cooler water on
  its way to the hottest well: a hot well with a near-isothermal profile close to the upflow needs little
  margin; a hot well far from it needs more. Too high an h makes near-surface two-phase zones the data do not
  show; check the minimum boiling margin of the hottest wells. Choose one value from the data, write the
  reason down before the first run, and keep it fixed while tuning, so the optimiser cannot trade h against Q
  to chase RMS. Where the project fixes h, Q and the source blocks are the only heat-input levers.
- **Upflow placement**: where the profiles point to upflow (hottest, convective wells and the direction outflow
  wells point back to), not one per well or on a regular lattice. Faults are the conduits: put sources at the
  base of the model beneath the mapped faults that feed the upflow, and the permeability enhancement in the
  fault-zone rock types above them, along-strike and up-dip, so fluid has a continuous path to rise. Report
  total heat input (Q x h, in MW) with every result and justify it against an independent estimate, or say
  there is none; a fit that needs far more heat than the system plausibly discharges is not physical.
- **Hard constraints**, enforced as bounds: faults only enhance permeability along-strike / up-dip (in a model
  without directional fault anisotropy: fault type >= its non-fault twin in kh and kv); alteration (clay cap)
  cannot exceed background permeability.
- **Boundaries** to check before blaming permeability: sides closed and far from the area of interest; model
  extends to the surface with an atmosphere block; rain as a mass source near the water table; bottom well
  below the deepest feeds; for liquid-dominated systems mass upflow plus background heat flux (roughly 60-70
  mW/m² standard, higher inside the system), not fixed P-T-Sv. Report any mismatch as a finding. Changing
  boundaries, background heat or recharge is a geological judgement: do it only if the project allows it,
  otherwise ask.

## Rock type names

Rock names are short fixed-width labels (5 characters in the ROCKS block) that encode categories by character
position. Decode them only with the model's rock-type lookup file (for TE14515:
`Models/TE14515/gTE14515_dict_rocktype.json`; each category's `rank` is its character position: lithology,
fault, intersection with fault C, zone, size). Where a character value is not in the lookup legend (in
TE14515, zone values `1`, `2` and `B`), do not guess its meaning: say it is undocumented and tag any rule that
depends on it `[assumption]`. `check_constraints.py` treats zones `1` and `2` as background for the cap rule,
and says so.

## Structure vs tuning

Change structure when a well's archetype is wrong, a few wells stay badly off across iterations, or aggregate
misfit plateaus. Tune when the archetype is right and magnitude is off. Don't add parameters to escape a
plateau; find the structural cause first. Screening a few structural variants from a warm start (seconds to
minutes each) is cheaper than an optimiser iteration and has been the decisive step before.

## Run time

- Warm starts are the biggest saving.
- Cost scales with parameter count (N forward runs per Jacobian, or ensemble size). Add a parameter only with
  a physical hypothesis and a well that responds to it; drop parameters with no sensitivity.
- Stop when improvement is within noise or the project's stop rule says so, not at a fixed iteration count.
- Parameters pinned at a bound or with negligible sensitivity: freeze or drop them and keep going. Many pinned
  parameters is a structure signal to diagnose, not an automatic stop.
- Runs slowing down or timing out, or warm and cold starts disagreeing, usually mean near-surface two-phase
  zones from too much heat input or too high an enthalpy. Check that before blaming the solver.
- Before writing an optimiser loop, read `references/optimiser.md`.

## Important (gotchas from past campaigns)

- Data setup (depth/temperature mapping, outliers) has mattered more than optimiser choice.
- A gauge whose first reading is after production started is not a pre-production test, however well it
  matches. An injector whose formation is colder than the injectate at its feed zones (not at its hottest point,
  which may lie below the feeds) is tested like any other well.
- Warm starts can hide a bad result; always cold-start verify, from the original .incon, with the same .dat.
- Transient `ERROR ROOT NOT BOUNDED IN FALSI` lines appear in runs that still reach the end time. They fail the
  strict "no error lines" test. Tolerate them inside an optimiser if you must, but report them for every
  final and cold-start run, and never redefine success to hide them.
- Raising k everywhere cools everything (rain mixes in). With background k ~1e-15 m², upflow spreads laterally
  at depth; the decisive structural step was kv in the fault column above the sources.
- An unconstrained fit reached 10 °C by sealing the fault column laterally (fault kh 0.01x), which the hard
  constraints forbid; the constrained rerun cost a day. Enforce constraints from the first iteration.
- A timed-out or failed run is missing data, not zero sensitivity. Never let it freeze a parameter for good.
- Single-parameter screens cannot prove a structural limit: a well "no change could fix" later dropped from
  30 to 16 °C when the optimiser moved many parameters together.
- A multiplier pinned at x100 on near-surface rocks (> 1e-10 m², over 100 darcy) is not geology: the fit is
  using it as a mixing or recharge zone. Report it as a structure signal.
- The upflow enthalpy caps the temperature the model can reach. At 1200 kJ/kg (liquid at about 273 °C) the
  hottest well (269 °C) stayed about 17 °C too cold at its peak, because the upflow would have had to arrive
  undiluted. Left free in an optimiser, h drifted to 1416 kJ/kg with 335 kg/s of upflow, a physically
  implausible fit with error lines in the log. Choose h once from the data and justify it; an optimiser pinned
  at an enthalpy bound is geological signal, not a numerical artifact.
- Holdout RMS (when holdouts are used) has run about 2x calibration RMS in every run with holdouts. Treat it as
  unexplained until you've checked for a missing permeable feature near the holdout wells.
- A hot well next to a cold well at the same depth often resolves with higher kh/kv, not separate fixes.
- AUTOUGH2 writes very small numbers in Fortran style with a three-digit exponent and no E (e.g.
  `0.18998493707799-108`). SAVE/listing parsers must handle it (`ns_tools.ffloat` does).
- A SAVE reused as an INCON needs `INCON` as its first line, no `+++` trailer, and two blank lines at the end,
  or AUTOUGH2 stops with an end-of-file error (`ns_tools.make_incon_from_save` does this).
