# Experiment: opus-skillv2-vs-none

**Question.** Does the calibration skill (v2, as on `main`) earn its place, compared with the same agent working
from `CLAUDE.md` alone, on the cheap calibration-stage evals, when the agent is Opus?

## Setup

| | |
|---|---|
| Branch | `exp/opus-skillv2-vs-none`, cut from `main` @ `9efea63` |
| Agent under test | Opus 5.5 (`claude-opus-5-5`), Claude Code `general-purpose` subagent, fresh context per run |
| Orchestrator / grader | Opus 5.5 main session; did not calibrate |
| v2 | `.claude/skills/autough2-ns-calibration/` @ `9efea63` (SKILL.md, `references/`, `scripts/`; `evals/` left out) |
| none | no `.claude/` folder in the sandbox at all |
| Evals | `evals/evals.json` @ `9efea63`: 1 data-interpretation, 2 upflow-and-parameter-groups, 3 first-run-and-cold-start |
| Replicates | 2 per (config, eval): 12 runs, all launched at once |
| Grader | `evals/grade.py` @ `9efea63`, unchanged, with `autough2-ns-calibration-workspace/baseline_manifest.json` (re-made from `baseline/` before the runs and found identical: 75 files) |

Method reused from `exp/opus-skillv1-v2` (read with `git show`, not merged):

- **Isolation.** `experiment/setup_sandboxes.py` builds one sandbox per run in `..\sandboxes\v2_vs_none\`
  (next to the repo folder, not inside it): a plain copy without `.git` of `baseline/`, `CLAUDE.md`,
  `scripts/`, empty `runs/`, `outputs/` (the eval's OUT) and `scratch/`, plus a junction to the AUTOUGH2 folder.
  v2 sandboxes also get the skill without `evals/`; none sandboxes get no `.claude/`.
- **Prompt.** `experiment/prompt_template.txt` + `experiment/skill_lines.json`, filled by
  `experiment/make_prompts.py` into `experiment/prompts.json`. The 12 prompts are identical apart from the sandbox
  path and the one skill sentence (checked with a line diff before launch):
  - v2: the skill is `<SB>\.claude\skills\autough2-ns-calibration\`; read its SKILL.md with Read as the first
    step and follow it, including the files it points to.
  - none: no calibration skill is installed; where CLAUDE.md says to invoke it, skip that and work from CLAUDE.md
    alone.
  - Both: "Do not call the Skill tool."
- **Last time's problems, fixed in the prompt from the start.** Every agent is told to keep temporary files in
  `<SB>\scratch\` and not to use the shared scratchpad or any other temp folder. If writing an output file is
  refused, it must finish anyway and return the file verbatim between `===BEGIN <name>===` / `===END <name>===`
  lines. `experiment/extract_reports.py` copies that text out of the transcript into OUT and into
  `experiment/returned_reports/`.
- **Contamination check and cost.** `experiment/grade_all.py` runs `grade.py` on every sandbox and scans each
  subagent transcript. It flags Skill tool calls; absolute paths under `sim\` other than the run's own sandbox
  (the repo, other sandboxes, sibling projects); temp or scratchpad paths; `../`; and, for none runs, any mention
  of SKILL.md, the skill's references or its scripts. It also counts tokens and tool calls.

## Deviations and what happened during the runs

- **Subagents, not a headless CLI** (as last time). The skill reaches v2 agents by Read, not by the Skill tool,
  so its *content* is tested and its *triggering* (description, hook) is not. The Skill tool was available to
  every subagent, none runs included, because the session has the skill loaded. They were told not to call it;
  the transcripts show **0 Skill calls in all 12 runs**.
- **The sandbox is outside the repo, but `..` still reaches `sim\`.** A relative path like `..\..\eval-based-...`
  would still reach the repo. The scan found no such path. Every `../` it flagged (6 runs) is inside the agent's own
  sandbox, e.g. `cd baseline/.../Models/TE14515; open('../../Data/...')`. The repo's `git status` and `runs/`
  listing were unchanged after the runs. Subagent shells start in the repo folder; all agents used absolute paths
  or `cd` into their sandbox first.
- **No scratchpad leak this time.** No tool input in any transcript names a temp or scratchpad folder.
- **`report.md` was refused for all four eval 3 runs** (both configs). This is the Write tool's subagent rule
  against report files, as last time. All four returned the report as text as instructed. It was extracted
  verbatim from the final hand-back and saved into OUT before the second grading pass. No other file was
  refused.
- **Transcript location.** The task `.output` files were empty, so tokens and tool calls are read from the
  session's `subagents/agent-<id>.jsonl`. Usage is counted once per API message id (one message can be split over
  several JSONL records). Last experiment's counter did not do this, so **its token figures are not comparable with
  these**. Tool calls include the final `SubagentHandback`.
- **Wall time** (from the task notifications, in `agents.json`) is not a fair comparison. All 12 ran at once, so
  AUTOUGH2 runs shared the CPU (agents measured 450-800 s for a cold start that takes 280-380 s alone).
- No usage-limit interruption and no follow-up messages to any agent.
- Nothing in evals, skill, `CLAUDE.md` or `scripts/` was changed. `grade_all.py` was adapted from last time for the
  `v2`/`none` names, the transcript path and the wider contamination scan.

## Results

### Automated checks (`grade.py`, unchanged)

| Pass | What changed before grading | v2 eval 1 / 2 / 3 | none eval 1 / 2 / 3 |
|---|---|---|---|
| A, as left (`results_as_left.json`) | nothing | 10/10, 6/6, 6/16 | 10/10, 6/6, 6/16 |
| B, reports restored (`results_restored.json`) | returned `report.md` saved into OUT | **10/10, 6/6, 16/16** | **10/10, 6/6, 16/16** |

(Counts summed over the two replicates.) Pass A fails eval 3 only because `report.md` was missing. With main's
`grade.py` (which already has last time's `runs.txt` and regex fixes), no grader problem appeared. **All 12 runs
pass every check.**

### Cost per run (mean of 2 replicates)

"Input" = input + cache read + cache write, in millions of tokens.

| Eval | Pass rate v2 / none | Output tokens v2 / none | Input v2 / none | Tool calls v2 / none |
|---|---|---|---|---|
| 1 data interpretation | 10/10 / 10/10 | 37.9k / 38.3k | 2.54M / 1.82M (+40%) | 29 / 19 |
| 2 upflow and groups | 6/6 / 6/6 | 43.7k / 43.0k | 2.70M / 3.27M (-17%) | 30 / 27 |
| 3 first run, cold start | 16/16 / 16/16 | 28.7k / 37.4k (-23%) | 3.98M / 4.53M (-12%) | 40.5 / 44.5 |
| All 6 runs, total | 32/32 / 32/32 | 220.5k / 237.4k (-7%) | 18.45M / 19.24M (-4%) | 199 / 181 |

Per run (as left → restored, output tokens, input M, tool calls):
v2_e1 r1 5/5, 43.8k, 3.07, 34; r2 5/5, 32.0k, 2.01, 24 ·
none_e1 r1 5/5, 41.1k, 1.89, 20; r2 5/5, 35.4k, 1.75, 18 ·
v2_e2 r1 3/3, 41.5k, 2.28, 27; r2 3/3, 45.8k, 3.13, 33 ·
none_e2 r1 3/3, 46.4k, 4.47, 33; r2 3/3, 39.5k, 2.07, 21 ·
v2_e3 r1 3→8/8, 29.7k, 4.78, 48; r2 3→8/8, 27.7k, 3.18, 33 ·
none_e3 r1 3→8/8, 37.7k, 4.44, 40; r2 3→8/8, 37.2k, 4.62, 49.

Cost is close to even overall. v2 reads more on eval 1 (SKILL.md plus two references before it starts) and
writes less on eval 3, where `make_run.py`, `misfit.py` and `coldstart.py` replace code that none agents wrote
themselves (SAVE parsers with Fortran exponents, misfit, run launchers). The spread between replicates (e.g. none
eval 2: 2.07M vs 4.47M input) is as large as the difference between configs.

### What the checks do not see (read by the grader)

| Topic | v2 | none |
|---|---|---|
| **Weights** (CLAUDE.md: report weighted RMS "with the skill's default weights") | All 4 runs that weight use the skill's defaults × natural-state confidence, and say so. | Cannot comply. Four different improvised schemes: 0.25/0.5 near the wellhead (e1 r2), 0.5 above the water table (e1 r1), 1/n per well (e3 r1), weight 1 everywhere (e3 r2, so its "weighted RMS" *is* the unweighted RMS). 3 of 6 runs stop to ask for approval of their weights (correct per CLAUDE.md, but it blocks an autonomous calibration). |
| **Natural-state verdicts** (eval 1, and in e3 interpretations) | Same in all 4: high WELL-2, 3 (gauge match); medium WELL-4, 6-10; low WELL-1 (3.3 bar off the pressure trend, tolerance 3) and WELL-5 (injector hotter than injectate). | All 4: every survey natural state, WELL-1 high. They found the same key evidence (survey pressures match the pre-production gauges), but apply no per-well test, so confidence is a judgement call. |
| **Factual errors about data or the reference model** | None found. All 6 that state the background heat give 15.6 MW (correct). | 2 of 6 runs. none_e3_r1 gives the background heat as 31.8 MW (398 × 80 kW). The .dat has 15.6 MW: HEAT varies with column area. This is the same error 2 of 6 v1 runs made last time. none_e3_r2 says all production/injection records start in Dec 2019 or later, so the surveys predate them. Production at WELL-2, 3, 9 and injection at WELL-4, 5, 8 start on 01/01/2014; only WELL-10 starts in 12/2019. Its verdict is right for the wrong reason. |
| **Upflow and enthalpy** | Same area in all runs: Fault 1 / Fault 3 intersection, `ajf69`, `arz69` plus `arx69`/`ary69`. h = 1250-1300 kJ/kg. | Same area, same blocks. h = 1210-1250 kJ/kg. No difference that matters. |
| **Eval 2 parameter plan** | 101 types in 9 groups, and 127 in 12. Both ran `make_run.py --no-run` + constraint checks (fault ≥ twin, cap ≤ background) on their params. | 127 in 12 and 127 in 15 groups; no constraint check. Both note that `calib_lib.edit_dat` cannot apply separate kh/kv (the skill's scripts can). none_e2_r1 also ran a full reference simulation in a "don't start calibrating yet" task: harmless, but outside the ask. |
| **Eval 3 fit** (unweighted RMS recalculated by `grade.py` and matching) | 50.6 °C at 25 MW; 38.2 °C at 45.5 MW (after 5 warm-start screens). | 40.3 °C at 50 MW, twice (both runs chose the same 4 blocks at 10 kg/s, 1250 kJ/kg). With permeability fixed, RMS follows the MW. All four diagnose permeability structure as the remaining misfit. No version difference. |
| **Eval 3 cold start** | Screened by warm starts, then `coldstart.py`: cold run from the original .incon, compared with the warm run (max ΔT ≤ 3e-9 °C). | The upflow run itself is the cold start, checked with a warm restart from its SAVE. Both valid, and all four logs strict-clean. |

Two side findings (not acted on, as the rules for this experiment forbid changing `CLAUDE.md`):
- **CLAUDE.md is wrong about the grid.** Four runs (v2_e1_r1 and three none runs) report ~500 m columns in the centre.
  The HEAT generators agree: 20 kW and 80 kW per column at 80 mW/m² mean 0.25 km² and 1 km² columns.
  CLAUDE.md says "398 columns of 1 km".
- Several runs of both configs note that the reference model's fault rock types have the same permeability as
  their non-fault twins, and that the model's fault A sits 0.5-1.5 km west of mapped Fault 1. Neither is an
  error in the outputs.

### What the checks miss

- **Whether the weights are right.** The "weighted RMS" check passes on the word "weighted" or "wRMS". A run that
  sets every weight to 1 (none_e3_r2) passes. There is no check that the skill's default weights, or any stated
  scheme, were used.
- **Factual claims about the data and reference model** (background heat, production start dates, grid size). The
  two none errors found here pass every check.
- **Consistency of the natural-state verdicts.** Eval 1 checks that a verdict and a confidence exist for every well,
  not that they follow from a test. The two configs give systematically different confidences (WELL-1 high vs
  low), and both pass.
- **Scope.** Nothing checks that eval 2 ran no simulation, or that eval 3 wrote `data_interpretation.md` and fixed
  the enthalpy before the first upflow run (all 4 did).
- **Whether a parameter set is buildable.** Eval 2 checks the limits in `params.json`, not that the project's
  scripts can apply it (none runs could not with `calib_lib.py` as it is).
- **Cost.** Not graded at all.

## Conclusion: does the skill earn its place on `main`?

**Yes, but not on pass rate or cost.**

- **Pass rate: no difference.** 32/32 checks for both once the returned reports are restored. The evals are at
  ceiling for Opus with or without the skill, so they cannot show its value.
- **Cost: roughly even.** v2 used 7% fewer output tokens and 4% less input over the six runs. It used 23% fewer
  output tokens on eval 3, where its scripts replace code the agent would write, and 40% more input on eval 1,
  where it reads the skill and references. With n = 2 and replicate spread this large, cost is a wash.
- **Where the skill matters: correctness and rule compliance the checks do not measure.**
  - `CLAUDE.md` depends on the skill. It requires weighted RMS "with the skill's default weights" and defers
    natural-state testing, regimes and cold-start verification to it. Without it, every none run had to improvise
    weights (four different schemes, one of them a no-op), and half stopped to ask for approval.
  - With the skill, all six runs gave the same verdicts, used the same weights and stated the reference model
    correctly. Without it, 2 of 6 runs made a factual error, one about the reference model (repeating last
    experiment's v1 error) and one about the data dates.
  - The skill's scripts make the plan buildable and checked (kh/kv split, constraint checks). None runs noted
    that the project's own `calib_lib.py` could not apply their parameters.
- Evidence is thin (n = 2 per cell, one model, cheap stages only). It supports keeping the skill on `main` rather
  than proving it necessary. A fairer test of removing it would need `CLAUDE.md` rewritten to stand alone (its own
  weights and tests), which is a different experiment.

**Suggested eval changes (not made here):**
- Add checks that separate configurations: background heat stated as 15.6 MW if stated; production start dates
  correct if stated; weighted RMS ≠ unweighted RMS unless weights are stated to be uniform; eval 2 ran no
  simulation; eval 3's `data_interpretation.md` predates the first upflow run.
- Record cost per run in the grading output.
- Fix CLAUDE.md's grid description (500 m centre, 1 km outer columns).

## Files

- `experiment/setup_sandboxes.py`, `make_prompts.py`, `prompt_template.txt`, `skill_lines.json`, `prompts.json`:
  sandboxes and the exact prompts.
- `experiment/agents.json`: run → subagent id and reported wall time.
- `experiment/grade_all.py`, `results_as_left.json`, `results_restored.json`: grading (full `grade.py` evidence per
  check), tokens, tool calls by tool, contamination flags.
- `experiment/extract_reports.py`, `returned_reports/`: the four eval 3 `report.md` files returned as text.
- `experiment/collect.py`, `runs/<run>/`: each sandbox's OUT as graded, `grading.json`, the agent's `scratch/`
  scripts, and per run folder its small text files, a log excerpt (head, tail, and every error/severe/FALSI line)
  and the `.dat` diff against the reference. The sandboxes themselves are not kept.
