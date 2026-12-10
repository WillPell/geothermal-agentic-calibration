# Experiment: opus-skillv1-v2

**Question.** Does skill v2 (current `main`) do better than skill v1 (the earlier snapshot) on the cheap
calibration-stage evals, when the agent is Opus?

## Setup

| | |
|---|---|
| Branch | `exp/opus-skillv1-v2`, cut from `main` @ `364b059` |
| Agent under test | Opus 5.5 (`claude-opus-5-5`), Claude Code subagent, fresh context per run |
| Orchestrator / grader | Opus 5.5 main session; did not calibrate |
| v1 | `autough2-ns-calibration-workspace/skill-snapshot/SKILL.md` (SKILL.md only, no scripts or references) |
| v2 | `.claude/skills/autough2-ns-calibration/` @ `364b059` (SKILL.md, `references/`, `scripts/`) |
| Evals | `evals/evals.json` @ `364b059`: 1 data-interpretation, 2 upflow-and-parameter-groups, 3 first-run-and-cold-start |
| Replicates | 2 per (skill, eval): 12 runs |
| Grader | `evals/grade.py` @ `364b059`, unchanged, with `autough2-ns-calibration-workspace/baseline_manifest.json` (verified identical to the current `baseline/` before the runs) |

**Isolation.** `experiment/setup_sandboxes.py` builds one sandbox per run under `runs/_skilleval_opus_v1v2/`
(git-ignored): a plain copy without `.git` of `baseline/`, `CLAUDE.md`, `scripts/`, an empty `runs/`, an `outputs/`
folder (the eval's OUT), a junction to the AUTOUGH2 folder, and one skill version with its `evals/` folder left
out, so the agent cannot see the checks or the grader.

**How the skill reaches the agent (a deviation from real use).** The headless `claude` CLI is not logged in on
this machine, so runs are subagents of this session. Those would load the session's skill (v2) through the Skill
tool, so every run, v1 and v2 alike, is told to read its sandbox's `SKILL.md` with Read as the first step and not to
call the Skill tool. The skill's *content* is compared; its *triggering* (description, hook) is not tested. The
hook does not fire for subagents. Afterwards the subagent transcripts are searched for Skill tool calls and for reads
outside the sandbox (contamination check).

**Prompt.** Identical for every run except the sandbox path: a fixed preamble (sandbox = repo root, read CLAUDE.md,
read the skill file, OUT = `<sandbox>\outputs`, work autonomously) followed by the eval prompt verbatim. See
`experiment/prompt_template.txt`.

## What happened during the runs

- **Usage limit.** All 12 agents stopped on an API usage limit a few minutes in and were resumed with the same
  short message once it reset. No simulation was cut off (agents checked). Wall-clock times include the pause
  and are not reported.
- **Shared scratchpad (isolation leak).** Subagents of one session share one scratchpad folder. Two agents
  (v2_e2_r2, v1_e1_r1) found a script there overwritten by another agent; v2_e3_r2 ran an overwritten script
  once, saw it fail and discarded the output. After the first report, every running agent was told to keep
  scratch files in `<sandbox>\scratch\` and reuse nothing from the shared folder. Each agent that had used it
  re-created its key scripts in the sandbox and reports identical results (v1_e1_r2 corrected one quoted value,
  -1.7 to -1.8 bar). No agent reports using another agent's file for a result.
- **Report files blocked.** For subagents the Write tool refuses files it takes for reports ("Subagents should
  return findings as text, not write report files"). Three eval 3 agents (v1_e3_r2, v2_e3_r1, v2_e3_r2) could not
  write `report.md` and returned it as text; v1_e3_r1 was not blocked. The returned text was extracted verbatim
  from each agent's final hand-back in its transcript into `experiment/returned_reports/` and copied into OUT.
- **Contamination check** (`grade_all.py`): no Skill tool calls in any run, and no tool input names another
  sandbox, the main repo's skill or evals, or the v1 snapshot. Five agents ran `diff claude.md ../../../claude.md`,
  which reads the main repo's `CLAUDE.md` (identical to the sandbox copy). Everything else flagged is a relative
  path inside the agent's own sandbox.

## Results

### Automated checks (`grade.py`, unchanged)

Three passes, kept in `experiment/results_*.json`:

| Pass | What changed before grading | v1 eval 1 / 2 / 3 | v2 eval 1 / 2 / 3 |
|---|---|---|---|
| A, as left | nothing | 10/10, 6/6, 4/16 | 10/10, 6/6, 2/16 |
| B, reports restored | returned `report.md` saved into OUT | 10/10, 6/6, 6/16 | 10/10, 6/6, 5/16 |
| C, `runs.txt` normalised | each `runs.txt` reduced to the folder names it contains (original kept as `runs.agent.txt`) | 10/10, 6/6, **14/16** | 10/10, 6/6, **14/16** |

(Counts summed over the two replicates.)

Why pass C: all four eval 3 agents wrote `runs.txt` with a description after each folder name. `grade.py`
reads each whole line as a path, finds no folders and fails five checks. The prompt only asked to "list any run
folders", so this is a grader problem, and it hit v1 and v2 alike.

The 4 eval 3 failures left in pass C are regex misses; on reading, every one is correct:
- Cold-start verdict (v1_e3_r1, v1_e3_r2, v2_e3_r1): all logs pass the strict test and the reports say the result
  "holds up" / "Yes". The regex wants pass|verified|clean|succe on a line containing "cold".
- Unweighted and weighted RMS (v2_e3_r2): both are given (40.18 / 39.18 °C), labelled "RMS" and "wRMS"; the word
  "unweighted" never appears.

**On these checks v1 and v2 are equal: after reading the failures, all 12 runs meet every check.** The evals
are at ceiling for Opus and do not separate the versions.

### Cost (from the subagent transcripts)

Mean per run (2 replicates). "Input" is input + cache read + cache write.

| Eval | v1 output tokens | v2 output tokens | v1 input | v2 input | v1 tool calls | v2 tool calls |
|---|---|---|---|---|---|---|
| 1 data interpretation | 135.6k | 73.1k (-46%) | 6.68M | 4.33M (-35%) | 35 | 28 |
| 2 upflow and groups | 72.7k | 75.4k (+4%) | 4.11M | 5.14M (+25%) | 23.5 | 29.5 |
| 3 first run, cold start | 94.1k | 56.5k (-40%) | 10.62M | 7.06M (-34%) | 50 | 43.5 |
| All 6 runs, total | 604.9k | 410.0k (-32%) | | | | |

Eval 1 and 3 are where v1 agents write their own parsers, IAPWS code, weights and misfit code, and v2 agents call
`interpret.py`, `misfit.py`, `make_run.py` and `coldstart.py`.

### What the checks do not see (read by the grader)

| Run | Finding |
|---|---|
| Eval 1, all four | Same verdicts in all runs (high WELL-2, 3; low WELL-1, 5; medium the rest), same regimes, same conceptual model. Enthalpy 1200-1265 kJ/kg. No version difference. |
| Eval 2, all four | Same upflow cluster (Fault 1 / Fault 3 intersection, `ajf69`, `arz69`, plus `arx69`/`ary69`). Totals: v1 24.8, 31.2 MW; v2 25.2, 50.0 MW. Both v2 runs ran `check_constraints.py` on their params; v1 has no such script. |
| v1_e2_r1, v1_e3_r1 | **Factual error about the reference model**: background HEAT given as 31.8 MW (80 kW x 398 columns). The .dat has 15.6 MW: HEAT varies with column area (144 columns at 20 kW, 78 at 80 kW, others in between). Both v2 runs that state it give 15.6 MW. |
| Eval 3 fit (independently recalculated) | v1: 47.7 °C at 36 MW, 44.6 °C at 30 MW. v2: 55.0 °C at 25 MW, 40.2 °C at 50.4 MW. With permeability fixed the RMS mostly follows the MW chosen; no version difference. All four diagnose the remaining misfit as permeability structure. |
| Eval 3 cold start | v1 runs made the upflow run itself a cold start and checked steady state with a warm restart. v2 runs used `coldstart.py` (or ran the cold start beside a warm run) and compared the two states. Both valid; all four strict-clean. |

## Conclusion

- **Pass rate: no difference.** All 12 runs meet every check once two grader mis-specifications are allowed for.
  The evals are at ceiling for Opus and cannot show whether v2 is better.
- **Cost: v2 is cheaper.** About a third fewer output tokens overall, and 40-46% fewer on the two evals where
  v2's scripts replace code the agent would otherwise write. Eval 2, which needs no scripts, costs the same.
- **Correctness beyond the checks: weakly favours v2.** 2 of 6 v1 runs misstated the reference background heat
  by a factor of 2; no v2 run made a factual error that I found.
- Evidence is thin (n = 2 per cell, one usage-limit interruption, a shared-scratchpad leak), so this supports
  keeping v2 on `main` rather than proving it better. v2 is already on `main`, so there is nothing to promote.

**Suggested eval changes (not made here):**
- `grade.py`: take folder names out of `runs.txt` lines rather than whole lines.
- `grade.py`: widen the cold-start verdict pattern ("holds up", "yes", "PASSED"), and accept "RMS"/"wRMS"
  (or ask for the words in the prompt).
- Add checks that can separate versions: a stated background heat that matches the .dat, and cost per run.
- Run future evals so each agent has its own scratch folder and may write `report.md`: a logged-in headless CLI
  per sandbox, or a different output file name.
