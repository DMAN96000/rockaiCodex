# offline_smoke.sh

- File lines: 5
- File SHA-256: 49a183da7c70ef4eeea38358162a2c58333004e4b36ef5cbf74a04bf5b456534
- File part: 1 of 1
- Source lines: 1–5
- Part SHA-256: 49a183da7c70ef4eeea38358162a2c58333004e4b36ef5cbf74a04bf5b456534

Copy only the contents of the code block. Preserve its closing newline.

```
#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
cd -- "$(dirname -- "$0")"
exec "${ROCKFLOW_PYTHON:-python3}" -m scripts.smoke offline "$@"
```
