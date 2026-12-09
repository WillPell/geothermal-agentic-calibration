"""UserPromptSubmit hook: remind the agent to load the calibration skill when a prompt is about calibration."""
import sys, json, re
try:
    prompt = json.load(sys.stdin).get('prompt', '')
except Exception:
    prompt = ''
if re.search(r'calibrat|downhole|natural.?state|autough2|upflow|rock type', prompt, re.I):
    print('Project rule: before any calibration action, invoke the autough2-ns-calibration skill with the '
          'Skill tool as your first step, and follow the "Pre-approved calibration decisions" in CLAUDE.md.')
