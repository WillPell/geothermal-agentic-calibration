# Wellbore physics and regime rules

Read this when you classify each well's regime and archetype (checklist items 3-4), and again before you call a
profile feature a reservoir feature or call anything physically impossible. `scripts/interpret.py` applies the
numeric rules; the judgement is yours.

## Did the well cause it?

- Pressure represents the formation only at feed zones. Elsewhere it follows the fluid column in the well,
  pivoting at the dominant feed zone. Use feed-zone pressures as pressure targets; never the shallow wellbore
  column.
- Temperature in open hole between feed zones can be distorted by internal flow between feeds, which makes
  isothermal sections. Behind casing it is usually closer to the formation's conductive temperature.
- Isothermal section: consecutive open-hole points spanning >= 300 m, all within 5 °C of each other. Give them
  the 0.5 weight rather than deleting them: they still bound the formation temperature.
- Locate inversions and isothermal sections against the casing shoe and the feed zones, then interpret them
  physically: lateral outflow, cold downflow, internal flow from a deeper feed, or two-phase.
- Boiling margin Tsat(P) - T with IAPWS-IF97 (Region 4 for saturation, Region 1 for liquid density). No
  low-temperature fits such as Kell at reservoir temperatures. No Tsat above 220.64 bar (critical point).
- Before calling anything physically impossible (a gradient steeper than a water column, say), rule out a
  datum offset, a unit or gravity convention, two-phase fluid, rounding, and your own code.

## Regime per well

First rule that matches; "liquid-filled" means P >= 1.5 bar and boiling margin >= 0.

1. **two-phase**: any liquid-filled point within 1 °C of boiling;
2. **recharge/downflow**: Tmax < 100 °C;
3. **outflow**: a temperature inversion (drop below the running maximum going down) >= 10 °C;
4. **upflow**: Tmax >= 200 °C and no inversion >= 3 °C;
5. otherwise **conductive**.

A well near boiling at the top of an upflow (margin of a few °C) is a warning for the calibration: too much
heat or too much cap permeability above it makes a two-phase zone that the data do not show.

## Archetypes (profile shape)

**A** conductive gradient; **B** conductive above, convective (near-isothermal) below; **C** outflow (warm
layer spreading laterally, inversion below it); **D** cold meteoric inversion near the surface, or cold and
near-isothermal (recharge). Compare the simulated archetype with the observed one at every well before tuning:
a wrong archetype is a structure problem (see the diagnosis table in SKILL.md).
