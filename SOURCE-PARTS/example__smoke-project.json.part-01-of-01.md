# example/smoke-project.json

- File lines: 19
- File SHA-256: 3a1432c7e879891002d0c1fba381b512fcedb7fc62967bb1509dc8f71b1388ad
- File part: 1 of 1
- Source lines: 1–19
- Part SHA-256: 3a1432c7e879891002d0c1fba381b512fcedb7fc62967bb1509dc8f71b1388ad

Copy only the contents of the code block. Preserve its closing newline.

```
{
  "repo": "app",
  "storage": "runs",
  "base": "main",
  "read": ["arithmetic.py", "test_arithmetic.py"],
  "write": ["arithmetic.py"],
  "adapter": "rockflow.subprocess_adapter:SubprocessModel",
  "corrections": 2,
  "checks": [
    {
      "name": "regression",
      "kind": "behavioral",
      "argv": ["{python}", "-m", "unittest", "-v", "test_arithmetic"],
      "timeout": 30,
      "protected_paths": ["test_arithmetic.py"]
    }
  ],
  "model_options": {}
}
```
