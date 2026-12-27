# Working on RockFlow

`CLAUDE.md` is authoritative for policy and constraints, including the hard
Python 3.9 and Git 2.25.1 compatibility requirements. This file covers repo
mechanics only. If the two disagree, follow `CLAUDE.md` and flag the conflict.

## Where things live

| Module | Responsibility |
| --- | --- |
| `rockflow/engine.py` | One change engine for direct requests, analyses, weekly repairs, and `accept` |
| `rockflow/conversation.py` | Durable `talk` sessions and project selection |
| `rockflow/memory.py` | Per-project notes: decisions, rejected approaches, facts, hypotheses |
| `rockflow/items.py` | The analysis contract: strict validation of a reply and its one field repair, the eligibility of each proposed change, and the published snapshot with identities and digest |
| `rockflow/actions.py` | For records made before the analysis contract: what each option leads to, read from its wording, and whether an assessment supports a change |
| `rockflow/continuity.py` | What a follow-up analysis points at in an earlier one, and the bounded copy it carries |
| `rockflow/guidance.py` | Specialist guidance for one analysis: the registry with revisions, the order in which a text is chosen, the composed suffix and its limits |
| `rockflow/verification.py` | Fail-before/pass-after proof on isolated base and candidate trees; the operator's explicit characterization requests, the words that offer a reproduction (the conversation asks; only the reply `reproduce only` starts one), and what a reproduction run observed |
| `rockflow/check_setup.py` | What a configured check would collect, read from its command and the tracked files; the one name for what a run of it showed; what that supports about the whole suite |
| `rockflow/candidates.py` | The durable copy of every candidate's source (a ref and a patch), its recovery and its comparison with the target. It holds no evidence |
| `rockflow/evolution.py` | Existing tests the project owner declared as its own (`project_tests`): which files open, what may change in them, the isolated runs that show it, and the binding checked again at Accept |
| `rockflow/retirement.py` | Existing tests of behavior the owner asked to remove, in any project: which they are, the only edit offered (written by RockFlow, never by the implementer), and the one question to the owner. `evolution.py` proves it |
| `rockflow/git.py` | Task worktrees, scoped reads and edits, check exports, and ref CAS |
| `rockflow/model.py`, `rockflow/subprocess_adapter.py` | Model roles and the host-neutral runner adapter |
| `rockflow/core.py`, `rockflow/onboarding.py` | Config, command runner, run records, and `register` |
| `rockflow/workspace.py` | Dashboard API: project and model lists, conversation index, task status, background runner |
| `rockflow/outcomes.py` | What came of each task: figures from its run records, and the person's own record in `outcomes.json`. A figure without a record is None, never 0 |
| `rockflow/configure.py` | Settings layer: appearance, project registration and edits (through `onboarding`), model list and Model Test, with backups and atomic writes |
| `rockflow/dashboard/` | Optional Streamlit dashboard (`app.py` and `settings_page.py` are the only Streamlit imports; `app.main()` is the entry point), `board.py` (what the board and a project's page say about a task, read from its records), `drafts.py` (unsent text kept per page), preview sanitizer, launcher, `theme.py` (the one theme definition behind the flags, `.streamlit/config.toml` and the live presets), `style.css` and `appearance.css` |
| `example/dashboard/` | Fictional dashboard projects and the scripted model used by its tests and `--demo` |
| `example/conversations/options.py` | The two-option fixture: two eligible changes to the same UI file, a scripted implementer that can write the wrong one and a reviewer that reads the diff; `tests/test_options_journey.py` drives it |

## Rules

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
- Keep guidance texts as instruction prose only: no links or commands, each
  within `guidance.MAX_BYTES` as composed, asking only for the reply fields the
  analysis validator accepts. A model, an operator or a host supplies only a
  registry name. The text reaches the model as a system suffix and never enters
  the context. Raise an entry's `revision` with any change to its words: a test
  pins each revision's digest. A resumed or retried run carries the words saved
  beside it, never newer ones.
- Keep earlier model output out of prompts. A follow-up carries it only under `follow_up` in
  the context, as whole items or named omissions within `continuity.MAX_BYTES`. The one field
  repair of an analysis reply carries that reply's own findings only under `field_repair` in the
  context (`items.repair_request`), never in the system prompt. Ask the
  operator when a numbered reference is missing or fits two recent analyses; never pick one.
- Offer "Implement" only for an option that plainly asks for a repository change, or that is a concrete
  patch in substance (`actions._patch`: a target, an edit order on named code, specific tests, and no
  sentence beyond a plain scope statement that waits, decides or acts outside the repository); never for
  a label alone. When the wording is unclear it is a discussion. Render options from the kinds recorded with the
  analysis, in the conversation and in Details alike, and never rewrite a record to add them.
  An assumption is not evidence: do not let one authorize a hand-off. Decide support from the recorded
  `basis` and `support` fields when an analysis has them; the wording rules are only for records without.
  An operator's typed "Implement option N" binds item N; never let routing substitute another.
- After changing lifecycle behavior, run `python -m unittest discover -s tests -v`,
  `python -m rockflow demo`, and `python -m rockflow demo --weekly`. Add
  `python -m example.conversations.demo` for conversation, memory, or acceptance
  changes and `./offline_smoke.sh` for adapter changes. Exercise failures and
  success through public entry points. Update `VERIFICATION.md` with observed results.
- After changing `rockflow/dashboard/theme.py`, run `python -m rockflow.dashboard --write-config .`
  so the checkout's `.streamlit/config.toml` matches; a test fails until it does.
- Keep every palette color in `theme.py`. `style.css` and `appearance.css` use its `--rf-*`
  variables and Streamlit's `data-testid`, `data-baseweb` and `st-key-*` hooks, never generated
  class names. `appearance.css` also matches Streamlit 1.50.0's own colored-text values, which a
  test checks against the installed Streamlit. After a Streamlit upgrade, recheck the presets in a
  browser.
- Keep Streamlit out of the engine, CLI and `rockflow/workspace.py`. The
  dashboard's AppTest tests (`tests/test_dashboard_app.py`, `tests/test_project_board.py`, `tests/test_outcomes.py`) skip without
  Streamlit; after dashboard changes, run them in an environment that has it.
