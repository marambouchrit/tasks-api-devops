---
description: Show project status — roadmap claims vs. what verify.ps1 proves
---

1. Run `.\scripts\verify.ps1` and show the summary.
2. Read the status table in docs/ROADMAP.md.
3. Report any phase where the roadmap claims more than the script proves.
4. Also show: current git branch, `git status --short`, open PRs
   (`gh pr list`), open issues (`gh issue list`), latest CI run
   (`gh run list --limit 3`). If `gh` is not set up, say so.
5. End with the single next action I should take.
