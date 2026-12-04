# Review hand-off: second round on `review/png-tst-integrated`

For the independent reviewer. The code under review is commit
`19bcdaee74c0fd728ef6c699bb097a2085f46a83`, a fast-forward from
`21f1451b467900d33b1af5f7d84a26438b4fbd97`. The commit that adds this file
changes nothing else. The executed evidence, with each failing check quoted,
is the top section of [VERIFICATION.md](VERIFICATION.md).

All data was synthetic and the runner was the fictional script in
`tests/fixtures/fake_runner.py`. Nothing here is live-verified.

## 1. What changed and why

- `rockflow/conversation.py`: one check (`_authorize`) runs after routing, at
  dispatch, and at the start of every continue, retry and resume. A change,
  follow-up or revision whose recorded source is screenshot feedback ends as
  `handoff_stopped` (`unsupported`) before any engine call. It reads the
  recorded source only, never the wording.
- `rockflow/attachments.py`: the refusal messages say to start a new chat.
  `without_path` also removes the staged file's own name, alone or behind
  `./`; longer names such as `docs/attachment-1.png` are left alone.
- `rockflow/subprocess_adapter.py`: passes the staged file names to that
  scrub for screenshot calls.
- `rockflow/items.py`: a truncated helper excerpt counts only if it shows the
  helper through to its end. A signature, comment or docstring alone keeps
  the recommendation pending evidence.
- `rockflow/dashboard/app.py`, `view.py`: New Chat always removes and
  releases a staged screenshot, including from an unsent draft; hint and
  placeholder say "start a new chat".
- Documents: `README.md`, `SUBPROCESS_RUNNER.md`, `INTEGRATION.md`,
  `VERIFICATION.md`.

One extra fix came from the author's own review of finding 1. If the
project's settings changed after the screenshot answer, the recheck stopped
with the wrong message and left the turn waiting. The marker is now read from
the saved record regardless of current settings.

## 2. Tests added

Each failed against the engine code of `21f1451` before the fix.

- Saved changes (finding 1): a saved change, follow-up or revision after a
  screenshot answer is refused in every waiting state, with no engine call,
  no model call and no new run files. A second test covers the
  settings-changed case; a third confirms a saved change after an ordinary
  answer still continues.
- New Chat (finding 2): New Chat from an unsent draft closes the control and
  releases the upload, from both dashboard entry points and in the browser.
- Truncated helper (finding 3): comment only, multiline signature only and
  docstring only now publish as pending evidence; a fourth test confirms a
  helper that fits in the excerpt still decides.
- Relative paths (finding 4): `./attachment-1.png` and the bare name are
  replaced in the adapter reply and never reach a record, event or error;
  absolute redaction is unchanged; the scrub stays single-pass on a
  620,000-character reply.
- Worker wait (finding 5): the test waits for its second background task, and
  every test in that class fails if a worker thread is still alive at
  teardown. With the wait removed, that guard failed 3 of 3 times.

## 3. Results

Clean export of `19bcdae`, Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first
on `PATH`, isolated `HOME`.

| Check | Result |
|---|---|
| Full discovery | 686 passed, 0 failed, 0 skipped |
| `test_analysis_evidence.py` (text-only evidence) | 12 passed |
| `test_screenshot.py` (screenshot and hand-off) | 35 passed |
| `test_attachments.py` | 14 passed |
| `test_subprocess_adapter.py` | 23 passed |
| `browser_screenshot.py`, `browser_dashboard.py`, `browser_accept.py` | 1 passed each |
| Demo, weekly demo, replay, smoke check, smoke | each exit 0 |

The PNG browser test failed once in 14 runs before the commit, with two
message boxes matching for a moment after Remove. That was a race in the
test, not the dashboard; it now waits for the page to be idle and passed 5 of
5 on the final export.

## 4. Limitations and unverified

- Live vision is not verified. The runner is a script; this proves transport
  and gating only.
- `--new` in the same chat still starts a change. It has no recorded source,
  so it is treated like a new chat and checked against the source. The
  dashboard and the refusals point to a new chat.
- A helper longer than one read (120 lines or 14,000 characters) is never
  shown whole, so a recommendation depending on it stays pending evidence.
  The "shows the end" test uses indentation and parentheses and fails closed.
- If the screenshot answer's run record is deleted or unparseable, a saved
  turn after it is handled as before this round.
- A repository-root file literally named `attachment-1.png` would be redacted
  in a screenshot call's reply.

## 5. Live validation still needed

- Attach a fresh synthetic PNG through a PNG-capable test runner and confirm
  the model reads content visible only in the image.
- After a screenshot answer, type a fully described change in the same chat:
  expect the "start a new chat" refusal and no candidate.
- Leave a change turn pending after a screenshot answer, restart the
  dashboard, press Continue: expect the same refusal.
- Stage a PNG in a brand-new draft, click New Chat: expect the notice and the
  file gone.
- Ask a text-only question whose called helper is longer than one read:
  expect "pending evidence", not Implement.

## 6. Integration notes for private adapters

- An adapter that stages the image itself must strip its own absolute and
  working-directory-relative paths from the reply;
  `rockflow.attachments.without_path(text, directory_name, staged_names)` is
  available for that.
- Hosts calling `Conversation.send` need no change. A refused saved turn
  surfaces as `Stop` with category `unsupported` and the turn status
  `handoff_stopped`.
