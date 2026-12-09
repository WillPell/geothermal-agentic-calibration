# Running a gradient optimiser (Levenberg-Marquardt or similar)

Read this before you write or change an optimiser loop, a Jacobian, or a parallel-run driver. Everything here
was learned the hard way in an earlier campaign on this model (82 parameters, three LM campaigns, ~2 days).

## Set-up

- **Parameters in log10 of the multiplier**, bounded to the project's range. Group rock types by the conceptual
  model (and by name pattern via the lookup file) so unsampled types move with similar ones.
- **Enforce the hard constraints inside the parameter-to-.dat mapping**, on every rock type, from the first
  iteration: fault types >= their non-fault twin, cap types <= their background siblings. An earlier campaign
  ran unconstrained first, reached 10 °C, then found 44 fault and 8 cap violations (it had sealed the fault
  column laterally); the constrained rerun started at 19 °C and cost another day. Check every reported run
  with `scripts/check_constraints.py`, which reads the .dat itself and so also catches bugs in your mapping.
- **Warm-start each iteration from the best SAVE so far** (`ns_tools.make_incon_from_save`). Jacobian runs
  then take minutes, not the 6-8 min of a cold start.
- **Write the driver so it can resume** from a state file. Long campaigns get interrupted, and you will want to
  insert a manual structural step between iterations.
- If you add feed-zone pressure to the objective, the skill gives no pressure/temperature scaling. Choose one,
  tag it `[assumption]`, and report both misfits separately.

## Jacobian runs

- **A failed or timed-out run is missing data, not zero sensitivity.** Hold that parameter fixed for this
  iteration only. An earlier driver wrote a zero column for timed-out runs; the freeze rule then read it as
  "no sensitivity" and froze four parameters permanently.
- **Per-run timeout** (about 2-3x the median run time). Stalls are almost always the time step collapsing in a
  few shallow blocks: cold partly air-filled vadose blocks, or a hot two-phase cap above the upflow. The log's
  last lines name the block; record it.
- **Parallel runs <= physical cores.** 26 parallel on 20 cores made every run slower than 20 did.
- Expect a handful of failures per iteration once the plume reaches the near surface; a jump to a third of the
  runs failing means something structural changed (look at the two-phase block count).

## Reading the iterations

- **Best damping much greater than 1** (lambda 3-10 accepted every time) means the linearisation is poor:
  structure is wrong or the step is too big. Stop and screen structural variants instead of iterating.
- **Single-change screens cannot prove a structural limit.** An earlier campaign declared one well "a hard
  structural limit" after every single-parameter variant left it at 29-35 °C; the optimiser, moving many
  parameters together, later brought it to 16 °C. Say "not fixed by any single change tried", not "cannot be
  fixed".
- **Track per iteration**: RMS and weighted RMS, per-well RMS, total MW, number of hot two-phase blocks,
  number of multipliers at a bound, failed runs. A growing hot two-phase zone or a jump in failed runs is a
  warning even while RMS falls.
- **Pinned multipliers.** Many at a bound is a structure signal. A near-surface group pinned at x100
  (>= 1e-10 m2, i.e. > 100 darcy) is not a rock permeability: the fit is using it as a mixing or recharge zone.
  Report it as a structural finding about recharge or boundaries; do not present it as geology.
- **Stop rule**: apply the project's rule literally. If you stop by hand (no improving step found, a plateau
  one hair outside the rule), say exactly how the stop differs from the rule.
