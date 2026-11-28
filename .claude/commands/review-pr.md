---
description: Review a pull request constructively (peer review is graded on the feedback given)
argument-hint: "<PR number or URL>"
---

Review pull request $ARGUMENTS.

1. Fetch it: `gh pr view $ARGUMENTS --json title,body,files,commits` and
   `gh pr diff $ARGUMENTS`. If CI ran, read `gh pr checks $ARGUMENTS`.
2. Check against the linked issue's acceptance criteria (docs/ISSUES.md if it is
   this repo) and these points: correctness, tests, security (secrets, input
   validation, container user), readability, docs updated, CI green.
3. Draft review comments. Each comment must be:
   - specific (file + line),
   - explain **why** it matters,
   - propose a concrete fix or code suggestion,
   - respectful and constructive; also note what is done well.
   Label each: `blocking`, `suggestion`, or `question`.
4. Show me the draft first. Post only after I approve, using
   `gh pr review $ARGUMENTS --comment --body-file <file>` (or `--approve` /
   `--request-changes` as I decide).
