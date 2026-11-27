# Gatekeeper register

The CLI `python gatekeeper.py REGISTER NAME USERNAME` adds an entry to a local JSON
register. A valid save prints `saved`. Names are optional and successful saves
preserve the input strings. An empty or whitespace-only username should print
`username required` and leave the register untouched. The initial implementation
deliberately lacks that username validation.

The exercise harness runs the actual CLI, checks the stored JSON, and uses a
temporary register. It is supplied separately from the editable sample checkout.
