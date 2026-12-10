# Natural-state test and data_interpretation.md

Read this when you write `data_interpretation.md` (checklist items 2-4), or when you revisit a well's verdict
because no structure fits it. `scripts/interpret.py` computes every number below and a draft verdict per well;
this file says how to judge them.

## Does each survey represent the natural state?

Test it; do not trust the date label. A survey dated after production or injection started may still be
natural state, and one dated before may not be.

- **Gauge test.** Where a well has a pressure gauge, compare the survey pressure interpolated to the gauge
  elevation with the *first* gauge reading. It only counts if that first reading is at or before the field's
  first production or injection: a gauge installed after production started tests nothing about the natural
  state, however well it matches.
- **Feed-zone trend.** Fit a line P(z) to the feed-zone pressures of the gauge-verified wells. Wells without a
  usable gauge pass if every feed-zone pressure is on that trend within the tolerance.
- **Injectors.** A survey during or soon after injection usually shows an isothermal section near the
  injectate temperature. Compare the injectate with the formation temperature **at the feed zones**, where
  injected water enters the rock, not with the well's maximum (which may sit below the feeds). Where the
  formation at the feeds is hotter than the injectate, cooling can be hidden, so the survey cannot be shown to
  be natural state. Where it is colder and there is no isothermal section near the injectate temperature, the
  injector argument does not apply: test it like any other well.

| Evidence (first match wins) | Verdict | Confidence |
|---|---|---|
| Survey matches a pre-production gauge reading within reading precision | natural state | high |
| Injector with formation at the feed zones hotter than the injectate | probably natural state at best | low |
| Gauge test misses, but feed-zone pressures on the verified trend within tolerance | probably natural state | medium |
| No pre-production gauge reading; feed-zone pressures on the verified trend within tolerance | probably natural state | medium |
| Feed-zone pressures off the trend, or a profile signature of injection or production | possibly disturbed | low |

Tolerance: 3 bar, or twice the RMS residual of the gauge-verified feed zones about their trend, whichever is
larger. Reading precision: the gauge's resolution (0.1 bar readings -> 0.15 bar).

A marginal miss (just outside the tolerance) far from the verified wells may be a real lateral pressure
difference rather than disturbance. Keep the table's verdict, and say in one line why it might be wrong.

`interpret.py` does not detect profile signatures of injection or production; look at the profiles yourself.

## Writing data_interpretation.md

Write it in the campaign folder before any calibration run. Tag every claim:
`[obs]` read straight from the data, `[interp]` your reading of the data, `[assumption]` something you chose
without evidence, `[reference model]` a property of the supplied model (rock types, generators, .incon, results).
A reference-model property is never evidence; it is the starting point.

Sections, in this order (keep each short; tables beat prose):

1. **Data checks** — primary vs cross-check files agree; how many points map to a model block and how many do
   not; survey dates vs production/injection start dates.
2. **Natural-state verdict per well** — one row per well: test used, evidence with numbers, verdict,
   confidence. State the trend equation and tolerance. Every well gets a row, including ones you will weight low.
3. **Wellbore effects and weights** — casing shoes, isothermal open-hole sections, how many points fall in each
   weight class, and any departure from the default weights with its reason (departures need the user's OK
   where the project says so). If every well has the same confidence, say the factor changes nothing.
4. **Regime and archetype per well** — Tmax, largest inversion, minimum boiling margin, regime, archetype
   (see `references/wellbore_and_regimes.md`).
5. **Conceptual model from the data alone** — upflow, outflow paths with depths and directions, recharge or
   downflow areas, cap extent and thickness, two-phase zones, pressure connectivity; relate each to mapped
   faults and surface water and name the observation behind it. Where two explanations fit, say what
   observation would decide between them.
6. **Reference-model facts** — what the supplied model has (generators, permeability ranges, rock-name
   convention from the lookup file), tagged `[reference model]`.
7. **Calibration plan** — upflow blocks and why, upflow enthalpy and why (if the project leaves it to you),
   parameter groups and why, bounds, holdouts (if the project uses them), weights. Every choice should point back to an observation in sections 2-5.

After writing it, set `confidence` in `interpretation.json` to your final verdicts so `misfit.py` weights match
the document.
