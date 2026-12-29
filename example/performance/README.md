# Development performance

One command measures how much work RockFlow does to finish thirteen fixed development tasks:

```
python example/performance/benchmark.py --json after.json
python example/performance/benchmark.py --engine ../earlier-checkout --json before.json
python example/performance/benchmark.py --compare before.json after.json
```

| | Task | What makes the result correct |
| --- | --- | --- |
| B01 | Small change in one file | The accepted-to-be commit is loaded and its function called; the old test is kept; the branch did not move |
| B02 | The same change among 600 files, in a long module | Same |
| B03 | An investigation across eight modules, then a follow-up | Every finding, its sources and its stated limit are there both times |
| B04 | Two projects at the same time | Both as B01 |
| B05 | RockFlow is killed while it checks, then Continue | As B01, and the check really was interrupted |
| B06 | A page's banner made smaller | Chromium measures the page before and after. Needs Playwright and Chromium (`ROCKFLOW_BROWSER` names one) |
| B07 | A rate limit, a deadline, a cut-off reply, and an investigation larger than the context | Each stop is named and the work finishes |
| B08 | A small change where the original suite takes 40 seconds and the engineer 10 for a reply | As B01 |
| B09 | The same with a suite twice as long as its time limit, on one worker | As B01, after eight Continues at most |
| B10 | Two wrong attempts, then the right one, with a 40-second suite, on one worker | As B01 |
| B11 | A second change after the first was accepted, with a 40-second suite | Both as B01, and the second ran the whole suite on its own files |
| B12 | A chat that comes back to the question of its first answer after a follow-up | Every answer has its findings and their stated limits |
| B13 | Two long new files with three wrong places, corrected one failed run at a time | The commit's functions are called; the tests pass |

The engineer is a script, the same for both versions (`scenarios.py`). Like a model it remembers nothing between calls:
it asks for what the request in front of it lacks. So a difference between two versions comes from what they send and
ask, and a run is free, offline and repeatable. All projects are fictional.

## Reading a result

- A smaller number is an improvement only where the result is correct both times. `WRONG` makes the command exit 1. An
  unavailable browser is reported as such, never as a pass.
- Calls, bytes, pages and repeated source are the same in every run. Seconds depend on the machine: use `--repeat 3`, on
  an idle one. The model's own thinking time is not in them.
- B08 to B11 use tests that sleep, so they show what is run, how often and when, not how fast a machine is. `tests_run`
  counts a test each time it really ran, also in a check that did not complete, and never one answered from a kept result.
- `estimated_input_tokens` is bytes / 4. `reported_tokens` is only what the model's connection reported, one row per call,
  and "not reported" when it reported nothing. Neither is a bill.
- `corrections` lists each reply that had to be repaired: the role, the reason, and whether a part or all was asked for.
- `omitted_evidence` names files the engine told the model it left out. `compactions` and `released` count when earlier
  source was dropped to make room, by the engine or because the model said it was done with it.
- `--fixed-tests` also runs the agreed tests in `fixed_tests.json` by name, in the measured checkout. They show behavior,
  not performance.

## With a real model

```
python example/performance/benchmark.py --live my-model.json --only B01,B03 --json live.json
```

`my-model.json` stays outside the repository and names your own adapter, as a project's settings do:
`{"adapter": "module:factory", "model_options": {...}}`. Put its folder on `PYTHONPATH`. This sends the fictional projects
to that model and may cost money, so it happens only with this option. B05, B07, B10 and B13 stage their failures and stay scripted.
In B03 a real model may word its findings freely; it must cite both places the problem is in. Results of a real model
vary: repeat them, and compare versions with the same model only.
