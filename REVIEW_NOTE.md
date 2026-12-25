# Review note: one RockFlow that updates itself

- **Branch:** `review/rockflow-single-release-dec24`, from `6f01554524af6772e103578e0bbdaa712241764a`.
- **Tested code commit:** `edfa994d66f534782a53a673720e0dbac62b67ee`, tree `eff35b11c60e496f3a80820749da5471aefec26c`. Later
  commits change only this file and `VERIFICATION.md`.
- **Status: ready for the final check.** Not merged, not deployed. Scripted model and fictional projects only.
- Import procedure, what Accept does, host dependencies, the one integration check: [SELF_UPDATE.md](SELF_UPDATE.md).

## Tests on the tested commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1445 | 0 | 0 |
| same, with `example/self_update/header.patch` applied | same | 1445 | 0 | 0 |
| same, without the patch | Python 3.13.18, Git 2.43.0, no Streamlit | 1283 | 0 | 162 |
| `tests/browser_release.py`: the self-update and the header candidates in Chromium | Python 3.9.25, Git 2.25.1, Playwright 1.60.0 | 5 | 0 | 0 |
| `browser_accept`, `_dashboard`, `_reviews`, `_continuity`, `_screenshot` | same | 5 | 0 | 0 |

161 of the skipped tests need Streamlit, 1 needs setuptools. The two demos, the conversation replay and the offline smoke
exit 2, 2, 2 and 1, as on the base: they stop at an approval or for a missing comparison. The smoke check exits 0.

## What it does

- **One launcher, one release at a time** (`rockflow/launcher.py`, `rockflow/release.py`). The import installs a reviewed
  commit. Projects, settings, adapters and run history stay where they are.
- **Accept publishes** (`rockflow/workspace.py`, `rockflow/dashboard/app.py`). The exact accepted commit and tree, only when
  every commit since the deployed one was accepted in RockFlow. No second approval.
- **Checked before it is switched** (`rockflow/dashboard/startup.py`). A fresh process of the same Streamlit loads the
  staged release and reports the tree it computed from its files. "Deployed" needs the same report from the restarted
  dashboard. Any failure keeps or restores the previous release.
- **Header requests are checked on the drawn page** (`rockflow/ui_requests.py`, `tests/ui_probe_dashboard.py`). A part
  that cannot be read, a missing probe or a missing browser stops the request before planning.
- **The header change is not applied on this branch, on purpose.** It is the first self-update to accept.

## What the browser rehearsal does

`tests/browser_release.py` imports a disposable clone, asks for the header change in the page, approves its checks,
accepts it, and waits for the restarted dashboard. The page then shows the new header, the loaded commit and tree are the
accepted ones, and the kept files are unchanged. A manual commit placed under a later accepted change stops that change
from being published. A second test gives the engine a header whose Settings button is hidden: it is never offered for Accept.

## Findings and what became of them

Each was reproduced before it was fixed.

| Found on | Finding | Now |
| --- | --- | --- |
| `b292a0c` | An interrupted publish mixed two releases' launcher and files | Publishing never replaces the launcher; the switch is one write |
| `b292a0c` | An old report still said "Deployed" | A report counts only while its process runs |
| `b292a0c` | An acceptance naming itself as its start looped | Refused |
| `b292a0c` | The probe read the page's structure, not what is drawn | It uses Chromium only: position, reach and visible words |
| `8821c0e` | A failed import had already switched the release | Everything is read first; the switch is one write, undone on failure |
| `8821c0e` | An import could install a launcher that does not start | The check runs the launcher the way a real start does |
| `8821c0e`, `6fae257`, `d1dced0` | Parts of a request were dropped and the result still offered | Header requests are read whole. Beside the move of one control, another control or a demand stops the request or is checked |
| `d1dced0` | Two browser scripts acted before the page had switched projects | They wait for it |

## Limits

1. No real model, private adapter or managed notebook host was used. Whether the host's Preview survives RockFlow
   replacing its own process is unproven. If not, the release is published and the Preview has to be restarted by hand.
2. The dashboard's checks need Playwright and Chromium on the host. Without them the header request stops before planning.
3. An update that changes the launcher runs with the installed launcher until the next import. A new launcher whose
   *restore* step alone is broken passes the check; `rollback` recovers.
4. A request about one control can still lose an extra wish about that same control when it is not put as an instruction
   ("It should still work but be bigger"), as on the base.
5. Unusual wordings stop with the unread part quoted, and have to be sent again in other words.
6. Other open tabs show the old page until they are used. A publish that is killed can leave a `.check-*` folder.
7. At a very narrow width, the first click outside an open project menu only closes it, as on the base.

## Still to be shown on the real host

1. Import by [SELF_UPDATE.md](SELF_UPDATE.md) into a new release home. `status` says `deployed` and names the commit.
2. All projects, chats, models and the private adapter work as before.
3. Send `example/self_update/request.txt`, approve, accept. The new header appears and "Deployed" is shown without a terminal.
4. Restart the Preview: the same release loads. `rollback` brings the previous one back.
