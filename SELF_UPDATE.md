# One RockFlow that updates itself

One repository, one launcher, one way to deploy. After the import, accepting a verified change to RockFlow's own
repository moves its development branch and nothing else. Releasing it into the RockFlow you use is a second, separate
approval in the same chat. No terminal.

## What is where

| Place | Holds | Who changes it |
| --- | --- | --- |
| Source checkout | RockFlow's Git repository. The registered project, and the only source of releases | Accept |
| Release home | `rockflow_launcher.py`, the notebook, `release.json`, `releases/COMMIT/` | The import and a release you approve |
| Dashboard home | `projects.json`, models, chats, appearance | You, through Settings |
| Project configurations, run history, private adapters | Wherever they are now | You |

The import reads the last two rows and never moves or rewrites them, except to add the source project when you ask with
`--register`. A release is the complete tree of one commit, read-only. The launcher is part of every release.

## Import

This is the one supported procedure, for a new installation and for a split setup alike. Use the Python that runs the
dashboard, not another one that happens to be on the terminal.

1. Stop the dashboard. Finish or abandon runs that are waiting for you.
2. Check out the reviewed commit on the branch that the RockFlow project targets. `git status` must be clean. Keep local
   edits as a patch outside: nothing uncommitted is imported.
3. Register the UI probe: add the object in [`example/self_update/ui_probe_check.json`](example/self_update/ui_probe_check.json)
   to `checks` in the RockFlow project's configuration. It opens the dashboard in a real browser, so the Python that runs
   the project's checks needs Playwright and a Chromium: Playwright's own, one on `PATH`, or one named with
   `"--browser", "PATH"` at the end of `argv`. If its unittest check runs Streamlit tests, add `-b` after
   `discover`: Streamlit's warnings otherwise break the test listing. RockFlow's whole suite takes long in one process:
   [`example/self_update/regression_check.json`](example/self_update/regression_check.json) is a unittest check that runs
   its files side by side, and only the modules that open the page for a change of the page's own files
   ([how it decides](INTEGRATION.md#how-much-of-a-suite-runs-and-for-how-long)). Check it before the first request with
   `python -m rockflow --config CONFIG check --collect-only rockflow/dashboard/app.py`.
   Add the three checks in [`example/self_update/example_checks.json`](example/self_update/example_checks.json) too: they run the
   tests of the bundled examples, which that suite does not reach. Without them a change to RockFlow is held until a check
   runs these tests, and the page offers to add them.
   Changing a configuration makes older chats of that project read-only.
4. Import, from the source checkout:

   ```
   DASHBOARD_PYTHON -m rockflow.release import \
     --home RELEASE_HOME --repo SOURCE_CHECKOUT --commit FULL_COMMIT --tree FULL_TREE \
     --dashboard-home DASHBOARD_HOME [--python-path ADAPTER_DIR] [--notebook DAILY_NOTEBOOK] \
     [--register ROCKFLOW_PROJECT_CONFIG]
   ```

   `--dashboard-home` is the one in use now. `--python-path` names each directory that holds a private adapter.
   `--notebook` points your daily notebook at the launcher and saves the original beside it as `*.before-import`.
   `--register` adds the RockFlow project if the picker does not list it, as `rockflow` or under the `--project` name.
5. Open the daily notebook's Preview, or `streamlit run RELEASE_HOME/rockflow_launcher.py`. Then run
   `DASHBOARD_PYTHON -m rockflow.release status --home RELEASE_HOME`. It must say `deployed` and name the commit under `Loaded`.

The import stops, and installs nothing, for a dirty checkout, another commit or tree, an adapter it cannot find, a
notebook it cannot read, or a release that does not start. Repeating it is safe, and the way on after an interruption.
Importing over an installed release keeps that release as the way back, with its own host settings. A new launcher that
could not start it is refused: then import into a new release home. An installed release whose files are
damaged is replaced and not kept, and the import says so. To undo an import, put the saved notebook back: everything it used is unchanged.

## Accept, then release

**Accept** moves the target branch, as for every project. The release record, the running dashboard and what a later
start loads stay the same. The chat says **Accepted, not released**. Several accepted changes can wait and be released
together.

**Review release…** on that chat shows the installed commit, the commit and tree that would replace it, and every
accepted change in between with what its checks passed. Looking changes nothing. The release record keeps the run,
tree and check result of each. **Release** approves exactly that step, once: after any other
release, start, failure or rollback it has to be reviewed again. Then RockFlow does the following.

1. It checks that the approval names this step, from the release that is deployed now.
2. It checks that the way from the deployed commit to this one consists only of recorded acceptances with the reviewed
   trees. A manual commit in between, or a candidate nobody accepted, stops it.
3. It exports the accepted tree beside the running one and compares its Git tree id.
4. It starts it once in a new process: same Python, real Streamlit server, one page session, a copy of the project list.
   That process reports the tree of the files it loaded, and must offer every registered project.
5. It switches `release.json`, one file replaced in one step, and restarts the server when no task runs. The page reopens on the same
   chat. "Deployed" appears only after the restarted process has drawn the page and reported the accepted tree, and for as
   long as such a process runs. Every process reports for itself: after a restart an older report no longer counts.

A failure before step 5 changes nothing that runs. A failure after it puts the previous release back, in the same
process where possible. The chat then says **Accepted, deployment failed** with the reason and offers **Review the
release again…**. The acceptance stays: the branch has the commit, the dashboard does not run it. `rollback --home RELEASE_HOME`
returns to the previous release for one that starts but should not stay.

The installed launcher is not replaced by an update, so that it can always start the previous release too. The check in
step 4 uses that launcher. An update whose own launcher differs runs with the installed one; `status` says so, and the
next import installs the new one.

A manual commit stays in the way of later updates on purpose. Review that commit, then import it with the procedure above.

## What depends on the host

| Dependency | If it is missing |
| --- | --- |
| The dashboard process is a plain `streamlit run`, readable in `/proc` | The release is published and checked, but you restart the dashboard yourself. The chat says so |
| The host keeps serving a process that replaces itself (same process id and port) | Same: restart the Preview. The new release loads then |
| The dashboard's Python has Streamlit | The import cannot check the start. Opening the dashboard is the check |
| Playwright and a Chromium for the UI probe | A request that moves a control stops before planning and says so. Nothing else changes |
| The release home is on a disk that supports `flock` and atomic renames | Publishing stops with the reason |

**The one integration check.** Open Settings: the last line names the running release and says whether RockFlow can
restart itself here. Then send the request in [`example/self_update/request.txt`](example/self_update/request.txt),
approve its checks and accept it. Expect "Accepted, not released" and an unchanged page. Then review and confirm the
release. Expect **Record how it went** on the title's row and "Deployed" without touching a terminal. If
the page does not come back within a minute, restart the Preview: `status` then shows whether the process loaded it.

## Rehearsing it

`python -m unittest tests/browser_release.py` does all of this on a disposable clone with a scripted model and a real
browser, including the refusal of a manual commit. It needs Playwright and Chromium. `tests/test_release.py` covers the
other refusals and failed starts without a browser.
