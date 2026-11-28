---
description: Start the next unfinished roadmap phase (branch, implement, verify, PR)
---

Follow the "Workflow per phase" and "No-invention rules" in CLAUDE.md.

1. Read docs/ROADMAP.md and docs/ISSUES.md. Identify the first phase whose
   status is not ✅. If $ARGUMENTS names a phase number, use that phase instead.
2. Tell me which phase you are starting and list its tasks before changing code.
3. Check prerequisites for this phase (e.g. `docker version`, `kind version`,
   `gh auth status`). If one is missing, stop and tell me how to install it.
4. Create the branch from an up-to-date `main` and implement the tasks.
5. Run every Verify check for the phase. Show the real output.
   Save evidence files in docs/evidence/. Ask me for any screenshots.
6. Run `.\scripts\verify.ps1 -Phase <N>` and show its summary.
7. Update docs/ROADMAP.md (checkboxes + status 🟦) and the status in CLAUDE.md.
8. Commit, push, and open the PR with `gh pr create` (body: `Closes #<issue>`,
   summary, verify output). Do not merge it.
9. Finish with: what changed, which checks passed, which could not be run and
   why, and what I need to do next.
