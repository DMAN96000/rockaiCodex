# rockflow/git.py

- File lines: 369
- File SHA-256: 4542628551890935ec852375548fbe5c8b69a587b0e103e5c26dae9dbcaa128d
- File part: 3 of 3
- Source lines: 365–369
- Part SHA-256: 012ce51ef498423f28b79dcad561d27f080170cc6909c708bcd57b4852b5d5a1

Copy only the contents of the code block. Preserve its closing newline.

```
            reply["matches"][query] = found
        for pattern in filters:
            reply["paths"][pattern] = [name for name in self.collection if matches(name, (pattern,))][:100]
        self.record.note("inspection", files=sorted(self.seen), requests=request)
        return reply
```
