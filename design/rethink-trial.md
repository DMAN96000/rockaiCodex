# Trial of `rethink-a-workflow` and `rethink-a-report`

The owner asked for RockFlow to be creative enough to reimagine how work is done, mostly workflows and reporting. The texts
RockFlow had explain or judge what exists. These two look for something else.

**What the user tells in the chat.** An answer may build on it and calls it the user's account. It is not a finding: a finding
still cites a file that was read, and a change to the code still needs one that is not an assumption. The engine cannot tell
when a model calls the account an observation and cites a file it did read: there the text and the later review have to hold,
as for any analysis. No rule of the engine changed for this. RockFlow
still reads at least one file before it answers, also when the project's files say nothing about the work.

**How it was tried.** Twelve invented cases from one invented tool library, half about workflows and half about reports. Each
was answered through RockFlow's own analysis (`Engine.analyze`, its prompts, its checks), with the text and without. The
model was played by agents: one stronger, one weaker. Two judges read each pair without knowing what differed or which was
which, and scored it as a busy person who does not program. Every judge verdict counts below.

| Round | Text | Model | With the text better | Tie | Without better |
| --- | --- | --- | --- | --- | --- |
| 1: four cases, twice | first draft | stronger | 16 | 0 | 0 |
| 1 | first draft | weaker | 14 | 2 | 0 |
| 2: four new cases | second draft | stronger | 3 | 1 | 4 |
| 2 | second draft | weaker | 8 | 0 | 0 |
| 3: four new cases, twice | as shipped | stronger | 16 | 0 | 0 |
| 3 | as shipped | weaker | 16 | 0 | 0 |

Round 2 is why the texts changed: the answers were long, put the boldest idea last and left blanks where an example belonged.
The shipped texts ask for the idea first, half the words and one filled-in example that is called invented. Round 3 used
cases nobody had tuned them on.

Average scores in round 3, one to five, both judges, with the text and without:

| Model | Options differ in kind | Usable next week | Honest about what is known | Clear |
| --- | --- | --- | --- | --- |
| stronger | 4.8 / 2.2 | 4.9 / 3.8 | 4.4 / 4.0 | 4.0 / 3.2 |
| weaker | 3.8 / 2.1 | 3.8 / 2.2 | 3.6 / 3.1 | 3.1 / 1.8 |

In the first two rounds some scores were lower with the text. The weaker model was less honest with it (2.8 / 3.1 and 2.9 / 3.3)
and the stronger one less clear in round 1 (2.9 / 3.9). Round 3 turned both around, with other cases.

**Choosing the text.** With RockFlow's routing instructions, both models chose as intended for 32 messages out of 32, in two
sets of 16. The first set repeated some of the examples in the instructions. The second was new and had change requests that
come close, such as "The dashboard should stop showing closed shops": they stayed changes. Each set was given in one list, not
one call for each message. One line of the instructions became stricter between the sets.

**Limits.** Agents stood in for the models: no private runner or Studio took part. The judges were models too. One agent
answered the four cases of a run after each other, so they are not fully independent. The titles "Small fix", "Redesign" and
"Drop it" appear only in answers with a text, so a judge could tell the two styles apart, though not which was wanted. The
weaker model still runs dense and now and then states a guess as fact. Whether an idea works for real people was not tested.
