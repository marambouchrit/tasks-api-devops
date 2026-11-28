---
description: Run the roadmap verify checks for a phase and report real results
argument-hint: "[phase number, empty = all started phases]"
---

Verify phase(s): $ARGUMENTS (if empty: every phase that is not ⬜ in docs/ROADMAP.md).

Rules: only report what you actually ran in this session. Never infer a pass.

For each phase:
1. Run `.\scripts\verify.ps1 -Phase <N>` and show its output.
2. Run the manual "Verify" commands from docs/ROADMAP.md that the script does
   not cover (e.g. curl calls against a running container or cluster, `gh` checks).
3. Check that each evidence file listed for the phase exists in docs/evidence/.

Output a table: Phase | Check | Command | Result (PASS / FAIL / NOT RUN + reason).
Then list exactly what is missing to reach ✅, and correct docs/ROADMAP.md if
its status claims more than the checks prove.
