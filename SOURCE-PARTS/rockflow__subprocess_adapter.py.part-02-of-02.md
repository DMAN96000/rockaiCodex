# rockflow/subprocess_adapter.py

- File lines: 222
- File SHA-256: 60ee59939c6b3342297d3525f281b9efefe179bf5901b7b15dbfc0bdf1aa1579
- File part: 2 of 2
- Source lines: 167–222
- Part SHA-256: 1d0b05d164cdb24de39d4d387215f5258de888ddd8abc35f635deee9d39f3118

Copy only the contents of the code block. Preserve its closing newline.

```
                code = data.get(self.response_fields["status_code"])
                success = data.get(self.response_fields["success"]) is True
                if code in (429, "429") or (not success and (
                    (isinstance(error, str) and RATE_LIMIT.search(error)) or RATE_LIMIT.search(result.output)
                )):
                    fail("rate_limit", "Model runner reported a rate limit (429). Retry after the provider permits it.")
                if result.code != 0:
                    fail("process", f"Model runner exited with code {result.code}")
                if not success:
                    fail("runner_failure", "Model runner reported failure")
                if data.get(self.response_fields["complete"]) is not True:
                    fail("incomplete", "Model runner did not report complete output")
                reply = data.get(self.response_fields["text"])
                if not isinstance(reply, str) or not reply.strip():
                    fail("response", "Model runner returned empty or non-text output")
                if len(reply) > 200000:
                    fail("response_size", "Model output exceeds the RockFlow reply limit")
                fence = JSON_FENCE.fullmatch(reply)
                category = "ok"
                return fence[1] if fence else reply
        except (OSError, ValueError, RecursionError):
            fail(category, "Model runner request, process, or response could not be handled")
        finally:
            self.last_call = {
                "role": role if role in ROLES else "unknown", "model_label": model,
                "call_count": self.call_count, "elapsed_seconds": round(time.monotonic() - started, 3),
                "category": category,
            }

    def _response(self, path, fail):
        try:
            info = path.lstat()
        except FileNotFoundError:
            fail("response", "Model runner response file is missing")
        if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
            fail("response", "Model runner response file is empty or nonregular")
        if info.st_size > self.response_limit:
            fail("response_size", "Model runner response exceeds its configured byte limit")
        with path.open("rb") as stream:
            raw = stream.read(self.response_limit + 1)
        if len(raw) > self.response_limit:
            fail("response_size", "Model runner response exceeds its configured byte limit")
        try:
            # Reuse the duplicate-key rules without imposing the model text limit on the envelope.
            return json_object(raw.decode("utf-8"), max_chars=self.response_limit)
        except (Stop, UnicodeError):
            fail("response", "Model runner response file is malformed")

    def _failed_response(self, path):
        def reject(kind, message):
            raise Stop(message)

        try:
            return self._response(path, reject)
        except (Stop, OSError):
            return {}
```
