---
name: autough2-ns-calibration
description: Method for calibrating an AUTOUGH2/TOUGH2 geothermal natural-state model to downhole temperatures. Use before and during any natural-state calibration - interpreting the well data first (natural-state test, wellbore effects, conceptual model, target weights), diagnosing misfit from well profile shapes, choosing permeability and upflow parameters and bounds, deciding when to change model structure instead of tuning, holdout choice, warm starts and cold-start verification.
---

# Natural State Calibration

The goal is a model that is physically possible, respects the data, and has identified natural upflows and outflows. A low RMS from a non-physical model is not a success. The optimiser (gradient-based, ensemble, manual) only automates the parameter-change step; the diagnosis below applies to all of them.

Act as agentically as possible. Do not leave the current directory, and do not read alternative branches if connected to a GitHub repo while calibrating the model.

## Step-by-step checklist

Before a run:
1. [ ] Use the well-to-block file for observation blocks; if your own geometry disagrees, find out why before using either
2. [ ] Natural-state verdict and confidence for every well's survey (see Interpret the data)
3. [ ] Flag wellbore effects (isothermal open-hole sections, shallow wellbore column) and set the default weights (see Targets and weights)
4. [ ] Classify observed archetype and regime at each well, and write the data-only conceptual model
5. [ ] Place upflow and permeability enhancement beneath and along the mapped faults the conceptual model uses as conduits; choose permeability groups from the same model (see Parameters and boundaries)
6. [ ] Check boundaries above and rock-type geometry against the conceptual model
7. [ ] Bound parameters to the hard constraints
8. [ ] Choose holdout wells with spatial spread, then keep them out of every decision: no sources or parameters placed at their locations, no structural choices made from their residuals
9. [ ] Warm-start from the best available .incon

After a run:

10. [ ] Compare calibration vs holdout RMS separately, and per-well residuals, weighted and unweighted
11. [ ] A well that no structure fits: recheck its natural-state verdict and wellbore effects before adding structure
12. [ ] Persistent single-well residuals or a plateau mean structure, not tuning (see Structure vs tuning)
13. [ ] Cold-start the best parameters from the original .incon to confirm the result

## Interpret the data before calibrating

Work out what the data say before touching parameters. A data-led conceptual model sets the structure; the optimiser only tunes it.

**Data versus reference.** Well files (track, casing, feed zones, surveys, gauges), surface mapping and well groups are data. Rock types, generators, initial conditions and model results belong to the reference model: describe them as "[reference model]", never as evidence. The well-to-block file is the authority for which block each observation sits in; if your own geometry disagrees, assume your code is wrong until shown otherwise. Use plain-column copies of the data only to cross-check the primary files.

**Does each survey represent the natural state?** Test it; do not trust the date label.
- Where a well has a pressure gauge, compare the survey pressure (interpolated to the gauge elevation) with the *first* gauge reading, and note when the gauge starts relative to the well's own and the field's first production or injection.
- Wells without a gauge: compare feed-zone pressures with the pressure trend of the gauge-verified wells at the same elevations.
- Injectors: a survey during or soon after injection usually shows an isothermal section near the injectate temperature. Where the formation is hotter than the injectate, cooling can be hidden.

| Evidence (first match wins) | Verdict | Confidence |
|---|---|---|
| Survey matches a pre-production gauge reading within reading precision | natural state | high |
| Injector with formation hotter than the injectate | probably natural state at best | low |
| Gauge test misses, but feed-zone pressures on the verified trend within tolerance | probably natural state | medium |
| No pre-production gauge reading; feed-zone pressures on the verified trend within tolerance | probably natural state | medium |
| Feed-zone pressures off the trend, or a profile signature of injection or production | possibly disturbed | low |

Tolerance: 3 bar, or twice the RMS residual of the gauge-verified feed zones about their trend, whichever is larger.

**Wellbore physics.** Before reading a profile feature as a reservoir feature, ask whether the well caused it.
- Pressure represents the formation only at feed zones; elsewhere it follows the fluid column in the well, pivoting at the dominant feed zone. Use feed-zone pressures as pressure targets; never the shallow wellbore column.
- Temperature in open hole between feed zones can be distorted by internal flow (isothermal sections). Behind casing it is usually closer to the formation's conductive temperature.
- Isothermal section: consecutive open-hole points spanning ≥ 300 m, all within 5 °C of each other.
- Locate inversions and isothermal sections against the casing shoe and feed zones, then interpret them physically: lateral outflow, cold downflow, or two-phase.
- Use IAPWS-IF97 (Region 4 for saturation, Region 1 for liquid density) for boiling margin Tsat(P) − T; no low-temperature fits like Kell at reservoir temperatures. No Tsat above 220.64 bar.
- Before calling anything physically impossible (a gradient steeper than a water column, say), rule out a datum offset, a unit or gravity convention, two-phase fluid and rounding.

**Regime per well** (first rule that matches; liquid-filled means P ≥ 1.5 bar and boiling margin ≥ 0):
1. two-phase: any liquid-filled point within 1 °C of boiling;
2. recharge/downflow: Tmax < 100 °C;
3. outflow: a temperature inversion (drop below the running maximum going down) ≥ 10 °C;
4. upflow: Tmax ≥ 200 °C and no inversion ≥ 3 °C;
5. otherwise conductive.

**Conceptual model from the data alone.** Locate the upflow, outflow paths with their depths and directions, recharge/downflow areas, the cap's extent and thickness, any two-phase zone, and how deep pressures connect across the field. Relate each to the mapped faults and surface water, and name the observation behind each. Where the data cannot decide between two explanations, say so and state what observation would decide it. This conceptual model, not a lattice or one source per well, decides where upflow and permeable paths go.

## Targets and weights

Default weights. Departures need a stated reason.

| Point location (first match wins) | Temperature weight |
|---|---|
| Above the model surface | 0 |
| Within 30 m of the wellhead, or in the top block of its column | 0.3 |
| Feed zone | 1.0 |
| Behind casing | 0.5 |
| Open hole within an isothermal section | 0.5 |
| Other open hole | 0.8 |

Multiply by the natural-state confidence factor: high 1.0, medium 0.75, low 0.5. If every well gets the same confidence, the factor changes nothing; say so.

Pressure targets: only at feed zones, weighted by feed-zone quality (highest tag in the dataset 1.0, intermediate 0.8, lowest or non-grade tag 0.5) times the confidence factor. Pressure constrains permeability independently of temperature, which helps when temperature alone leaves parameters unconstrained.

## Diagnose from profile shape

Observed well temperature profiles fall into archetypes: **A** conductive gradient, **B** conductive above / convective (near-isothermal) below, **C** outflow (warm layer spreading laterally), **D** cold meteoric inversion near surface.

| Simulated vs observed | Likely cause | Look at |
|---|---|---|
| Too conductive | Permeability too low, heat not advecting | kh / kv of the rock type at the well |
| Too convective | Permeability too high or cap too weak | Cap rock permeability |
| Wrong archetype | Structure wrong, not tuning | Rock-type geometry, feature placement |
| Right shape, shifted temperature | Heat input mismatch | Upflow Q and h (separate parameters) |
| Observed outflow peak (C) not reproduced | No lateral path from the upflow to the well | kh of the rock types at the peak elevation between upflow and well, not more sources |
| Good at calibration wells, poor at holdout | Overfitting or structural gap | Structure before more tuning |

## Parameters and boundaries

- Permeability: tune as multipliers, kh and kv separately. Typical order 1e-14 m², with kv often 4–5× smaller than kh, so start anisotropic.
- Which rock types to vary: do not limit the fit to the rock types that happen to contain an observation point. Rock types between the upflow and the wells carry the heat that the wells measure. Group rock types by the conceptual model (cap, reservoir, outflow aquifer, fault zones) or by name pattern, so that unsampled ones move with similar ones.
- Upflow: Q (kg/s) and h (kJ/kg) are independent. Q sets total heat input; h sets phase. Early heat-flux and geochemistry estimates give the ballpark.
- Upflow placement: put sources where the profiles point to upflow (hottest, convective wells and the direction outflow wells point back to), not one per well or on a regular lattice. Faults are the conduits: place sources at the base of the model beneath the mapped faults that feed that upflow, and put the permeability enhancement in the fault-zone rock types above them, along-strike and up-dip, so fluid has a continuous path to rise. Report total heat input (Q × h, in MW) with every result and justify it against an independent estimate; a fit that needs far more heat than the system plausibly discharges is not physical.
- Hard constraints, enforce as bounds: faults only enhance permeability along-strike / up-dip; alteration cannot exceed background permeability.
- Boundaries to check before blaming permeability: sides closed and far from the area of interest; model extends to the surface with an atmosphere block; rain as a mass source in the top layer; bottom boundary well below the deepest feeds. For liquid-dominated systems use mass upflow plus background heat flux (roughly 60–70 mW/m² standard, higher inside the system), not fixed P-T-Sv.

## Rock type names

TODO (confirm with the model owner before relying on this): the naming convention is not documented here. What is known is that each name is a short fixed-width label (5 characters in the TOUGH2/AUTOUGH2 ROCKS block) and that a model can have over a hundred of them, only a fraction of which any well samples. Do not guess what the characters encode. Read the convention from the model's documentation or its rock-type lookup file, and only then use name patterns to group types (cap, reservoir, outflow aquifer, fault zones).

## Structure vs tuning

Change structure when a well's archetype is wrong, a few wells stay badly off across iterations, or aggregate misfit plateaus. Tune when the archetype is right and magnitude is off. Don't add parameters to escape a plateau; find the structural cause first.

## Run time

- Warm starts are the biggest saving.
- Cost scales with parameter count (N forward runs per Jacobian, or ensemble size). Add a parameter only with a physical hypothesis and a well that responds to it; drop parameters with no sensitivity.
- Stop when improvement is within noise, not at a fixed iteration count.
- Parameters pinned at a bound or with negligible sensitivity: freeze or drop them and keep going. Many pinned parameters is a structure signal to diagnose, not an automatic stop.
- Runs slowing down or timing out, or warm and cold starts disagreeing, usually mean near-surface two-phase zones from too much heat input or too high an enthalpy. Check that before blaming the solver.

## Important

- Data setup (depth/temperature mapping, outliers) has mattered more than optimiser choice.
- Warm starts can hide a bad result; always cold-start verify.
- Holdout RMS persistently about 2× calibration RMS has appeared in every run with holdouts. Treat it as unexplained until you've checked for a missing permeable feature near the holdout wells.
- An optimiser pinned at the upper enthalpy bound is geological signal, not a numerical artifact. Don't just widen the bound.
- A hot well next to a cold well at the same depth often resolves with higher kh/kv, not separate fixes.
- AUTOUGH2 writes very small numbers in Fortran style with a three-digit exponent and no E (e.g. `0.18998493707799-108`). SAVE/listing parsers must handle it.
