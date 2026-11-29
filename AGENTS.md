# Working on RockFlow

- Keep direct requests and weekly repairs on `Engine._start` and
  `Engine._advance`. Keep plans, edits, model reviews, and executed checks
  as separate decisions with recorded evidence.
- Read `README.md`, `INTEGRATION.md`, and the affected code before editing.
  Treat shipped sample fixtures and scripted models as test inputs.
- Validate model-derived paths and structure at the engine boundary. Let
  trusted project configuration select executable commands. Keep the plan's
  exact file set, configured write scope, and protected check paths enforced.
- Pin Git inputs to commits. Use a distinct task worktree and a compare-and-swap
  ref update for the reviewed tree. Leave publishing and merges to explicit
  host controls.
- Use the standard library and existing Git operations. Keep integration code
  behind the model, command, and repository interfaces.
- Run `python -m unittest discover -s tests -v` and both offline demos after
  changing lifecycle behavior. Exercise failures and success through public
  entry points. Update `VERIFICATION.md` with observed results.

- `CLAUDE.md` is authoritative for policy and constraints. This file covers repo
  mechanics only. If the two disagree, follow `CLAUDE.md` and flag the conflict.
