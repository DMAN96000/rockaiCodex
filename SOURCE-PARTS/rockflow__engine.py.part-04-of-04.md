# rockflow/engine.py

- File lines: 487
- File SHA-256: eca725accb3d05242f4a989b2c50757800f4ca986bbaa154d5a44dc250468154
- File part: 4 of 4
- Source lines: 483–487
- Part SHA-256: 8a10fea79a638300e7bb4c52cf7908b08f4d9ddff9a688a103670b8b3fc79955

Copy only the contents of the code block. Preserve its closing newline.

```
            text(item["evidence"], "Reproduction link to behavior")
            if name in seen or name not in evidence or path not in evidence[name]["paths"]:
                raise Stop("Finding lacks a unique, matching repeated behavioral reproduction")
            seen.add(name)
        return value
```
