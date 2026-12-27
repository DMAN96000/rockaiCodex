# Four guidance texts: chosen well, no better answers

**Not a candidate and not in the combined branch.** `find-the-cause`, `plan-a-feature`, `usefulness-review` and `explain-it` work in
`rockflow/guidance.py`, but a small trial did not show that they improve an answer.

- **Choosing:** 20 everyday messages about a fictional garden app. A live model picked the fitting text for 10 and none for the 10 quick
  questions, all as intended.
- **Answers:** 8 questions, 2 a text, each answered by the same model with and without the text. A fresh judge compared the pairs without
  knowing which was which. All 16 answers were correct. Every margin was slight.

| Text | Better with it | Better without it |
| --- | ---: | ---: |
| `find-the-cause` | 1 | 1 |
| `plan-a-feature` | 1 | 1 |
| `usefulness-review` | 0 | 2 |
| `explain-it` | 0 | 2 |

The answers with a text were longer in 7 of 8 cases. Every routing call also grows by about 1.6 KB.

**Limits:** one strong model in a chat harness and not through RockFlow, a very small app, one judge, one round. A weaker model or a large project could differ.
Repeat it there before adding any of them; `find-the-cause` and `plan-a-feature` are the ones worth repeating.
