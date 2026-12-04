"""Fictional subprocess runner for adapter tests and the offline smoke test."""
import argparse
import json
import os
from pathlib import Path
import sys
import time


def smoke_reply(request, context):
    role = context["role"]
    evidence = context["context"]
    expected = "offline-reviewer" if role == "review" else "offline-implementer"
    assert request["model_label"] == expected
    assert f"Role: {role}" in request["prompt"]
    if role == "review":
        assert "+    return value * 2" in evidence["diff"]
        assert any(row["kind"] == "behavioral" and row["code"] == 0 for row in evidence["checks"])
        return {"verdict": "pass", "summary": "Scripted diff and behavioral evidence check", "findings": []}
    if not evidence["observations"]:
        return {"inspect": {"reads": [{"path": "arithmetic.py"}]}}
    assert "return value + 2" in evidence["observations"][0]["reads"][0]["text"]
    if role == "plan":
        return {
            "summary": "Return twice the value", "steps": ["Replace addition with multiplication"],
            "paths": ["arithmetic.py"], "checks": ["regression"],
        }
    assert role == "implement"
    return {
        "summary": "Double the input by multiplication",
        "edits": [{"path": "arithmetic.py", "old": "return value + 2", "new": "return value * 2"}],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", "--input-file", type=Path, required=True)
    parser.add_argument("--response", "--output-file", type=Path, required=True)
    args = parser.parse_args()
    request = json.loads(args.request.read_text(encoding="utf-8"))
    if "deployment" in request:
        request["model_label"] = request.pop("deployment")
    options = json.loads(Path(request["config_path"]).read_text(encoding="utf-8"))
    context_file = Path(request["main_file"])
    context = json.loads(context_file.read_text(encoding="utf-8"))
    if "record" in options:
        for path in (args.request, args.response, context_file, Path(request["config_path"])):
            assert path.is_absolute()
        if os.name == "posix":
            assert args.request.parent.stat().st_mode & 0o777 == 0o700
            assert all(path.stat().st_mode & 0o777 == 0o600 for path in (args.request, args.response, context_file))
        Path(options["record"]).write_text(json.dumps({
            "request": str(args.request), "response": str(args.response), "context_file": str(context_file),
            "label": request["model_label"], "context": context,
            **{k: request[k] for k in ("max_output_tokens", "api_type") if k in request},
        }), encoding="utf-8")
    mode = options["mode"]
    if "stderr" in options:
        print(options["stderr"], file=sys.stderr, flush=True)
    if mode == "needs_provider" and os.environ.get("PILOT_ENV") != "loaded":
        return 1
    if mode == "timeout":
        time.sleep(10)
    if mode == "missing":
        args.response.unlink()
        return 0
    if mode == "empty":
        return 0
    if mode == "malformed":
        args.response.write_text("{oops")
        return 0
    secret = os.environ.get("FAKE_RUNNER_SECRET", "private-fixture-value")
    if mode == "rate_without_response":
        print("HTTP 429", secret)
        return 0
    if mode == "process_failure":
        print(secret)
        return options.get("exit", 7)
    output = {"success": True, "complete": True, "text": '{"ok":true}'}
    if mode == "smoke":
        output["text"] = json.dumps(smoke_reply(request, context))
    elif mode == "incomplete":
        output.update(complete=False, text=secret)
    elif mode == "runner_failure":
        output.update(success=False, error=secret)
    elif mode == "rate":
        output.update(success=False, status_code=429, error=secret)
    elif mode == "rate_process":
        output.update(success=False, error="ProviderRateLimitError: " + secret)
    elif mode == "rate_qualified":
        output.update(success=False, error="sdk.errors.RateLimitError: " + secret)
    elif mode == "provider_meta":
        output.update(options["fields"])
    elif mode == "probe":  # A runner that serves only the identifiers it is configured for, as a private one would.
        if request["model_label"] not in options.get("serves", ()):
            output.update(success=False, error=f"model_not_found {secret}", text="")
        else:
            output.update(text=options.get("reply") or json.dumps({"reply": context["context"]["reply_with"]}),
                          finish_reason="stop", usage={"input_tokens": 41, "output_tokens": 9},
                          **options.get("fields", {}))
    elif mode == "fenced":
        output.update(text=" " + chr(96) * 3 + 'json\n{"ok":true}\n' + chr(96) * 3 + "\n")
    elif mode == "inline":
        output.update(text='answer: {"ok":true}')
    elif mode == "duplicate":
        output.update(text='{"ok":true,"ok":false}')
    elif mode == "wrong_types":
        output.update(success=1, complete=1)
    elif mode == "empty_text":
        output.update(text="  ")
    elif mode == "oversized":
        output.update(text="x" * 200001)
    if "response_text_key" in options:
        output[options["response_text_key"]] = output.pop("text")
    args.response.write_text(json.dumps(output), encoding="utf-8")
    return options.get("exit", 7 if mode in ("rate_process", "rate_qualified") else 0)


if __name__ == "__main__":
    sys.exit(main())
