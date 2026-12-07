# Initiatives board (fictional)

A team keeps a short list of what it is working on. `initiatives/board.py` holds the list and
`play()` runs a few steps and returns what the board then shows:

    play("add Kickoff; add Launch")            ->  "1 Kickoff | 2 Launch"
    play("add Kickoff; edit 1 Kickoff v2")     ->  what the board shows after an edit

The project has completed RockFlow's regression setup: `tests/test_examples.py` is the owner's
harness, and it reads literal examples from `examples.json` (`id`, `input`, `expected`).

The board ships with one defect a user would describe in a sentence: editing an initiative
leaves the old entry in place and adds the edited one as a new entry. Everything here is
synthetic and uses only the standard library.
