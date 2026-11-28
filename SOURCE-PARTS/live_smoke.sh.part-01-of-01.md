# live_smoke.sh

- File lines: 6
- File SHA-256: ef3022f359ce1ca249f8e6eaacf54f6f57d923964b312e2f05084ea8da98cb8d
- File part: 1 of 1
- Source lines: 1–6
- Part SHA-256: ef3022f359ce1ca249f8e6eaacf54f6f57d923964b312e2f05084ea8da98cb8d

Copy only the contents of the code block. Preserve its closing newline.

```
#!/usr/bin/env bash
# Work-side template. Supply approved runner options and both worktrees.
set -eu
export PYTHONDONTWRITEBYTECODE=1
cd -- "$(dirname -- "$0")"
exec "${ROCKFLOW_PYTHON:-python3}" -m scripts.smoke live "$@"
```
