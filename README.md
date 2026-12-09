# AI-agent calibration of a geothermal natural-state model


## The problem

A natural-state model reproduces the reservoir as it was before production: where hot fluid rises (upflow),
where it spreads laterally (outflow), where cold water enters (recharge), and the permeability that controls all
three. Calibrating one means adjusting permeability and heat input until the simulated temperatures match the
measured well profiles, while keeping the model physically plausible. It is normally weeks of expert work:
interpreting the well data, deciding the model structure, then tuning.

The test model is **TE14515**, a synthetic teaching model run with the AUTOUGH2 simulator:

| | |
|---|---|
| Grid | 14,913 blocks, 398 columns, 70 layers to -3,250 m |
| Rock types | 128, each with its own permeability |
| Wells | 10, with downhole temperature and pressure surveys, feed zones, casing design, gauge records |
| One simulation | about 5-8 minutes from scratch, seconds when restarted from a previous solution |

## What the agent is asked to do

1. **Interpret the data first**: decide for each well whether its survey represents the undisturbed natural
   state, flag wellbore effects that distort the profiles, classify each well (upflow, outflow, recharge,
   conductive), and write a conceptual model of the system from the data alone.
2. **Set the model structure**: place deep upflow beneath the hot wells and the mapped faults, and choose which
   rock types' permeabilities are free.
3. **Calibrate**: adjust horizontal and vertical permeability per rock type and the upflow rates until the
   model matches the temperatures.
4. **Verify**: rerun the final model from its original starting state (a "cold start") to prove the
   result is a true steady state, and report the misfit for every well.

**Success** means an RMS temperature misfit of 15 °C or less, reported per well, a clean cold start, and a
model that stays physically plausible (parameters within bounds, permeability rules respected, a credible heat
input). A low misfit from an implausible model does not count.

## How the agent is guided

The agent works from two layers of instructions. Separating them keeps the method reusable while you control the
limits.

| Layer | File | Holds | Changes when |
|---|---|---|---|
| Project rules | [`CLAUDE.md`](CLAUDE.md) | Target, free parameters and bounds, what needs human approval, stop rule, environment, file formats | The project's scope changes |
| Method | [`.claude/skills/autough2-ns-calibration/`](.claude/skills/autough2-ns-calibration/) | How to interpret the data, diagnose misfit, choose parameters, and when to change structure rather than tune | An experiment shows a better version |

Where the two differ, the project rules win.

The **calibration skill** contains:
- `SKILL.md`: the checklist, the diagnosis table (simulated vs observed profile → likely cause), parameter
  guidance, and lessons from earlier campaigns.
- `references/`: detailed rules loaded only when needed (natural-state test, wellbore physics, optimiser
  practice).
- `scripts/`: tested helpers, so each run spends its effort on judgement, not plumbing:

| Script | Does |
|---|---|
| `interpret.py` | Evidence tables and draft verdicts for the data interpretation |
| `misfit.py` | Misfit report for a run: RMS unweighted and weighted, per well; feed-zone pressures; heat input in MW |
| `check_constraints.py` | Checks a run's model input against the project limits and the physical permeability rules |
| `make_run.py` | Builds, checks and runs one simulation from a parameter file |
| `coldstart.py` | Verifies a result with a cold start |

- `evals/`: test prompts and a grading script used to compare skill versions (see below).

A **hook** (`.claude/hooks/skill_reminder.py`) reminds the agent to load the skill whenever a request mentions
calibration.

## Human control

The agent is pre-approved to choose upflow locations and permeability values within fixed bounds, and to
choose the upflow enthalpy from the data: once, with a written reason, never below the enthalpy of water at
the hottest measured temperature, and kept fixed while tuning. It must ask before changing anything else that
is a geological judgement: background heat flow, boundary conditions, rain recharge, or the default data
weights. It may never modify the model inputs in `baseline/`,
and it must report failures and error messages as they are, not explain them away.

## Repository layout

```
CLAUDE.md                 project rules for the agent
README.md                 this file
baseline/                 model inputs and well data (read-only)
scripts/                  original project scripts
.claude/                  agent configuration: hook, settings, calibration skill
runs/                     simulation run folders (not version-controlled)
```

The AUTOUGH2 executable is not version-controlled; it sits in the repository root as described in `CLAUDE.md`.

## Running it

Requirements: Windows, Python 3 with numpy and matplotlib, AUTOUGH2 2.7.0, and Claude Code.

1. Clone the repository and place the AUTOUGH2 folder in its root.
2. Open the folder in Claude Code and give the agent a task, for example "calibrate the natural state of
   TE14515". It loads the project rules automatically and the skill on the first calibration request.
3. Results go into a campaign folder and timestamped run folders under `runs/`.

## Experiments

Every experiment runs on its own `exp/<name>` branch, cut from `main`. Each branch has an `EXPERIMENT.md`
recording the question, the exact setup (skill version, model, configurations compared), the results and the
conclusion.

Skill versions are compared with the evals in `.claude/skills/autough2-ns-calibration/evals/`: short, cheap
stages of a calibration (data interpretation, choosing the model structure, a first run with cold start), each
run by a fresh agent with the new skill, the previous skill and no skill, and scored by a script on checks
such as "every well has a natural-state verdict", "all parameters within the approved bounds", and "the
reported misfit matches an independent recalculation". Pass rate, token use and time are recorded per run.

**Promotion rule:** a change reaches `main` only when an experiment shows it does better. Only the tools are
merged; results stay on their branch, and this README's status section is updated.

## Status

Proof of concept. See the other branches for experiment results.

## Known limitations

- TE14515 is a synthetic teaching model; results show what the method can do, not field performance.
- The boundaries, background heat and rain recharge are fixed by the project rules, so structural problems
  there can only be reported, not fixed, by the agent.
- With 10 wells and many free permeabilities, a good fit is not unique: physical plausibility and
  the cold start matter as much as the misfit number.
