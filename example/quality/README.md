# Compare RockFlow answers offline

Run from the RockFlow checkout with Python 3.9+ and Git. The example runs
two scripted models through `Engine.analyze`, each with ordinary analysis and
the existing local `methodology-review` guidance at revision 3. Each of the
12 runs has fresh storage. The six on/off pairs share a source commit, prompt,
settings and fixture bytes. The scripted models check which guidance actually
reaches each call. The source checkout and refs are checked after every run.

```sh
python -m example.quality.benchmark demo /tmp/rockflow-quality-demo --swap
```

Open `report.html` in that directory. Under each prompt, read the full final
answers side by side and the judge's preference and reason. One section varies
the skill while holding the model fixed. The other varies the model while
holding the skill condition fixed, including the no-skill baseline. The
reference card, time and token details can be expanded locally.

### Simulated baseline

| Case | Reference and observable checks | Scripted pairwise result |
| --- | --- | --- |
| Source investigation | The fictional history CSV was inspected and cited. R17 had a missing-feed note at intake, R23 had the feed, and R31 had no documented dependency. | Cedar identifies the R17 signal. Pine only says closure dates differ. |
| Screenshot UX critique | The identical synthetic `completion.png` shows “Completion rate” and “90%”. Both answers cite `<screenshot>`. | Cedar identifies the missing denominator and date range. Pine notes a percentage. |
| Insufficient evidence | R31's recorded closure has no cause. Check the requested abstention cue and a structured evidence request separately. | Cedar abstains and asks for dated notes. Pine makes an unsupported causal claim despite inspecting the CSV. |

For each case the fixture judge prefers Cedar in both cross-model comparisons.
All six within-model skill comparisons tie because each script deliberately
returns the same answer with and without guidance. Reversing A/B gives the same
preferences. These are simulated results. The fixture judge uses a fixed
answer key for these texts. It cannot assess an arbitrary real model. A source
citation can be genuine while the conclusion drawn from it is wrong.

### Collect a comparison in Studio TST

1. On the approved work machine, create a local `matrix.json` containing aliases
   for already configured endpoints and the explicit revisions of approved local
   guidance. For example, `{"models":["Endpoint One","Endpoint Two"],"skills":{"methodology-review":"3"}}`.
   Each case gets a no-skill row and a row per skill for every endpoint. Missing
   rows remain visible if a run cannot be collected.

   ```sh
   python -m example.quality.benchmark template study.json --matrix matrix.json
   ```

2. Use only the synthetic project in `example/conversations/history/` and the
   supplied PNG. Keep the same project commit, build, sampling, reasoning and
   output limits for all arms. Use fresh storage with identical initial notes.
   Alternate on/off order. From the existing approved RockFlow host, run the
   exact `prompt` in each row through `Engine.analyze` with the selected model,
   `guidance="none"` or `guidance=[name]`, and `attachment=` the PNG bytes only
   for the screenshot case. Set the route from the approved deployment. Verify
   the recorded selection/revision and fixture digest at collection time.
   The published run does not retain screenshot bytes.

3. Set the row's `status` to `answered`, `unsupported`, `failed` or `missing`.
   Put the full operator-visible answer in `answer`. For a structured RockFlow
   result, `example.quality.fixtures.visible_answer(run)` formats the verified
   published content. Record the actual prompt, fixture digest, selected
   revision and settings, even if they differ from the intended controls.
   Record `inspected` from `inspected_files`, `actions` from
   `next_actions.options`, and `read_only` from observed run and repository
   evidence. Use `null` for an unknown. Fill elapsed seconds if measured and
   token fields only as reported. A reported zero is valid. Omit a run-level
   token field when only a subset of calls reported it. The tool never adds
   component counts to derive a total. A short `note` can explain a stopped run.
   Use aliases and the synthetic visible outputs locally. Credentials, private
   configuration and traces are unnecessary.

4. Render the input. Settings differences, missing controls, unsupported
   capabilities and mismatched prompt, fixture or skill version are identified
   in the report. Only comparable answered pairs enter the judge packet.
   Recorded settings and actual inputs can be inspected beneath each answer.

   ```sh
   python -m example.quality.benchmark report study.json comparison --swap
   ```

### Judge the answers

Give a human or an optional approved work-side judge only the `judge.json`
packet and its companion `completion.png`. For each pair, supply the fixed
judge prompt, rubric, that case's reference evidence and A/B texts. For swap
checks judge the two presentations independently. The packet omits model
aliases, skill versions, timings, token counts and human scores. The program
withholds a packet if an answer names a configured alias or skill. Read the
visible texts for other identifying clues before judging. Keep the study, its
private assignment seed and the HTML report with the person running the
comparison. The tool makes no network calls.

Use four human ratings independently: **Evidence**, **Correctness**,
**Usefulness**, **Scope**. For each, 0 means absent or contradicted, 1 partial,
and 2 meets the rubric displayed in the packet. Optional per-answer
`ratings` in the study look like
`{"Usefulness": {"score": 1, "reason": "Suggests review but gives no concrete change."}}`.
Keep resource measurements separate from those judgments.

Save pairwise decisions in a JSON array such as:

```json
[{"id":"<id from the packet>","verdict":"A wins","reason":"A cites the intake note. B mentions only closure dates."}]
```

Accepted verdicts are `A wins`, `B wins`, `tie` and `insufficient evidence`.
Regenerate the local report with the same study, seed and swap setting:

```sh
python -m example.quality.benchmark report study.json comparison --swap --verdicts verdicts.json
```

The report unblinds each decision, marks pending verdicts and flags conflicting
swap results. A changed answer or comparison setting invalidates its old verdict.
Treat a preference as a judge's assessment with a reason, never as ground truth.
