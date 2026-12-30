# RockFlow

RockFlow turns an application change request into a local Git task commit. It
discovers relevant code, plans the change, applies scoped edits, runs configured
checks, and gives the actual diff to a fresh reviewer call. Failing checks or
blocking review findings can trigger a bounded correction. A weekly review
opens repairs through the same change engine when a configured check
reproduces a specific application defect.

## Run the sample

Clone the repository and open a terminal in its root directory. Use
Python 3.9 or later and Git 2.25 or later on PATH. RockFlow has no third-party
dependencies; only the optional [dashboard](#use-the-dashboard) needs Streamlit.
Use `py -3` on Windows if that is how you start Python.

```sh
python -m rockflow demo
python -m rockflow demo --weekly
python -m unittest discover -s tests -v
```

Compare full synthetic answers across model and guidance choices, or import a
locally collected study for blind pairwise review. See the [offline quality benchmark](example/quality/README.md).

To get a `rockflow` command that works from any directory, install the
checkout in editable mode into the Python environment you use for RockFlow.
Offline, `--no-build-isolation` makes pip use the setuptools already installed
there instead of downloading a build environment:

```sh
python -m pip install -e .
python -m pip install --no-build-isolation -e .
```

The second form works offline with pip 23 and setuptools 58 or later. With
setuptools 64 to 70.0, pip 23.1 or later also needs the `wheel` package in that
environment, or the build stops with `invalid command 'bdist_wheel'`. After
installing, `rockflow ...` and `python -m rockflow ...` are interchangeable.
Keep the editable install: the demos use fixtures from the checkout. The
command imports model adapters and environment providers from installed
packages and the RockFlow checkout root, never from the directory it runs in.

The demo uses scripted model replies. Its discovery calls, scoped file writes,
Git worktree and commit, application subprocesses, and test assertions run
locally. The sample CLI writes a JSON register. The repair rejects empty and
whitespace-only usernames before writing while preserving existing rows, the
optional name, and the original text of accepted fields.

The direct demo prints `save-flow=1` on attempt one and
`save-flow=0  review=pass` on attempt two, then reports a ready task branch and
its commit. Weekly first reports `[1, 1]  confirmed=True` for the same persisted
defect and then reports both checks passing on the repair. Both demos leave
`main` at the original sample commit. To retain the example under a known
location, use `--destination ./my-demo` with a fresh sample directory.

The optional live bridge uses an already installed, authenticated, approved
Codex CLI. It starts a fresh CLI session per model call. Use `--model` with
`--live-codex` to select a model recognized by that CLI. See
[VERIFICATION.md](VERIFICATION.md) for the live attempt in this environment.

```sh
python -m rockflow demo --live-codex
```

For a complete analysis → implementation → verification conversation on one registration,
see the [continuous pilot commands](INTEGRATION.md#continuous-repository-pilot).
The [two-turn example](INTEGRATION.md#two-turn-python-pilot) also illustrates custom scopes and check contracts.

## Register an existing checkout

Run these commands from the RockFlow checkout, or from anywhere using the
installed `rockflow` command. Substitute local paths for the
application checkout, its Python environment and a working adapter config.
Use a trusted directory outside the application for the generated config and run storage.
`--config` is a global option and goes before `register`. Use at most one of
`--checks-from` and `--suite`. With `--checks-from`, `--python` only replaces
`{python}` in the reused checks. Register reports every argument problem at once.

```sh
python -m rockflow --config app.json register /path/to/application --base main --model-config /path/to/approved.json --python /path/to/project-venv/bin/python --preview
python -m rockflow --config app.json register /path/to/application --base main --model-config /path/to/approved.json --python /path/to/project-venv/bin/python
python -m rockflow --config app.json talk "Analysis only. Trace how the application displays a blocker and recommend one improvement."
python -m rockflow talk "Implement that recommendation and show me it works."
python -m rockflow talk
```

Registration reads the committed tree. New registrations default to repository-wide read and
candidate write patterns (`*`) within the engine's path and file protections. Use repeated
`--read` and `--write` options to narrow the scopes. For Python projects, registration configures
a regression command even before the first test exists. Use `--suite pytest` or
`--suite unittest` to override discovery. To reuse an existing verification
catalog, use `--checks-from /path/to/verification.json`. That file supplies a
`checks` array in the existing project format. The adapter config supplies
only `adapter` and `model_options`. Registration creates a new file and refuses
to overwrite another config. A full commit SHA or a local remote-tracking ref
such as `refs/remotes/origin/main` can also select the base.

Globs match case-sensitive Git paths relative to the repository root. A star
matches across directory separators, so `src/*.py` includes nested packages.
Both scopes must permit a new module or test file. Discovery and analysis see
tracked files at the pinned revision. Use repeated `--local-read exact/path` to expose selected local references within read scope.
Those files are read from the original checkout and stay outside the candidate. The editor rejects ignored new paths, links, non-text content
and files over 300,000 bytes. It excludes hidden components and directories
such as `vendor`, `node_modules` and `dist`. Direct source reads stop at
500,000 bytes. The local check exporter requires regular portable files across
the whole tree, including paths outside model scope.

## Talk to a project

Select a trusted project config on the first turn. RockFlow remembers the project
and the current assessment across CLI processes. Run the second command when you
have reviewed the findings, even in a new terminal the next day.

```sh
python -m rockflow --config tracker.json talk "Look at how the tracker shows blockers and recommend an improvement"
python -m rockflow talk "Implement that recommendation and show me it works"
python -m rockflow talk
```

An assessment ends with cited findings, numbered recommendations, tradeoffs and
suggested verification. You can say “implement the second recommendation.”
A clear direct objective can go straight from intake to the change engine.
An operator answering a product question after failed verification can clarify the
applicable behavior in plain English. RockFlow revisits the plan on the same
staged candidate and shows the old and new check selections. The session
remembers up to twelve recent question/answer pairs per project policy, with
their originating objective. Model context size can limit how many fit on a call.
The current request can supersede a prior product decision.
A product question pauses the turn. Your next message answers it.
`talk` without a message shows the current result. `talk show` prints the status, pending
question, latest checks and failure excerpts, review, diff path and available Git identifiers
without a model call.
Changes run in the foreground and produce a local task commit and reviewable diff.

To apply the active assessment in another project, select the destination:

```sh
python -m rockflow --config tranche.json talk "Use the supported finding to update my tranche reviewer"
```

RockFlow supplies the selected recommendation, all findings and qualifications,
answers, inspected-path citations and source commit to the change engine. If the
assessed ref advanced, use `python -m rockflow talk refresh` to repeat the
question against the current source. Review that result before requesting a
change again. An assessment with zero findings cannot seed an implementation.

For a fix stated only as exact examples, `talk --new --confirm-example "Fix labels.tidy(\" Fern \") to return \"fern\"."`
asks one fixed question before any model call: reply with exactly the shown assertions to keep them as the
verification. Any other reply is a clarification that ends it. Approval, review and Accept are unchanged.

Use `talk --new "objective"` for a separate request; in the dashboard, start the message with `--new`. It works
after a turn that timed out or was interrupted too: that turn and its run records stay as they were, and nothing
is retried for you. After a model timeout RockFlow suggests asking a smaller first step this way. When an
implementation call met its deadline, `continue` instead keeps the validated plan, reads the files it had inspected
again from the current candidate and asks for the edits in smaller batches. An independent change starts from the configured base. A request to revise the last
reviewed change in this project starts from its reviewed commit. A reviewed task commit becomes part of that base through your
normal integration process. To keep two conversations active across unrelated
requests, pass a distinct `--session /trusted/directory` before `talk` each time.
The default is `~/.rockflow/conversation`. Keep session directories outside
project checkouts and give them the same access controls as project run storage.
Use `talk continue` after a blocked or interrupted run. A run that already staged a
candidate continues in place: the same run, checkout, tree, approvals and review records,
with passing check results reused only for the identical tree and check configuration. A
candidate changed by hand is verified again from the approval on. If the target branch
moved under a directly typed request, the candidate's diff is carried onto the new base
and nothing earlier is reused. Any other run restarts from its pinned revision in a fresh
worktree, with the last recorded tree and plan, and reruns its checks. Say `abandon` to end
a stopped candidate without touching the target, or `revise: <the request as it should
be>` to restate it. Each earlier blocking finding needs
an explicit disposition and supporting evidence on re-review. A model call the provider
reported as temporarily unavailable is retried for you within a small fixed limit; inspect
the displayed error before continuing after any other provider failure.

The intake adapter interprets natural language, including the intended target.
Only the operator's config can select a repository. If intake identifies a
different named project, select its config and say `talk continue`. The default
subprocess mapping uses the planning model for intake; set `models.intake` to
override it. Intake has no repository inspection or command tools.

**Replay the seven fictional journeys** with Python 3.9+ and Git 2.25+:

```sh
python -m example.conversations.demo
```

This runs the real CLI in a fresh process for every message, prints the tracker
view from the reviewed checkout, checks dates in the rule history and tests a
fixed one-sheet Excel-to-CSV handoff. The fourth journey is a methodology review
with specialist guidance, whose second option then becomes a reviewed candidate.
The fifth follows up on one finding of such a review. The sixth asks an
analysis-only question, whose guidance one small call chooses. The seventh is
an assessment that rests only on an assumption, which cannot become a candidate.
The default adapter scripts all model decisions. Use `--destination /fresh/directory` to retain a known location.
In an integration environment, supply `--model-config /path/to/approved-project.json` to repeat the
exercise with that config's adapter and model options on the fictional repos. The seventh journey is
scripted only: a real model is not asked to produce an assessment that rests on an assumption.
The workbook reader in the fixture handles its fixed inline-text template. Use
the host's actual template and approved spreadsheet reader to validate that integration.

## Use the dashboard

The optional dashboard is a local browser view of the same conversations. It
needs Streamlit in the Python environment that runs RockFlow; the engine and CLI
do not. It was developed and tested with Streamlit 1.50.0 on Python 3.9. Run it
from the checkout or the editable install. A regular install does not include it yet.

```sh
python -m pip install streamlit==1.50.0
python -m rockflow.dashboard --demo /fresh/directory
python -m rockflow.dashboard
```

`--demo` creates two fictional projects whose model replies are scripted and
opens them. Git, checks, reviews and acceptance run for real there. The page is
served at `http://127.0.0.1:8501`; use `--port` and `--address` to change that.
The launcher runs Streamlit headless with usage statistics and file watching
off. The page uses system fonts and made no requests beyond the local server in
testing. Keep the address local: the dashboard has no sign-in and can move the
target branch.

The first page is the **project board**. Its headline counts what needs you and what runs. The
projects with the latest activity come first, there and in the menus, and keep their places while a page is open. Each
project has a card with its state, its present task, a bar with five parts (Plan, Change, Checks,
Review, Ready) and one line on what is happening. **Open** opens the project; a finished change has
**Open to review** instead. Accepting happens only inside the project. **Finished earlier** lists what
was accepted recently. What waits in an older chat counts too: the project's page lists it under
**Also waiting for you**.

The bin beside a chat there, in **Chats** or on its own page **moves it to the trash**, also while another task of the
project runs. It then counts nowhere as waiting, and nothing can be sent or accepted in it. Nothing is deleted: **Chats**,
**Trash** shows it, and **Restore** brings it back as it was. A chat that is working has to be stopped first.

Under the headline and in **What came of it, by project**, the board says what the work led to. Each change has a mark:
filled when you accepted it, outlined while it is open. **Time and cost** opens the rest: questions answered, your own
time, how long RockFlow worked, its model calls and how often it stopped for you.
These come from the run records. A revised request counts as a new try. What no record can know you add yourself with
**Record how it went**, on a project's page or in Details: whether the result was right, your own minutes, minutes spent on
RockFlow itself, and what your usual way takes. It is kept in `outcomes.json` in the dashboard home. Whatever is missing
is shown as "not recorded". **Net time** uses only tasks with complete figures of yours: the usual way's time counts for a
finished task you called right and for which you gave the minutes on RockFlow itself, if only 0. Your own minutes and all
recorded upkeep are taken off. Work on RockFlow's own source is listed apart as **Work on RockFlow itself**: it is in none of the
results above, and your minutes on it come off the net time.

A task's record can also say what problem it solved, shown under **Finished earlier**. A project's page has **In use**: who uses it
now, in your words. RockFlow never works that out from what it did.

A project's page shows its present task: the time so far, the same bar, the start of the code change,
and **Review and accept** once the change is ready. **See all changes** and **Details** open the
evidence. Beside it, **Checks** lists the original code's tests, the new test before and after the
change, and the full run, each with its recorded result. A check that did not run says so. The
conversation, with its questions, options and approvals, is below. **Other projects** shows the rest
with their state and switches to them. Switching never stops or restarts a task.

**Stop** interrupts the task of that project only, as Ctrl+C does on the command line. The step under
way ends first, which can take a few minutes for a model reply. What was done is kept, and **Continue**
takes it up again.

**A change to how a page looks** needs no setup. RockFlow writes a small check that opens the page with made-up data before and
after the change, and a second model confirms that it shows what you asked. When the page cannot be opened in a test, a change that
alters only what the page shows can still be Ready once the tests pass and the second model agrees. RockFlow then says that it
did not open the page and lists what to click. Moving a table or a caption
with a value, also a time such as "Last refresh 10:40", or adding, moving or crossing a divider, needs the ordinary proof for now. Changes to logic, data, calculations or mappings need the same proof as always.

**A new feature** leaves a regression test in the project's own suite, so a later change that breaks it is caught before you can accept
it. You do not have to ask for one. The line **Regression test** beside the change says in plain words what it checks. When no
useful test can be written, the change can still be Ready, and that line says that nothing guards it.

The bar at the top is the same on every page: RockFlow opens the board, the folder menu switches
projects and opens the read-only project notes, then **Chats**, **New chat**
and the Settings gear. **Copy all for Copilot** is left of the project's name, and in that bar on the board. The message box below it writes to the open project. On the board, choose the
project beside it first; without one nothing is sent. Text you have not sent yet stays with its page
until you send it or reload the browser.

**When a change does not come out right**, RockFlow corrects it up to four times by itself (`corrections` in the project's settings, 0 to 5),
then says what kept failing and offers **Continue**. Edits it refused do not count. Raising the number keeps open conversations open;
lowering it makes them read-only, like any other settings change. When failed tests used the corrections up, the first thing the
independent review finds after the tests pass is still corrected once by itself, unless the number is 0.

**A new chat knows about unfinished work.** When its first message is about a change that stopped in another chat, or asks what is
unfinished, RockFlow shows that change, where it is and why it stopped. Reply **continue** to go on with it as a new run that is checked
and reviewed from the beginning, or **new** to start from scratch. It never goes on by itself, and the earlier chat stays as it is.

Ask **what is unfinished?** for the list of kept changes with their run numbers, also those that cannot be checked again, with the reason and
what still works, such as exporting the patch. **continue <run number>** takes up exactly that run in any chat of the project, or says why it
cannot. It never falls back to another one.

**Ask to see it first.** With a sentence such as "Show me the expected behavior before coding", RockFlow shows what should happen, with an example, and
starts only after your yes, also when the change needs no test. The question says when no test is planned.

**A step nothing can run is said before any edit.** When the plan needs something run that no configured check covers, RockFlow asks whether you want to
add a check or go on without it, and tells the reviewer what you agreed. A plan may also ask for **one command** on a Python file of the project. You see it with the
exact change, and it runs once, only after you approve both, with a time limit. **It runs with your account's access**: RockFlow does not
contain it, so read it as you would before running it yourself. The approval names that exact command: a saved reply or an old button for another one is refused. Its output stays in the run's own folder, and the reviewer gets a bounded part.

**A stop names the next step.** When the same failure would only repeat, it names the finding and takes your decision: **continue: <what should
happen>**. The implementer and the reviewer both get your words. They approve nothing. A request that states exact calls and results takes **revise:** and
the whole request instead, because other words could change what has to be proven. The page also says where the cause
lies when the record shows it: the change, the project's test setup, this computer, or the model. When somebody else's commit reached the target, a change that
still fits is carried over, and one that does not fit is made again only after you say **rebuild it**.

**It looks before it asks for data.** A question that calls data missing or asks for a file or an example goes back once while files in the
project that may hold it are unread. If it still has to ask, it says where it looked.

**What waits for you is at the top of the project's page**, under the message box: a question, an approval with the whole change it covers,
Continue after a stop, or the final Accept. The conversation below only points there.

**Before it writes a test**, or changes what one expects, RockFlow asks you once in plain words whether that is what should happen, with an
example. Answer **Yes, that's right**, or write what should be different. With several at once, correct one by its number (**2: it should be 10**) or its own
field on the page; the others stay word for word as they are and are shown again with it. It remembers what you confirmed for the project
(under Project notes) and does not ask the same thing twice.

**Copy all for Copilot** copies the whole run in one click, to paste into
another assistant for help: the request, questions and answers, plan, complete
patch, check results with the output of what failed, review, proof, why it
stopped and the troubleshooting bundle. On the board it copies the present task of
every project, and **Copy all** on a card copies that project's. It holds project code and test output.
Text that looks like a credential is masked, but that is a pattern match, so
paste it only where the project's code is allowed. Very long parts are cut and
say so. Where the page may not copy, the text is shown selected for Ctrl+C.

**Settings > Appearance** has the RockFlow colors, light and dark themes, accents and a color picker
for a background, an accent and a text color of your own. The text color sets headings, body text and the quieter
shades; **Theme's own text color** goes back. Text stays readable: a picked color
that would prevent it is made a little lighter or darker. Settings puts **Add project** and
**Add model** before their respective lists. The composer shows the recorded
model and step while work is running, once that information is available.

The message box is one line beside the model. Click it and it opens over the page, large enough to paste into. A
click outside, Escape or sending makes it small again and keeps what was not sent. While RockFlow works it says so
in the same line, and it has a colored edge when RockFlow waits for your reply.

**Reviews**, an icon beside the gear, opens four read-only presets. Choose
**Simplify**, **Find bugs**, **Review UX** or **Check product fit**, and add
an optional area, journey or app purpose. **Run review** starts a new review
chat in the selected project using the composer’s model choice. With Automatic,
the review uses the questions model. Find the citations, limits and suggested
next steps in **Details**.

The pilot reviews source. If a screenshot is staged in the composer, finish
or remove it there before running a preset. A review can be clarified or
retried in its own chat. Use **New chat** for a separate request and **Reviews**
to run another preset.

A finished change reads as one line each in the conversation: checks, review
verdict and proof, plus a pointer when there are things worth knowing. The
reviewer's full note, findings, caveats and test output are in Details. Proof is
worded by kind of change. A new feature or interface improvement is never shown
as a failed bug fix, and a bug fix still needs a test that fails before and
passes after.

The conversation shows the answer first. Longer prose has a preview and a
**Read full response** control, with actions and **Details** outside the fold.
**Details** opens the numbered
findings, source citations, qualifications, all options and remaining questions.
Eligible actions keep their option numbers in both places. Use **Preview change**
to open a proposal’s file list and verification plan. A follow-up can open the
earlier answer’s evidence from its Details panel when that turn is in the same
chat.

Only an option that plainly asks for a change to the repository has an **Implement option N** button,
which starts the usual candidate, checks, review and acceptance. Plainly
means an instruction to edit whose object is a thing a repository holds
("add a warning", "change the status mapping") or that names code ("guard
the division in `per_serving()`"). A method to try, a label set to build, a
person to ask, an abstract "fix the code" and a change put off until later
are not that. A detailed patch counts too when its instruction comes after a
label or a location, or a tradeoff says "could": it must name a file or a
function, order an edit to named code, say which tests check it, and say
nothing, outside a plain "this does not change ..." statement, about evidence,
an evaluation, waiting or deciding, or acting outside the repository. A label
such as "code change" counts for nothing. An option
that proposes an experiment or evaluation has **Plan this evaluation**: a
read-only follow-up that writes a plan and runs nothing. An option that asks
for evidence RockFlow has not seen, or for a decision or clarification, has
no button and a short tag instead. When the wording is unclear the option is
treated as a discussion. You can still say "Implement option 2" or
"Implement recommendation 2" to go ahead with any option the assessment
supports: RockFlow implements exactly the displayed item you name, asks when
the number does not exist or more than one is named, and stops before any
planning if routing picks a different item. The line under the options gives
such an example only when an option is a supported repository change, never
for an evaluation, evidence to collect, a clarification or a discussion. A question that explicitly
asks only for an explanation, such as "Analysis only" or "don't change
anything", offers no Implement button at all. Details also lists what stays
open with its kind, the suggested verification, and which specialist
guidance was used, for example "Methodology review · selected automatically".

With a model connection set up for it, **Attach PNG** is an icon beside the gear: one
PNG screenshot of at most 5 MiB and 16,000,000 pixels, sent with a new request
for read-only feedback. Attaching shows the chosen file's name and a **Remove
screenshot** button. While the control is open the message box works only once
RockFlow holds a valid PNG, so a file that is not one, or an upload that did
not arrive, can never send the text alone; the reason is shown instead. The
same holds when the connection stops accepting screenshots while one is
attached: the message box stays blocked, with the reason, until you remove the
screenshot yourself. A screenshot stays with the project and conversation it
was attached in. Leaving for another project or conversation removes it and
says so, so it never reaches another project's runner. **New chat** does the
same, also from a draft that was never sent. Remove, sending, and leaving each
release the uploaded file and its name from the dashboard server.

The answer may rest on the screenshot without reading the repository, and
treats it as visual evidence, never as source: it offers no Implement button,
and a later "Implement option N" against it is refused. Nor does a message
that follows it start a change, whatever it says: "Go ahead with that" names
no change of its own, and RockFlow does not let routing guess one from
screenshot feedback. The same check is made again before a saved request is
continued, retried or resumed, so a change recorded after screenshot feedback
is stopped too, before anything is planned or written. To change something,
start a new chat and describe the change in full, and RockFlow checks it
against the source. You can still ask about the answer. RockFlow sends the
image with that one request and does not keep it, its name or its path: a
request that stopped, or asked a question, is sent again with the screenshot
attached. A connection accepts screenshots only when its model options set
`"png_attachments": true`; see
[PNG screenshot](SUBPROCESS_RUNNER.md#png-screenshot).

An assumption is not evidence for a change. A guided analysis, such as a
methodology review, records for each finding whether it was observed, inferred
or assumed, and which findings each option rests on. RockFlow decides from that
record alone: an option is a candidate for a change only when it rests on at
least one observed or inferred finding, however it is worded. When every
finding of an assessment is an assumption, RockFlow refuses to build a
candidate from it and says why, whichever way it is asked: a button, a typed
message or `change --from-analysis`. For an older or unguided assessment, which
records no such structure, a finding is an assumption when it is labelled as
one, and an option is refused if it is worded as resting on one, or cites only
such findings.
The assessment stays in the conversation, so you can ask what evidence would
support it, or describe the change you want directly. A change you describe
directly then starts on its own: an assessment made only of assumptions is
not attached to it as prior analysis.

### Let RockFlow update itself

[SELF_UPDATE.md](SELF_UPDATE.md) installs RockFlow as one release, with one launcher and one import command.
Accepting a change to its own repository moves only the branch. Replacing the
installed release is a separate step that you review and confirm.

### Other ways to start the dashboard

The module launcher (`python -m rockflow.dashboard`) passes the theme as
Streamlit flags. For a host that starts Streamlit itself, use either entry point
below. Both need the RockFlow checkout on Python's import path. An editable
install makes it importable from any directory. Set `ROCKFLOW_DASHBOARD_HOME`
in the Streamlit process when using a home other than the default.

| Entry point | Start it |
| --- | --- |
| Streamlit script | From the checkout root, run `streamlit run rockflow/dashboard/app.py`. Without an editable install, put the checkout root on `PYTHONPATH`. |
| Notebook Preview App | Run `python -m rockflow.dashboard --write-notebook DIR`. Open the generated `rockflow_dashboard.local.ipynb` in that directory and start Preview App. |

A direct Streamlit launch or Preview App reads `.streamlit/config.toml` from
the **server's working directory**. The checkout already has the generated theme
config. `--write-notebook` writes it beside the notebook copy. If the server
starts elsewhere, generate the theme in its working directory:

```sh
python -m rockflow.dashboard --write-config /directory/the/server/starts/in
```

`--write-config` refuses to overwrite a file it did not generate and never
writes `~/.streamlit/config.toml`. A server without the theme config uses
Streamlit's default colors and fonts.

The tracked `rockflow_dashboard.ipynb` and the generated copy both import
`main` from `rockflow.dashboard.app` and call it. Use the copy to keep notebook
outputs and execution metadata out of the tracked file. Generating the copy
again preserves it, including the platform's saved metadata. Git ignores
`*.local.ipynb` when you generate the copy inside the checkout.

The dashboard keeps its files in `~/.rockflow/dashboard`, or in the directory
named by `--home` or `ROCKFLOW_DASHBOARD_HOME`. List trusted project configs in
`projects.json` there. A relative `config` path is relative to that directory.

```json
{"projects": [{"id": "pantry-planner", "config": "/trusted/configs/pantry.json", "name": "Pantry planner"}]}
```

A model of the list can review every change that another one makes: choose it under
Reviewer in Settings (`"reviewer": "Birch"` in `models.json`). Without one, the model that
makes the change also reviews it, in a separate call. The run records which model reviewed.

The optional `models.json` lists the models the composer offers. Settings
writes it; it can also be edited by hand. These names and identifiers are
fictional. `deployment` holds the model identifier the model connection
expects, whatever form that takes.

```json
{
  "models": [
    {"name": "Birch", "api_type": "messages", "deployment": "birch-std-r4"},
    {"name": "Birch Mini", "api_type": "responses", "deployment": "birch-mini-r3",
     "max_output_tokens": 16000, "timeout": 300}
  ],
  "automatic": {"questions": "Birch Mini", "changes": "Birch"},
  "default": "Automatic"
}
```

`Automatic` uses the `questions` model to investigate and answer and the
`changes` model to implement, as intake routes the message. Without
`automatic`, it uses the project adapter's own models, as the CLI does. A named
model answers every role of the task, including the independent review, which
is still a separate fresh request. Its optional `max_output_tokens` and
`timeout` replace the model connection's configured values for tasks that use
that model; without them the configured values apply as before. A task keeps its model through answers and
Continue, and the task header shows the model it used. A named model needs an
adapter with `for_model()`, such as the subprocess adapter. The list has no
credential fields. Authentication stays with the adapter and its environment.

For a fix that needs behavioral proof, RockFlow records each named test's
original and candidate outcomes. A project using mandatory visible unittest discovery
with the local runner can verify explicit standalone string examples directly. For example,
`Fix copper.parse("  Lime  ") to return "lime" and indigo.parse("  Plum  ") to return "plum".`
If intake asks which project contains the calls, choose **Use these exact examples in this project** to keep the displayed inputs and expected returns. A typed answer keeps them only when it restates exactly the same examples and nothing else, for example the direct `self.assertEqual` lines.
RockFlow can reuse a failing direct assertion or propose separate tests. After approval of the
exact candidate, its comparison measures the actual arguments, returns and equality operands.
Accept shows the original and corrected values for every example when the independent review passes.
This path covers self-contained string transformations and direct literal equality. A task that
stops because it needs a project-owned fixture offers **Set up regression testing** there; ordinary changes do not need it. [Supported checks and limits](INTEGRATION.md#observing-explicit-string-examples).

A chat message never accepts a candidate. Accepting opens a confirmation that
shows the target branch, the exact commit, tests, review, proof, caveats and
current eligibility. Expand the diff to see the complete change from the
displayed destination head to the candidate. A changed preview requires a
fresh confirmation. The engine revalidates and fast-forwards, and the run
records the acceptance. Details preserves that event and reports whether Git
can still find the candidate in the destination branch’s history. A
candidate's HTML files are shown in a sandboxed frame after scripts, embedded
content, links and external URLs are removed, under a policy that blocks
network access.

One task runs at a time per dashboard process. Notes and history are
read-only.

### Undo an accepted change

An accepted change has **Undo this change**. It shows which files go back and asks once. The project's folder and its
target branch then hold exactly what they held before that change. History is not rewritten: undoing is a new commit on
top. It is refused, with the reason, when newer changes are on top (undo the newest first), when the folder has changes
that are not committed, and for RockFlow's own source, where taking something out is an ordinary checked change.
Nothing is pushed, and data your program wrote meanwhile stays as it is.

A plan that touches six or more files, or a page and the code behind it in four or more, says in one sentence that
smaller requests are easier to check and to undo. It is a suggestion, not a stop. After the tries on one problem are used
up, RockFlow says what kept failing and names the simplest next step.

### Settings

The gear at the end of the top bar opens Settings over the
page; **Close** returns to the same page, conversation and model choice. Settings has four sections:

- **Appearance**: RockFlow (the default), Light, Dark, Grey and Red background,
  and an accent color. A choice applies at once and is kept in
  `appearance.json` in the dashboard home. Streamlit's own configuration is not
  changed: the presets are CSS over the native theme, so a few native details
  stay in Streamlit's colors (see VERIFICATION.md).
- **Projects**: the registered projects with their repository, base branch and
  checks. **Add project** asks for the repository, a name, the base branch, the
  read and write scope and the regression checks (reuse another project's,
  detect them from the repository, or enter a test command), then shows exactly
  what will be saved before anything is written. Registration uses the same
  validation as `rockflow register`, reports every problem at once, writes the
  configuration to `projects/` in the dashboard home and never changes the
  repository. **Edit** changes the name, base branch or checks after a preview
  of each change and its effect on existing conversations. **Unregister**
  removes a project from the list only; its repository, configuration, run
  records, conversations, notes and task branches stay, and **Register again**
  brings it back with its history.
- **Models**: the models the composer offers, each with a display name, the
  model identifier its model connection expects, and an API type chosen from
  those the connection declares. **Test** sends one small request through the
  selected project's connection and reports what came back. **Set default**,
  **Configure** (which models Automatic uses for questions and for changes),
  **Edit** and **Remove** are there too. An optional **Advanced** part sets an
  output capacity, timeout or context window for one model.
- **Maintenance**: **Run health check** looks at every registered project and at
  this installation: registration, repository, branch, working tree, remote,
  upstream, regression checks, test discovery, dependencies, UI check, release
  and browser. It only reads. It repairs nothing, runs no check, calls no model
  and uses no network, so it says "not run" where only a run would tell. The
  download holds fixed words and counts, without names, paths or branches. The
  same in a terminal: `python -m rockflow.maintenance [--share] [--json]`.

A project keeps its identity, notes and conversations when its settings change.
A conversation continues only while the project's execution settings are the
ones it was recorded under. After a change to the base branch, checks, scope or
another execution setting it stays readable, says which setting changed, and a
new conversation continues the work. A task keeps the model and model settings
it started with, even after that model is edited or removed in Settings.

Project and model changes wait while any task runs, so a running task keeps the
settings it started with. Every change keeps the previous file in `backups/` in
the dashboard home (the newest 20 per file) and replaces the file atomically.
A list with a mistake in it is reported, never rewritten.

### Two projects at the same time

A task in one project no longer keeps the next one waiting: open another project
and send. Each keeps its own chat, candidate, checks, log and approvals. Two
chats of one project, or two registrations of one repository, still take turns,
because their changes could collide. A third project waits in line and starts by
itself. A line under the top bar says what runs elsewhere.

Tasks share two places for model requests and one for checks, so two suites do
not push each other past their time limits. A task that waits for one says so,
and holds none while it waits for you. The owner can change this in
`capacity.json` in the dashboard home:

```json
{"projects": 2, "model_requests": 2, "checks": 1, "requests_per_minute": 30, "tokens_per_minute": 200000}
```

`projects` is 1 or 2. The two limits a minute are off unless stated: RockFlow
does not guess a provider's limits. They pace RockFlow's requests, model tests
included, and are no guarantee that a provider's own quota is kept: a request's
size is an estimate until it is answered, and one larger than the limit is sent
alone. Tokens a minute are counted as the runner
reports them, or estimated from the request's size. Only this RockFlow process is
counted. A task in a terminal or a second dashboard has places of its own.
`"per_model": {"Birch": {"requests_per_minute": 10}}` states either limit for one
model of Settings alone. It also holds for another name of the same model
identifier on the same connection.

When the provider reports a rate limit and says how long to wait, RockFlow waits
that long inside the run and sends only that request again, if the wait is at
most `automatic_wait_seconds` (60 unless stated, 0 to 300). Stop still works, no
place is held meanwhile, and other tasks on the same model connection wait too,
also under another name for the same model. Two connections that share one
account can say so with [`limit_group`](SUBPROCESS_RUNNER.md#configure-the-portable-adapter).
Each such try counts against `temporary_retries`. A longer wait, or a rate limit
without a stated one, stops the run with its work kept and names the time.

## Run against a project

For a source-grounded assessment, use `analyze`. It records findings,
recommendations, tradeoffs, unanswered questions, the source revision, and
inspected paths without creating a task checkout or changing application files.
The result is a model assessment based on source inspection.

```sh
python -m rockflow --config project.json analyze "Assess how to clarify blockers for reviewers"
python -m rockflow --config project.json status ANALYSIS_RUN_ID
python -m rockflow --config project.json change "Implement the recommended change" --from-analysis ANALYSIS_RUN_ID
```

The follow-up supplies the recorded assessment and its source provenance to
the change workflow. For an analysis from another configured project, add
`--from-config /path/to/source-project.json` alongside `--from-analysis`.
The target config remains the selected project. The target planner must
reinspect and verify applicability of prior findings. Explicitly referencing
an analysis starts a new change request and leaves the assessment available
for human review. Use `resume RUN_ID --answer "your answer"` when an analysis
needs a product decision.

Analysis reads scoped Git text at a pinned revision and any explicitly allowed local references. It
does not execute ad hoc data queries, import spreadsheets, render previews,
or verify historical business hypotheses. Those capabilities require approved
host data and execution integrations and their own validation. A host can
supply the resulting evidence through an approved, bounded interface.
Source citations identify inspected files, while model claims and their
interpretation still need human review.

**Follow-ups.** After an analysis, a later message in the same conversation and
project can build on it: "Challenge finding 3", "Would option 1 break last
year's comparison?", "Turn Experiment 1 into a concrete evaluation plan", or a
plain question about what it said. The follow-up is a new read-only analysis.
It receives a bounded copy of the earlier answer: its numbered findings with
their qualifications and cited files, its options, tradeoffs, open questions
and suggested verification. The copy is at most 12,000 bytes. An item that
does not fit is left out whole and named, never shortened. The follow-up
still reads the current source and cites only what it reads now. Nothing else
of the conversation is carried, and notes are unchanged.

When the number you name is not in the earlier analysis, or is in two recent
ones, RockFlow asks which you mean before any analysis runs, and never picks
one. Saying "the review's option 1" or "option 1 of the latest answer"
settles it up front. The phrase has to be attached to the item like that: the
same words elsewhere in a question ("how the last review cycle works") are
part of the question, not a choice. "The review" means the earlier analysis,
and only when its request alone asked for a review. One follow-up can point at
up to 12 items, and a range names every item in it: "findings 2 through 4" (or
"2-4") is findings 2, 3 and 4. Findings are shown numbered, with the numbers a
follow-up uses. "The assumption about the unit" is matched against what this
conversation's recent analyses of the project state as assumptions: one that
states it is used even when it is not the latest answer, and when two do,
RockFlow asks which. An answer to one of these questions settles that message
only and is not kept as a project decision. Neither is an answer to any other
clarifying question: project notes keep only what you write in them as
decisions (notes saved by an earlier version may hold clarification answers as
decisions; review and remove those), and keep an analysis finding as a hypothesis with its qualification
and with assumptions named as such.

If the source changed since the earlier analysis, `talk` says so and lists the
cited files that changed, and the follow-up must read those files again before
it answers about a finding that cites them. A cited file that the engine can no
longer deliver (too large, or no longer text) is recorded as "could not be read
again". A cited read-only input outside the commit cannot be compared at all,
so it is never reported as unchanged and must be read again as well.

**Specialist guidance.** An analysis can carry a short guidance text that the
engine owns. There are three:

- `methodology-review`: is a method sound, what are its weaknesses and which
  experiments would test an alternative.
- `rethink-a-workflow`: how could people do a piece of work differently. Tell
  it in the chat how the work goes today. For example: "Setting up a new shop
  takes us weeks, with three handovers. How could we do this differently?"
- `rethink-a-report`: what should a report, dashboard or regular update be.
  For example: "Nobody acts on our weekly report. What should it be instead?"

The last two offer three options that differ in kind: a small fix, a redesign,
and dropping the step or the report. Each comes with its price and, for the
recommended one, a small trial. What you say about your work is used as your
account. It is not evidence for a change to the code: that still needs files
that were read. A text is chosen the same way wherever an analysis starts:

- You can ask for it or decline it in your own words. "Review this as a
  measurement problem" or "focus on methodology" selects it. "Use ordinary
  analysis, not a specialist review", "no methodology review, please" and "I
  don't want a methodology review" select none, and that is final: neither
  the word "methodology" in the message nor the model can bring it back. The
  two others go by name: "use rethink-a-report", "no rethink-a-report, please".
  Declining one declines all, unless you ask for another by name.
- Otherwise the model that routes messages names the text that fits, or none.
  A message that starts with "Analysis only." is fixed as a read-only analysis
  first. One small call then asks only which text fits, and nothing else in
  its reply is read. It is a single call and is never repeated.
  `python -m rockflow analyze` does the same.
- If that reply names nothing at all, or the call fails, a text applies when
  the request contains its own words: "methodology" or another word from that
  stem, or "rethink", "reimagine" or "reinvent" with a workflow, process, report
  or dashboard. If the provider reports a rate limit on that call, the analysis
  stops like any rate-limited call, with nothing chosen yet, and
  `talk continue` asks again.

The text is added to the analysis instructions for that one run. The
methodology text asks for findings labelled Observed, Inferred or Assumed and
for proposed experiments, which appear among the open questions as
"Experiment N:". Each text also says what evidence it expects and what to
report when that is missing. The reply format,
the source citations and the limits above are unchanged, and nothing is
executed. A finding labelled Assumed still cites a file, but the file is where
the assumption is relied on, not evidence for it. `talk` prints the text's
name, its revision and what chose it, and the dashboard shows the name in the
answer details. The run record keeps the name, revision, role and source under
`guidance_selection`, and the exact words are saved beside it. An answered
question or `talk continue` therefore goes on with the words the run started
with, even after an upgrade changes the text.

Start RockFlow from the repository root. Keep configuration and run storage
in trusted locations, with the storage outside the target Git checkout. Paths
in the JSON are relative to that JSON file. The trusted adapter module must be
importable using the Python environment that starts RockFlow. Set the normal
Git committer identity for the intended repository.

```json
{
  "repo": "./app",
  "storage": "./app-workflow-runs",
  "base": "main",
  "read": ["*"],
  "write": ["src/*.py", "tests/*.py"],
  "adapter": "rockflow.model:CodexModel",
  "checks": [
    {
      "name": "unit",
      "kind": "behavioral",
      "argv": ["{python}", "-m", "unittest", "discover", "-s", "tests"],
      "timeout": 120
    }
  ]
}
```

Use an approved host SDK adapter for host source. The bridge in the config above
uses the local Codex CLI's existing setup. The optional `model_options` object
is passed directly to the adapter factory. Use the host's existing auth and
secret store.

```sh
python -m rockflow --config project.json change "Require username when saving."
python -m rockflow --config project.json weekly
python -m rockflow --config project.json status RUN_ID
python -m rockflow --config project.json resume RUN_ID --answer "Reject whitespace-only input."
python -m rockflow --config project.json retry RUN_ID
```

### Check the test command before relying on it

`python -m rockflow --config project.json check` runs the configured checks once
on the base branch. It changes nothing in the project and calls no model. Each
check is named for what it showed: passed, no tests collected, every test
skipped, a failed import, a failure, a timeout, output that was cut short, tests
that could not all be identified, or an exit without any test report. Only a
mandatory `unittest` discovery that accounts for every test can support a claim
about the whole suite, and test files no test ran from are listed. The command
exits `0` only when every check passed. In Settings, `Run the checks once` does
the same before a project or a changed command is saved.

A suite that takes minutes can be run in parallel, limited to the tests that
verify a small area, and spared a repeated run of an unchanged original. These
are the project owner's settings, never the model's, and without them every
change runs the whole suite: see
[How much of a suite runs](INTEGRATION.md#how-much-of-a-suite-runs-and-for-how-long).
`check --collect-only [FILE ...]` lists the tests without running any and says
how much of the suite a change of those files would run.

`register` and the Settings preview also say where discovery starts and which
tracked test files it reaches. That is read from the files and proves nothing by
itself. `unittest` does not enter a directory without an `__init__.py`, so
`discover -s .` can collect nothing where `discover -s tests` works. A request
stops before any model call when its check collects no tests although another
start directory or file pattern really does. A project without any goes on to its first tests,
and the result says that they show nothing about earlier behavior.

### Get a candidate back

Every candidate is kept apart from its checkout, as a commit under
`refs/rockflow/candidates/` in the project's repository and as a complete patch
beside its run record. RockFlow never deletes either by itself.

```sh
python -m rockflow --config project.json candidate list
python -m rockflow --config project.json candidate show RUN_ID
python -m rockflow --config project.json candidate export RUN_ID --output change.patch
python -m rockflow --config project.json candidate revalidate RUN_ID
```

`show` separates the source from what was said about it: which check results,
review and approvals still count and why not, and whether the change still
applies to the target branch. `export` works under any later settings. It always writes the patch from the
exact recorded files. A kept patch that rebuilds anything else is refused.
`revalidate` starts a new run with the same source under the current settings
and target. The checks, the independent review and every approval are made again,
and nothing is accepted by it. It refuses while the reviewer's question about the
candidate can still be answered, and when the candidate was planned from files
the current settings no longer let a model read. In a conversation, say `revalidate`; the
dashboard offers `Revalidate using current settings` and `Export patch`.

For a run in `finalizing`, use `resume RUN_ID` without an answer. It checks the
task ref and completes a pending update when safe. For an interrupted or blocked
run, `retry` starts a fresh task branch from its pinned base. The earlier checkout
and records stay available. For routine inspection, open the location printed by
the CLI. The run directory contains these files.

| File | Contents |
| --- | --- |
| `run.json` | Current state, plan, answers, per-attempt command results, review, and branch or blocker |
| `events.jsonl` | Timestamped Git calls, source paths, candidate edits, model roles, checks, and state transitions |
| `candidate.diff` | Most recent candidate diff as shown for review, where available |
| `candidate.patch`, `candidate.json` | The complete candidate for `git apply`, and what it is: base, tree, paths, digest and the settings it was made under. No result, review or approval |

Exit `0` indicates a completed CLI operation. Change commands return `2` for
clarification, blocked, interrupted, or pending finalization. Weekly returns
`2` if the review stopped, a routed repair needs attention, or findings were
deferred by the cap. Setup and argument errors return a nonzero code. A ready
run reports its verification as `behavioral`, `static_only`, or `no_checks`.
Each check's scope and actual output remain in the record. An already-satisfied
request can end as `no_change` with `not_run` verification.

## Configure weekly review

Weekly examines the pinned base ref's first-parent history for the last
`lookback_days` (default seven, up to 1,000 commits). It reviews in-scope paths
from the resulting Git range and runs configured reproductions when their
`weekly_paths` intersect that range. It routes a finding when two fresh
snapshots yield the same configured exit code and exact evidence line and the
weekly reviewer links them to a changed path. The repair must make the
reproduction pass without the original marker.

Each weekly reproduction is host-owned. Put its harness outside the editable
repo or include all repo-owned harness and setup paths in `protected_paths`.
Reserve the marker and exit code combination for the intended behavior failure.
Keep setup, timeout, import, and infrastructure failures distinguishable. For
example, a fictional config entry might look like this.

```json
{
  "name": "empty-username",
  "kind": "behavioral",
  "argv": ["{python}", "/approved/harnesses/check_save.py"],
  "always": false,
  "weekly_paths": ["src/save.py"],
  "failure_line": "MISSING_USERNAME_WAS_PERSISTED",
  "failure_code": 1
}
```

Set `always` to `false` for checks that should run only when selected by the
plan or forced by an observed finding. The remaining checks run by default.
Scopes use case-sensitive shell-style glob matching on slash-separated Git
paths. `*` can span directory separators. Hidden paths and common key or
credential filenames are excluded from model reads and writes.

The default `max_weekly_repairs` is two. The same base revision and configuration
reuse a weekly report and its task IDs. A new base revision gets its own review.
Use the environment's scheduler to invoke `weekly` with the config and Python
paths. Refresh remote-tracking refs through the environment's usual workflow
before invoking it if your configured base uses one. Scheduling is an
integration surface in this package.

## Execution boundaries

The model can request bounded tracked-file reads, literal searches, path
filters, and edits constrained by the plan and the project write scope. It
selects check IDs from the approved catalog. The Git adapter creates a worktree
and advances only the task ref. Git and check evidence is local. Publishing and
merging remain with the host's Git workflow.

Local checks run from fresh exports of the pinned Git tree with temporary home
and scratch directories, an environment allowlist, and a timeout. The runner
detects tracked-file changes that persist at exit. It is intended for trusted
repositories and operator-approved executable commands. The process still
inherits the account's filesystem and network access. Supply a sandboxed
runner in the host environment when the checked code needs stronger containment.

See [INTEGRATION.md](INTEGRATION.md) for the adapter contract.

## Explore and verify larger changes

Give `change` an application objective and explicit project scopes and
checks. Inspection supports bounded read, search, and path pages. Use
`next_start` and `next_column` for an excerpt, `next_path_offset` for path
filters, and `continuation` for deferred request items. Repeated pages are
detected before Git runs. When check or review feedback exposes an essential
missing dependency, one fresh planning call sequence can revise the approved
paths while retaining staged files, configured scope, and selected checks.

The optional `budgets` object in the project JSON supports:

| Field | Default | Accepted range |
| --- | ---: | --- |
| `calls_per_role` | 16 | 2–30 per role invocation |
| `inspections_per_role` | 12 | 1–24 per role invocation |
| `invalid_responses` | 2 | 1–5 consecutive invalid replies |
| `calls_per_run` | 96 | 2–256 total model calls for the run |
| `context_bytes` | 300,000 | 4,096–2,000,000 serialized payload bytes. More than 340,000 is used only for a model whose context window is stated |
| `temporary_retries` | 1 | 0–2 per role invocation, shared by temporary provider failures and Git timeouts during inspection. A model call stopped at RockFlow's own deadline is never retried |

Older inspection observations are dropped first under context pressure, and
the excerpts left out are named to the model as
far as there is room, and always counted. An excerpt read again in full is
sent once.
The actual candidate diff is kept for review. Use narrower inspection pages
or a smaller task if required evidence exceeds the configured context.
Rate limits are reported for operator retry according to provider guidance.

For `unittest` behavioral checks, the run record includes measured counts
and blocks verification for zero tests, an all-skipped or expected-failure
suite, or a missing summary from a direct `unittest` command. Other trusted
behavioral check commands provide configured exit-status evidence, with an
unknown test count unless a recognized summary is present. Protect baseline
regressions with `protected_paths`. Review the relevance of new assertions
against the request and actual code diff. To let a change revise an existing test
whose expectation it changes, name that test in the check's `project_tests`
(`register --project-test PATTERN`); see
[INTEGRATION.md](INTEGRATION.md#letting-a-change-revise-the-projects-own-tests).

Run the portable subprocess smoke test with `./offline_smoke.sh --check` and
`./offline_smoke.sh`. The smoke test prints the generated CLI config location
and records its run under a fresh disposable directory. See
[SUBPROCESS_RUNNER.md](SUBPROCESS_RUNNER.md) for the runner mapping and
live validation template.

For a substantial fictional application change, use the
[Parcel Dispatch challenge](example/reliability/README.md) and the commands
in [SUBPROCESS_RUNNER.md](SUBPROCESS_RUNNER.md).
