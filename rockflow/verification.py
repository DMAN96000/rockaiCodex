"""Compare identifiable unittest cases on two isolated Git trees."""
import ast
import copy
from fnmatch import fnmatch
from pathlib import PurePosixPath
import re

from .core import Stop, _last_unittest_summary, _python_module, matches


# A stable code for every proof outcome, beside its explanatory reason. Readers branch on the code,
# never on the wording. Codes annotate the evidence; they never change a status.
PROOF_REASON_CODES = {
    "fail_before_pass_after": "Changed tests failed on the original code and pass on the candidate.",
    "no_changed_tests": "No new or modified unittest methods.",
    "no_comparable_check": "No selected direct unittest discovery command with visible results.",
    "test_support_differs": "Changed test support files would differ between the two runs.",
    "comparison_unavailable": "The isolated comparison could not be built.",
    "incomplete_evidence": "Paired runs did not produce usable evidence.",
    "baseline_import_failure": "The original code could not import a changed test module.",
    "unattributed_errors": "Baseline errors could not be attributed to individual tests.",
    "baseline_errors": "Changed tests raised errors on the original code instead of failing an assertion.",
    "not_discovered": "No selected discovery runs the changed test modules.",
    "insufficient_behavioral_evidence": "No changed test failed on the original code and passed on the candidate.",
    "new_feature": "New behavior: the tests use code only the candidate defines, so no fail-before applies.",
    "new_feature_partly_unproven": "Some changed tests need new code; the others were not demonstrated.",
    "candidate_only_api": "The fix's tests depend on code only the candidate defines.",
    "behavior_preserving_refactor": "A behavior-preserving refactor is not expected to fail before.",
    "passes_on_both": "The changed tests also pass on the original code.",
    "characterization": "Characterization tests only: every added test passed on the original code and on the candidate.",
}


def test_module(path):
    name = PurePosixPath(path).name
    return name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


def bounded_parse(source):
    if len(source) > 300000:
        raise ValueError("Source exceeds the example inspection limit")
    module = ast.parse(source)
    check_ast_size(module)
    return module


def check_ast_size(node):
    pending = [(node, 0)]
    count = 0
    while pending:
        node, depth = pending.pop()
        count += 1
        if depth > 50 or count > 16000:
            raise ValueError("Source exceeds the example inspection limit")
        pending.extend((child, depth + 1) for child in ast.iter_child_nodes(node))


def methods(repo, tree, path):
    source = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=300001)
    if len(source) > 300000:
        raise ValueError("Test module too large")
    result = {}
    for cls in ast.parse(source).body:
        if isinstance(cls, ast.ClassDef):
            for fn in cls.body:
                if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn.name.startswith("test"):
                    check_ast_size(fn)
                    result[(cls.name, fn.name)] = ast.dump(fn)
    return result


def changed_cases(repo, base, tree, paths, checks=()):
    existing = repo.entries(base)
    cases = {}
    for path in paths:
        if not path.endswith(".py") or not (test_module(path) or "tests" in PurePosixPath(path).parts[:-1]
                or comparable_module(path, checks)):
            continue
        try:
            old = methods(repo, base, path) if path in existing else {}
            new = methods(repo, tree, path)
        except (SyntaxError, UnicodeError, ValueError, RecursionError):
            continue
        for (cls, name), body in new.items():
            if old.get((cls, name)) != body:
                cases[f"{path}::{cls}.{name}"] = (path, cls, name)
    return cases


_DESCRIPTION = re.compile(r"(\w+) \(([\w.]+)\)")
_STATUS = re.compile(r"ok|FAIL|ERROR|skipped(?: .*)?|expected failure|unexpected success")
# unittest lists every failing test and subtest after a 70-character separator.
_REPORT = re.compile(r"^={70}\r?\n(FAIL|ERROR): (\w+) \(([\w.]+)\)", re.M)


def _test_id(name, owner):
    # Python 3.11 added the method name to the parenthesized owner.
    return owner if owner.endswith("." + name) else owner + "." + name


_DIAGNOSTIC = re.compile(r"(?:WARNING|INFO|DEBUG|ERROR|CRITICAL):[^:\n]+:|(?P<warning>.+?:\d+: [\w.]*Warning:)")


def test_outcomes(output):
    """Aggregate unittest results per test method from verbose lines and the failure listing.

    A test whose failures all occur in subTest blocks never receives a status line, and
    Python 3.9 continues the next test on that unfinished line. The failure listing names
    each failing test and subtest on every supported version, so failures and errors are
    counted from it. ERROR outranks FAIL; conflicting or repeated reports are ambiguous.
    """
    lines, reports = {}, {}
    pending, docstring = None, False
    noisy = None
    warning_source = False
    for line in output.splitlines():
        if noisy is not None:
            if _STATUS.fullmatch(line):
                lines.setdefault(noisy, []).append(line)
                noisy = None
                continue
            diagnostic = _DIAGNOSTIC.match(line)
            if diagnostic:
                warning_source = bool(diagnostic["warning"])
                continue
            if warning_source and line.startswith("  ") and " ... " not in line:
                warning_source = False
                continue
            noisy = None

        segments = line.split(" ... ")
        resumed = docstring
        if docstring:
            # The previous description's docstring opens this line; its separator follows.
            docstring = False
            segments = segments[1:]
        else:
            pending = None
        for index, segment in enumerate(segments):
            last = index == len(segments) - 1
            description = _DESCRIPTION.fullmatch(segment)
            if description:
                pending, docstring = _test_id(*description.groups()), last
            elif pending and last and (index or resumed) and (diagnostic := _DIAGNOSTIC.match(segment)):
                warning_source = bool(diagnostic["warning"])
                noisy = pending
                pending = None
            elif pending and last and (index or resumed) and _STATUS.fullmatch(segment):
                lines.setdefault(pending, []).append(segment)
                pending = None
            else:
                pending = None
    for kind, name, owner in _REPORT.findall(output):
        counts = reports.setdefault(_test_id(name, owner), {"FAIL": 0, "ERROR": 0})
        counts[kind] += 1
    results = {}
    for key in set(lines) | set(reports):
        statuses, counts = lines.get(key, []), reports.get(key, {"FAIL": 0, "ERROR": 0})
        if counts["ERROR"] or "ERROR" in statuses:
            status = "ERROR"
        elif len(statuses) > 1:
            status = "ambiguous"
        elif counts["FAIL"] or statuses == ["FAIL"]:
            status = "FAIL" if statuses in ([], ["FAIL"]) else "ambiguous"
        else:
            status = statuses[0]
        failures = max(counts["FAIL"], 1) if status == "FAIL" else counts["FAIL"]
        results[key] = {"status": status, "failures": failures, "errors": counts["ERROR"]}
    return results


def inventory_diagnostic(output, outcomes, total, complete):
    if not complete:
        return "The command runner must return output_complete=True only after capturing the complete stream."
    named = {_test_id(*m.groups()) for line in output.splitlines()
             for m in [_DESCRIPTION.match(line)] if m}
    unresolved = sorted((named - outcomes.keys()) | {k for k, v in outcomes.items() if v["status"] == "ambiguous"})
    names = ", ".join(unresolved[:8])
    return (f"Parsed {len(outcomes)} identities; unittest reported {total}. "
            + (f"Unresolved: {names}. " if names else "")
            + "Check the complete verbose listing or enable unittest buffering (-b) in the project registration.")


def outcomes(result):
    return {key: value["status"] for key, value in test_outcomes(result["output"]).items()}


def errors_attributed(output, results):
    """True when the listing attributes every error the summary counts and no extra failures.

    unittest prints errors before failures, so a truncated head loses error reports first.
    Without full attribution a reported failure may hide an error in the same test.
    """
    summary = _last_unittest_summary(output)
    if summary is None:
        return False
    counts = {name: int(value) for name, value in re.findall(r"(?:^|, )(failures|errors)=([0-9]+)", summary[3] or "")}
    reported = {kind: sum(item[kind] for item in results.values()) for kind in ("failures", "errors")}
    return reported["errors"] == counts.get("errors", 0) and reported["failures"] <= counts.get("failures", 0)


_FLAGS = ("-v", "--verbose", "-q", "--quiet", "-f", "--failfast", "-b", "--buffer")


def _discovery(argv):
    """Parse ordinary relative discovery arguments; unfamiliar commands stay operator-owned."""
    if not _python_module(argv, "unittest") or "discover" not in argv:
        return None
    index = argv.index("discover")
    found = {"prefix": tuple(argv[:index + 1]), "start": ".", "top": None, "pattern": "test*.py", "options": ()}
    args = iter(argv[index + 1:])
    for arg in args:
        if arg in _FLAGS:
            if arg in ("-f", "--failfast", "-b", "--buffer"):
                found["options"] += (arg,)
            continue
        if arg not in ("-p", "--pattern", "-s", "--start-directory", "-t", "--top-level-directory"):
            return None
        value = next(args, None)
        if value is None or value.startswith("-"):
            return None
        if arg in ("-p", "--pattern"):
            found["pattern"] = value
            continue
        path = PurePosixPath(value)
        if path.is_absolute() or ".." in path.parts or ":" in value or chr(92) in value:
            return None
        found["start" if arg in ("-s", "--start-directory") else "top"] = value
    return found


def discovery_root(argv, *, start=False):
    found = _discovery(argv)
    return None if found is None else PurePosixPath(found["start"] if start else (found["top"] or found["start"]))


def measures_inventory(check):
    return check.always and check.kind == "behavioral" and _discovery(check.argv) is not None


def comparable_module(path, checks):
    return any(module_command(found, path) for c in checks if c.kind == "behavioral" and c.visibility != "hidden"
               for found in [_discovery(c.argv)] if found)


def protected_failures(check, original, files):
    """Named assertion failures from the pinned, owner-protected discovery modules."""
    if (not measures_inventory(check) or check.visibility == "hidden" or original.get("code") != 1
            or not original.get("inventory_complete") or not original.get("errors_attributed") or original.get("error")):
        return []
    discovery = _discovery(check.argv)
    modules = {command[1] for path in files if path.endswith(".py") and (
        matches(path, check.protected_paths) or (check.protect_baseline_tests and
        (test_module(path) or path.startswith("tests/"))))
        for command in [module_command(discovery, path)] if command}
    return sorted(name for name, case in original["unittest_outcomes"].items()
                  if case["status"] == "FAIL" and case["failures"] and not case["errors"]
                  and name.rsplit(".", 2)[0] in modules)


def compare_protected_failures(proof, check, names, before, after):
    passed = [name for name in names if after.get("inventory_complete") and after["code"] == 0 and not after["error"]
              and after["unittest_outcomes"].get(name, {}).get("status") == "ok"]
    if not passed:
        return
    cases = {name: {"baseline": "FAIL", "candidate": "ok"} for name in passed}
    proof["comparisons"].append(dict(check=check.name, module="protected discovery suite",
                                     baseline_with_tests=before, candidate=after, cases=cases))
    proof["fail_to_pass"].extend(passed)
    proof.update(status="demonstrated", reason_code="fail_before_pass_after",
                 reason="The same protected assertions failed on the original revision and passed on the candidate.")


def inventory_problem(before, after, not_automated=()):
    """not_automated: new tests declared as UI observations that could not run here. Reported as skipped, never
    as passed, they go to a manual check under its own status instead of failing the inventory."""
    for side, row in (("original", before), ("candidate", after)):
        if not row.get("inventory_complete"):
            return f"The {side} check did not report a complete inventory of unittest identities. " + row.get("inventory_diagnostic", "")
    previous = before["unittest_outcomes"]
    current = after["unittest_outcomes"]
    lost = sorted(name for name, case in previous.items() if name not in current or (
        current[name]["status"] != case["status"] and current[name]["status"] != "ok"))
    if lost:
        return "Previously collected tests are missing or no longer pass: " + ", ".join(lost[:12])
    new_skips = sorted(name for name in current.keys() - previous.keys()
                       if current[name]["status"].startswith(("skipped", "expected failure"))
                       and not (name in not_automated and current[name]["status"].startswith("skipped")))
    return "Newly collected tests did not pass: " + ", ".join(new_skips[:12]) if new_skips else ""


ASSETS_CHANGED = "Existing verification assets need project-owner reconciliation before this candidate can be checked: "
ASSETS_ACTION = ("Continue cannot change this: the candidate keeps those edits. Abandon this candidate. If an existing test "
                 "asserts the behavior this request changes, update it in the project's own review workflow, then send the "
                 "request again from that revision. Otherwise send the request again: an edit to these files is now "
                 "refused before it is written, and new tests go in a new test module.")
_PROBE_FILES = "the UI probe's files "


def assets_blocker(assets, listed):
    """The stop of a staged candidate that changes existing verification assets: no Continue can remove those edits."""
    return dict(kind="verification", code="verification_assets_changed", reason=ASSETS_CHANGED + listed,
                action=ASSETS_ACTION, continuable=False, assets=list(assets))


def recorded_assets_blocker(state):
    """The same stop for a candidate an earlier build blocked here. That build recorded the stop's message and the
    staged paths but no blocker, so this reads, and never rewrites, what it recorded: the message only counts when the
    files it names were all staged by the last attempt."""
    error = state.get("error") or ""
    if (state.get("blocker") or state.get("status") != "blocked" or state.get("failure_category") != "verification"
            or not error.startswith(ASSETS_CHANGED)):
        return None
    listed = error[len(ASSETS_CHANGED):]
    probe = listed.startswith(_PROBE_FILES)
    named = listed[len(_PROBE_FILES):] if probe else listed
    assets = named.split(", ")
    if len(error) >= 4000 or (probe and len(named) >= 600):
        assets = assets[:-1]  # The recorded error, or the probe's file list, was cut there: its last name can be partial.
    staged = ((state.get("attempts") or [{}])[-1] or {}).get("paths") or []
    if not assets or not all(asset and asset in staged for asset in assets):
        return None
    return assets_blocker(assets, listed)


def changed_baseline_assets(check, base_files, paths):
    """Identify changes to existing assets within the registered discovery scope."""
    discovery = _discovery(check.argv)
    if not discovery:
        return []
    start = PurePosixPath(discovery["start"])
    exempt = {check.regression_cases, *dict(check.literal_choices)}
    # Root discovery can include application code. Match the registered module pattern
    # there, and include assets kept under a tests directory anywhere in the project.
    return sorted(p for p in paths if p in base_files and p not in exempt and (
        (start != PurePosixPath(".") and start in PurePosixPath(p).parents)
        or "tests" in PurePosixPath(p).parts[:-1]
        or module_command(discovery, p) is not None))


def missing_required_cases(cases, results, selected):
    missing = set(cases)
    for check, result in zip(selected, results):
        discovery = _discovery(check.argv)
        if not discovery or not result.get("inventory_complete"):
            continue
        for label, (path, cls, name) in cases.items():
            target = module_command(discovery, path)
            if target and result["unittest_outcomes"].get(f"{target[1]}.{cls}.{name}", {}).get("status") == "ok":
                missing.discard(label)
    return sorted(missing)


def module_command(found, path):
    """Narrow a check's discovery to one changed module it would run, keeping its interpreter and options."""
    module = PurePosixPath(path)
    try:
        module.relative_to(found["start"])
        name = ".".join(module.relative_to(found["top"] or found["start"]).with_suffix("").parts)
    except ValueError:
        return None
    if not fnmatch(module.name, found["pattern"]):
        return None
    directories = ("-s", found["start"]) + (("-t", found["top"]) if found["top"] else ())
    return found["prefix"] + directories + found["options"] + ("-p", module.name.replace("[", "[[]"), "-v"), name


def discovered_module(check, path):
    """The module name a check's unittest discovery gives a test file, or None when that check does not run it."""
    found = _discovery(check.argv)
    command = module_command(found, path) if found else None
    return command[1] if command else None


_FIX = re.compile(r"\b(?:fix\w*|bugs?|broken|defects?|regressions?|incorrect(?:ly)?|wrong(?:ly)?|crash\w*|repair\w*|correct"
                  r"|(?:doesn'?t|does not|isn'?t|is not|no longer|stopped) work(?:s|ing)?|not working)\b", re.I)
_PRESERVE = re.compile(r"\bwithout chang\w* (?:\w+ ){0,2}(?:behaviou?r|output|results?|functionality)\b"
                       r"|\bbehaviou?r[- ]preserving\b|\bno (?:functional|behaviou?r(?:al)?) changes?\b", re.I)
_REFACTOR = re.compile(r"\b(?:refactor\w*|restructur\w*|reorganiz\w*|renam\w*|extract\w*|deduplicat\w*)\b", re.I)
# Words that can mean code cleanup or a simpler interface; an improvement word decides between them.
_CLEANUP = re.compile(r"\b(?:clean(?:s|ed|ing)?[ -]?up|simplif\w*|tidy)\b", re.I)
# A change to how something looks or reads is an improvement, not a defect correction.
_IMPROVE = re.compile(r"\b(?:improv\w*|enhanc\w*|redesign\w*|restyl\w*|polish\w*|refin(?:e|es|ed|ing)|shorten\w*"
                      r"|declutter\w*|reword\w*|presentation|layout|appearance|look and feel|user interface|ui|ux"
                      r"|tooltips?|readab\w*|usabilit\w*|visual\w*)\b", re.I)
# An incidental adjective alone cannot establish a feature request.
_FEATURE = re.compile(r"\b(?:add|adds|adding|implement\w*|introduc\w*|support\w*|creat\w*|features?|allow\w*"
                      r"|enable\w*|expose\w*)\b", re.I)
# Markup and style files: a candidate that changes only these changes presentation, not program behavior.
PRESENTATION_SUFFIXES = (".css", ".scss", ".sass", ".less", ".html", ".htm", ".svg", ".jinja", ".jinja2", ".j2",
                         ".mustache", ".hbs")
# Errors that name something the original source lacks.
_MISSING = re.compile(
    r"ImportError: cannot import name '(?P<name>\w+)' from '[\w.]+'"
    r"|ModuleNotFoundError: No module named '(?P<module>[\w.]+)'"
    r"|AttributeError: (?:module|type object) '[\w.]+' has no attribute '(?P<attr>\w+)'"
    r"|AttributeError: '\w+' object has no attribute '(?P<member>\w+)'"
    r"|TypeError: (?:[\w.]+\.)?(?P<call>\w+)\(\) got an unexpected keyword argument '(?P<keyword>\w+)'")
_BLOCK = re.compile(r"^={70}\r?\n(?:FAIL|ERROR): (\w+) \(([\w.]+)\)[^\n]*\n(.*?)(?=^={70}\r?$|^-{70}\r?\nRan |\Z)",
                    re.M | re.S)


# The operator's words that limit a change to tests.
_TESTS_ONLY = re.compile(r"\b(?:tests?[ -]only|only (?:add|write|modify) tests|do not (?:edit|modify|change) (?:application )?source)\b",
                         re.I)
_CHARACTERIZE = re.compile(r"\bcharacteri[sz]\w*", re.I)
# "Regression tests" names a kind of test. Only that phrase is read differently in a characterization request: any
# other defect wording there ("fix", "bug", "a regression in") still makes it a fix.
_REGRESSION_TESTS = re.compile(r"\bregression[ -](?=(?:tests?|cases?|suites?)\b)", re.I)


def tests_only(request):
    """True when the operator's request limits the change to tests."""
    return bool(_TESTS_ONLY.search(request or ""))


def characterization(request):
    """True when the operator's own request explicitly asks for characterization tests only: it limits the change to
    tests (tests_only) and names characterization ("characterize", "characterization", "characterise"). Never read
    from a model's wording. Whether a candidate is such a characterization is decided from it (characterizes)."""
    return tests_only(request) and bool(_CHARACTERIZE.search(request or ""))


_REPRODUCE = re.compile(r"\breproduc\w*", re.I)
# A reproduction is decided from the structure of the operator's words, not from any one word. Three things must hold:
# a clause asks for the reproduction in the imperative, a restriction leaves the defect itself alone (or the change is
# limited to tests), and nothing else in the request asks for a change. Every other message is routed as before.
_REPRO_CLAUSES = re.compile(r"(?<=[.!?])\s+|[;:]\s+|\s+[-–—]+\s+|[—–]|,?\s+(?:and\s+)?then\b|,\s*(?:but|so)\b", re.I)
# The clause opens with the request itself: "Reproduce ...", "Write a test that reproduces ...", politely or not.
# "Explain how to reproduce", "How would we reproduce", "We could not reproduce" and "Don't reproduce" do not.
_REPRO_ASKED = re.compile(r"^\W*(?:(?:please|first|now|just|also|ok(?:ay)?)\W+|(?:can|could|would|will)\s+you\s+)*"
                    r"(?:reproduc\w*|(?:write|add|create)\b.*\breproduc\w*)", re.I)
_REPRO_NOT = r"(?:do not|don[’'‘ʼ]?t|without|never)"
# Words that can stand between the negation and the verb: "do not yet fix", "don't try to fix", "do not attempt a fix".
_REPRO_FILLER = r"(?:(?:yet|try|attempt|bother|ever|to|a|an)\s+)*"
_REPRO_KEEP = re.compile(_REPRO_NOT + r"\s+" + _REPRO_FILLER + r"(?:fix|correct|repair)(?:ing|es)?\b(?P<object>[^.;:!?,)—–]*)"
                   r"|\bno\s+(?:fix(?:es|ing)?|corrections?|repairs?)\b(?P<rest>[^.;:!?,)—–]*)", re.I)
# What the restriction may name: the defect, generically or in the reproduction's own words, or code by its name.
_REPRO_DEFECT = {"it", "this", "that", "them", "the", "a", "an", "its", "anything", "nothing", "yet", "now", "for",
               "either", "here", "just", "please", "needed", "required", "bug", "bugs", "defect", "defects", "issue",
               "issues", "problem", "problems", "crash", "crashes", "error", "errors", "failure", "failures",
               "regression", "code", "source", "behavior", "behaviour", "underlying", "root", "cause", "itself"}
# Any change the request still asks for once its negated mentions are set aside: a fix in any form, or another change
# verb that opens a clause or follows "and", "so" or "then" with something to change.
_REPRO_NEGATED = re.compile(r"(?:" + _REPRO_NOT + r"|\bno|\bnot)\s+" + _REPRO_FILLER + r"\w+(?:\s+(?:or|and|nor)\s+\w+)*",
                            re.I)
_REPRO_A_FIX = re.compile(r"\b(?:a|an|the|any|no|separate|later|own|its|their)\s+(?:\w+\s+)?(?:fix(?:es)?|repairs?)\b", re.I)
_REPRO_CHANGE = re.compile(
    r"\b(?:fix(?:es|ed|ing)?|repair(?:s|ed|ing)?)\b"
    r"|(?:^|[.;:!?,]\s*|\b(?:and|so|then|also|please)\s+)(?:correct|patch|resolve|address|implement|change|update"
    r"|modify|edit|rewrite|refactor|adjust)\w*\s+(?:(?:it|them|this|that|these|those|the|a|an|one|its|their)\b"
    r"|\w+(?:[_.]\w+)+|\w+\(\))"
    r"|\bmake\s+(?:it|them|this|that|the\s+\w+(?:\s+\w+)?)\s+(?:pass|work)\b|\b(?:and|so|also)\s+make\s+(?!sure\b)"
    r"|\bget\s+(?:it|them|this|that)\s+(?:fixed|corrected|repaired|working)\b", re.I | re.M)


# "Then" introduces a further step. One that only reports, stops or waits leaves a reproduction a reproduction; any
# other ("then make format_label return capitals") is a change the request asks for.
_REPRO_THEN = re.compile(r"(?:^|[,.;:]\s*|\s)(?:and\s+)?then\s+(?:please\s+)?(?P<step>[\w’']+)", re.I)
_REPRO_AFTERWARDS = {"stop", "report", "record", "show", "tell", "explain", "describe", "summarize", "summarise", "wait",
                     "ask", "run", "list", "share", "let", "confirm", "check", "i", "i'll", "i’ll", "we", "we'll", "we’ll",
                     "it", "that", "this", "the", "you", "nothing"}


def _leaves_the_defect(words, own):
    """True when a restriction's object names only the defect being reproduced (or nothing at all)."""
    return len(words) <= 8 and all(word.lower() in _REPRO_DEFECT or word.lower() in own or re.search(r"[_.(]", word)
                                   for word in words)


def reproduction_request(request):
    """True when the operator's own request explicitly asks to reproduce a defect without fixing it. Never read from
    a model's wording.

    - A clause asks for it in the imperative ("Reproduce ...", "Write a test that reproduces ...", "Can you reproduce
      ...?", "Please reproduce ..."). A question or statement about reproducing is not one ("How would we reproduce
      it?", "Explain how to reproduce it", "We could not reproduce it").
    - The change is limited to tests (tests_only), or a restriction leaves the defect itself alone: a negated fix,
      correct or repair whose object is nothing, a pronoun, the defect named generically or in the reproduction's own
      words, or code by its name ("don't fix it", "do not fix anything", "without fixing the crash", "no fix yet").
      "Don't fix the other issues" or "no fixes to other modules" leave something else alone and do not count.
    - Nothing else asks for a change: no fix in any form ("then fix it", "make sure it gets fixed"), no other change
      verb opening a clause ("and resolve it", "patch it", "make it pass"), and no further step after "then" other
      than reporting, stopping or waiting ("then correct format_label", "then make the parser handle empty input").
    Anything else, including a reproduction request worded otherwise, is routed like any other message and verified
    as a change: the safe direction, since that keeps the ordinary review, proof and acceptance.
    """
    request = request or ""
    clauses = [clause.strip() for clause in _REPRO_CLAUSES.split(request) if clause and clause.strip()]
    asked = [clause for clause in clauses if _REPRO_ASKED.search(clause)]
    if not asked:
        return False
    if _REPRO_CHANGE.search(_REPRO_A_FIX.sub(" ", _REPRO_NEGATED.sub(" ", request))):
        return False
    if any(step.group("step").lower() not in _REPRO_AFTERWARDS for step in _REPRO_THEN.finditer(request)):
        return False
    if tests_only(request):
        return True
    own = {word.lower() for clause in asked for word in re.findall(r"\w+", clause)}
    for found in _REPRO_KEEP.finditer(request):
        words = re.findall(r"[\w.()]+", found.group("object") if found.group("object") is not None else found.group("rest"))
        if _leaves_the_defect([word.strip(".") for word in words if word.strip(".")], own):
            return True
    return False


def characterization_intent(request):
    """change_intent of an explicit characterization request, where "regression test(s)" names the kind of test."""
    return change_intent(_REGRESSION_TESTS.sub("", request))


def characterizes(proof, cases, paths, base_files):
    """Whether a candidate is the characterization an explicit test-only request asks for, from facts alone.

    It adds only new test modules (and empty package markers under a tests directory) and changes no file the original
    has: no program source and no existing test. Every new module has identified tests, and every added test was
    compared on both versions with complete inventories (compare_tests) and passed on both. A test that failed, errored
    or was not run on either version, or test support that would differ between the runs, is not a characterization.
    """
    if not paths or not cases:
        return False
    for path in paths:
        name = PurePosixPath(path)
        if path in base_files or not (test_module(path) or (name.name == "__init__.py" and "tests" in name.parts[:-1])):
            return False
    if {path for path in paths if test_module(path)} - {path for path, _, _ in cases.values()}:
        return False
    return (bool(proof.get("comparisons")) and not proof.get("incomplete") and not proof.get("not_discovered")
            and not proof["fail_to_pass"] and set(proof["pass_on_both"]) == set(cases))


def characterized(proof):
    """Record a qualifying characterization. It claims no fix: nothing was expected to fail first."""
    proof.update(status="not_applicable", category="characterization", reason_code="characterization", reason=(
        "Characterization tests only: every added test passed on the original code and on the candidate, so they "
        "record what the code does now. Nothing is claimed fixed."))
    return proof


def change_intent(request, *, repair=False):
    """What the request says it is: fix, refactor or feature; None when its wording does not say.

    Defect wording wins, so a fix keeps its fail-before/pass-after bar. An improvement to how something
    looks or reads is a feature: it changes behavior on purpose and is not a failed bug fix.
    """
    if repair or _FIX.search(request):
        return "fix"
    duplicate = re.search(r"\b(?:creates?|produces?|leaves?) (?:an? )?(?:unwanted |unexpected )?duplicates?\b", request, re.I)
    requested_feature = re.search(
        r"(?:^\s*(?:please |can (?:you|we) )?(?:add|allow|build|implement|enable|support|create|introduce)\b"
        r"|\b(?:I(?:'d| would) like|I want|a (?:button|feature) (?:that|which)|should (?:create|produce)|to create)\b)",
        request, re.I)
    if duplicate and not requested_feature and not _PRESERVE.search(request):
        return "fix"
    if _PRESERVE.search(request):
        return "refactor"
    for intent, pattern in (("refactor", _REFACTOR), ("feature", _IMPROVE), ("refactor", _CLEANUP),
                            ("feature", _FEATURE)):
        if pattern.search(request):
            return intent
    return None


def rewritten_source(repo, base, tree, paths):
    """Existing program source files where the candidate changes existing code instead of only adding new code.

    Read from the parsed program on both versions, not from the request's wording ("layout", "add") and not from the
    lines of the diff: an insertion can change what existing code does, as inserting [1:] into len(tasks) changes what
    it counts, and so can a new statement inserted before an existing one. Existing code is untouched when every
    statement the original has is still there, the same and in the same order, and what the candidate adds next to it
    only binds names the original does not use at that level: a new function, class, method, import or constant.
    Docstrings and comments are not code. One change to an existing function counts as untouched too: a new
    parameter with a literal default, used only where that same literal was, which existing calls cannot tell apart.
    Anything else inside an existing function, such as a new statement or a changed expression, changes it. A file
    that cannot be read or parsed on either version counts as changed.
    """
    existing = set(repo.entries(base))
    sources = [p for p in paths if p in existing and p.endswith(".py") and not test_module(p)
               and "tests" not in PurePosixPath(p).parts[:-1]]
    if not sources:
        return []
    now = repo.entries(tree)
    found = []
    for path in sources:
        try:
            old, new = (_program(repo, version, path) if path in entries else None
                        for version, entries in ((base, existing), (tree, now)))
        except (SyntaxError, ValueError, RecursionError, MemoryError, UnicodeError):
            old = new = None
        if old is None or new is None or not _keeps_body(old.body, new.body, _used(old)):
            found.append(path)
    return found


SOURCE_LIMIT = 2000000
_DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _program(repo, tree, path):
    source = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=SOURCE_LIMIT + 1)
    if len(source) > SOURCE_LIMIT:
        raise ValueError("Source exceeds the comparison limit")
    return ast.parse(source)


def _dump(node):
    return ast.dump(node, include_attributes=False) if node is not None else None


def _dumps(nodes):
    return [_dump(node) for node in nodes]


def _docstring_free(body):
    """The statements without a leading docstring, which documents code and runs nothing."""
    if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)):
        return body[1:]
    return body


def _used(module):
    """Every name the original binds, reads or looks up as an attribute anywhere. A new definition that reuses one
    of them could shadow a builtin, a global or a method that existing code reaches, so it is not only an addition."""
    names = set()
    for node in ast.walk(module):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, _DEFINITIONS):
            names.add(node.name)
        elif isinstance(node, ast.alias):
            names.add((node.asname or node.name).split(".")[0])
        elif isinstance(node, ast.arg):
            names.add(node.arg)
    return names


def _bound(statement):
    """The names a new statement binds, or None when it can do more than bind new names."""
    if isinstance(statement, _DEFINITIONS):
        found = {statement.name}
    elif isinstance(statement, (ast.Import, ast.ImportFrom)):
        if any(alias.name == "*" for alias in statement.names):
            return None
        found = {(alias.asname or alias.name).split(".")[0] for alias in statement.names}
    elif isinstance(statement, ast.Assign) and all(isinstance(target, ast.Name) for target in statement.targets):
        found = {target.id for target in statement.targets}
    elif isinstance(statement, ast.AnnAssign) and statement.value is not None and isinstance(statement.target, ast.Name):
        found = {statement.target.id}
    else:
        return None
    # A special name (__eq__, __getattr__, __all__ and the like) changes how existing code behaves without being called.
    return None if any(name.startswith("__") and name.endswith("__") for name in found) else found


def _keeps_body(old, new, taken):
    """True when the new body keeps every old statement whole and in order, and only adds new names next to them."""
    old, new = _docstring_free(old), _docstring_free(new)
    taken = set(taken)
    position = 0
    for statement in old + [None]:
        while position < len(new) and (statement is None or not _same_statement(statement, new[position], taken)):
            bound = _bound(new[position])
            if bound is None or bound & taken:
                return False
            taken |= bound
            position += 1
        if statement is not None:
            if position == len(new):
                return False
            position += 1
    return True


def _same_statement(old, new, taken):
    if isinstance(old, ast.ClassDef) and isinstance(new, ast.ClassDef):
        return (old.name == new.name and _dumps(old.bases) == _dumps(new.bases)
                and _dumps(old.keywords) == _dumps(new.keywords)
                and _dumps(old.decorator_list) == _dumps(new.decorator_list)
                and _keeps_body(old.body, new.body, taken))
    if isinstance(old, (ast.FunctionDef, ast.AsyncFunctionDef)) and type(old) is type(new):
        return _keeps_function(old, new)
    return type(old) is type(new) and _dump(old) == _dump(new)


def _literal(node):
    return isinstance(node, ast.Constant) or (isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub)
                                              and isinstance(node.operand, ast.Constant))


def _defaults(arguments):
    """{parameter: default node} for the parameters that have a default."""
    positional = arguments.posonlyargs + arguments.args
    found = {arg.arg: node for arg, node in zip(positional[len(positional) - len(arguments.defaults):], arguments.defaults)}
    found.update((arg.arg, node) for arg, node in zip(arguments.kwonlyargs, arguments.kw_defaults) if node is not None)
    return found


def _keeps_function(old, new):
    """The same function for every existing call: the same name, decorators, return annotation and parameters, with
    perhaps new ones that have a literal default, and the same body once each new parameter reads as that default.
    Nothing is inserted into its body: a new statement there runs on existing calls too."""
    if (old.name != new.name or _dumps(old.decorator_list) != _dumps(new.decorator_list)
            or _dump(old.returns) != _dump(new.returns)):
        return False
    a, b = old.args, new.args
    if (_dumps(a.posonlyargs) != _dumps(b.posonlyargs) or _dumps(b.args[:len(a.args)]) != _dumps(a.args)
            or _dump(a.vararg) != _dump(b.vararg) or _dump(a.kwarg) != _dump(b.kwarg)
            or _dumps(b.kwonlyargs[:len(a.kwonlyargs)]) != _dumps(a.kwonlyargs)):
        return False
    if a.vararg and len(b.args) > len(a.args):
        return False  # Extra positional arguments that existing calls passed to *args would bind to it now.
    old_defaults, new_defaults = _defaults(a), _defaults(b)
    if any(name not in new_defaults or _dump(node) != _dump(new_defaults[name]) for name, node in old_defaults.items()):
        return False
    added = {arg.arg: new_defaults.get(arg.arg) for arg in b.args[len(a.args):] + b.kwonlyargs[len(a.kwonlyargs):]}
    if any(default is None or not _literal(default) for default in added.values()):
        return False  # A new parameter without a literal default changes how existing calls bind or what they get.
    body = _docstring_free(new.body)
    if added:
        body = [_Defaulted(added).visit(copy.deepcopy(statement)) for statement in body]
    return _dumps(_docstring_free(old.body)) == _dumps(body)


class _Defaulted(ast.NodeTransformer):
    """Reads each new parameter as its literal default, as every existing call sees it."""

    def __init__(self, defaults):
        self.defaults = defaults

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load) and node.id in self.defaults:
            return self.defaults[node.id]
        return node


# Words that say existing behavior must stay as it is: a requirement added by the request, never a waiver.
_KEEP = re.compile(
    r"\b(?:keep(?:s|ing)?|retain\w*|preserv\w*|unchanged|without chang\w*|no (?:functional|behaviou?r(?:al)?) changes?)\b"
    r"|\bwhat it (?:does|did) (?:now|today|before)\b|\b(?:works?|behaves?|acts?) as (?:it does )?(?:now|today|before)\b"
    r"|\bthe same (?:as (?:now|before|today)|action|result|behaviou?r|output)\b"
    r"|\bstill (?:does|do|works?|produces?|reports?|shows?|displays?|returns?)\b", re.I)


def keeps_behavior(request):
    """True when the request says some existing behavior must stay the same."""
    return bool(_KEEP.search(request or ""))


# Words that ask to move something. A moved control has to be shown to be the same control, still doing what it did.
_MOVE = re.compile(r"\b(?:mov(?:e|es|ed|ing)|relocat\w*|reposition\w*)\b", re.I)


def moves_control(request):
    """True when the request asks to move something: a requirement added by the request, never a waiver."""
    return bool(_MOVE.search(request or ""))


def presentation_wording(request):
    """True when the request is a feature only because it speaks of layout or appearance, not of adding anything."""
    return change_intent(request) == "feature" and not _FEATURE.search(request)


def presentation_only(paths):
    """True when every changed non-test file is markup or style."""
    changed = [path for path in paths if not test_module(path) and "tests" not in PurePosixPath(path).parts[:-1]]
    return bool(changed) and all(path.lower().endswith(PRESENTATION_SUFFIXES) for path in changed)


def _additions(diff):
    """Names, signatures and new modules the candidate diff adds outside test code."""
    names, signatures, files = set(), {}, set()
    path, header, new_file = None, False, False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            path, header, new_file = None, True, False
        elif header:
            if line.startswith("new file mode"):
                new_file = True
            elif line.startswith("+++ "):
                target = line[6:] if line.startswith("+++ b/") else ""
                if target and not test_module(target) and "tests" not in PurePosixPath(target).parts[:-1]:
                    path = target
                    if new_file:
                        files.add(target)
            elif line.startswith("@@"):
                header = False
        elif path and line.startswith("+"):
            code = line[1:]
            match = re.match(r"\s*(?:async\s+)?def\s+(\w+)\s*\((.*)", code)
            if match:
                signatures.setdefault(match[1], []).append(match[2])
            match = match or re.match(r"\s*class\s+(\w+)", code) or re.match(
                r"\s*(?:self\.)?(\w+)\s*(?::[^=]*)?=(?!=)", code)
            if match:
                names.add(match[1])
            match = re.match(r"\s*from\s+\S+\s+import\s+(.+)", code)
            for part in (match[1].strip("() ").split(",") if match else ()):
                names.add(part.split(" as ")[-1].strip())
    return names, signatures, files


def _candidate_only(text, additions):
    """Missing names in baseline errors that the candidate diff defines."""
    names, signatures, files = additions
    found = set()
    for missing in _MISSING.finditer(text):
        if missing["module"]:
            stem = missing["module"].replace(".", "/")
            if any(("/" + path).endswith(("/" + stem + ".py", "/" + stem + "/__init__.py")) for path in files):
                found.add(missing["module"])
        elif missing["keyword"]:
            if any(re.search(r"\b%s\b" % missing["keyword"], line) for line in signatures.get(missing["call"], ())):
                found.add(f"{missing['call']}({missing['keyword']}=)")
        elif (missing["name"] or missing["attr"] or missing["member"]) in names:
            found.add(missing["name"] or missing["attr"] or missing["member"])
    return sorted(found)


def classify(report, intent, regression=(), paths=(), *, existing_behavior=False):
    """Infer the change category from the request wording, the diff and the paired evidence.

    bug_fix expects fail-before/pass-after. A behavior-preserving refactor and a feature whose
    tests need candidate-only APIs cannot fail before, so they are not_applicable, and only when
    every observed changed test is explained. Proof is never added; fix requests keep their bar.
    When the wording is silent, a candidate that changes only markup and style is a presentation
    change (new_feature), not an unproven bug fix. Only the category changes: its status is the same.
    """
    report["request_intent"] = intent or "unstated"
    report["intent_source"] = "request" if intent else "none"
    if intent is None and existing_behavior:
        intent = "fix"
        report["intent_source"] = "existing_source_diff"
    elif intent is None and presentation_only(paths):
        intent = "feature"
        report["intent_source"] = "presentation_only_diff"
    cases = {}
    for run in report["comparisons"]:
        for label, case in run.get("cases", {}).items():
            cases.setdefault(label, case)
    new_api = {label: case["candidate_only"] for label, case in cases.items() if case.get("candidate_only")}
    unexplained = sorted(label for label, case in cases.items() if case["candidate"] == "ok" and case["baseline"] != "ok"
                         and label not in report["fail_to_pass"] and label not in new_api)
    settled = not report.get("incomplete") and not unexplained
    names = ", ".join(sorted({name for found in new_api.values() for name in found}))
    tests = ", ".join(sorted(new_api))
    if report["fail_to_pass"]:
        category = {"feature": "new_feature", "refactor": "refactor"}.get(intent, "bug_fix")
        if category == "refactor":
            report["warnings"] = ["Requested as behavior-preserving, but changed tests failed on the original source "
                                  "and passed on the candidate: " + ", ".join(report["fail_to_pass"])]
    elif new_api and intent != "fix":
        category = "new_feature"
        explanation = (f"{tests} use {names}, which only the candidate defines. The original source has no "
                       "comparable behavior, so fail-before evidence does not apply; these tests passed on the candidate.")
        if settled:
            report["status"] = "not_applicable"
            report["reason"] = explanation + (" If this change corrects existing behavior, a test through an entry point "
                                              "the original already has would demonstrate the fix." if intent is None else "")
            report["reason_code"] = "new_feature"
        else:
            report["reason"] = explanation + " Not demonstrated for the remaining changed tests: " + (
                ", ".join(unexplained) or report["reason"])
            report["reason_code"] = "new_feature_partly_unproven"
    elif new_api:
        category = "bug_fix"
        if not report.get("incomplete"):
            report["reason"] = (f"{tests} depend on {names}, which only the candidate defines, so they cannot run on "
                                "the original source or show the fix. Assert the corrected behavior through an entry "
                                "point the original already has.")
            report["reason_code"] = "candidate_only_api"
    elif intent == "refactor":
        category = "refactor"
        report["regression"] = list(regression)
        warnings = [f"{run['check']}: the original source failed (exit {run['baseline']['code']})"
                    for run in regression if run["baseline"]["code"] != 0]
        warnings += [f"{run['check']}: the candidate ran fewer tests ({run['candidate']['tests_run']}) than the "
                     f"original ({run['baseline']['tests_run']})" for run in regression
                     if (run["candidate"]["tests_run"] or 0) < (run["baseline"]["tests_run"] or 0)]
        warnings += [f"Changed test did not pass on the original source: {label}" for label in unexplained]
        if warnings:
            report["warnings"] = warnings
        if settled:
            report["status"] = "not_applicable"
            def count(run):
                return "an unreported number of" if run["tests_run"] is None else run["tests_run"]

            report["reason"] = ("A behavior-preserving refactor is not expected to fail before. " + (
                "Regression evidence: " + "; ".join(
                    f"{run['check']} ran {count(run['baseline'])} tests on the original source "
                    f"(exit {run['baseline']['code']}) and {count(run['candidate'])} on the candidate "
                    f"(exit {run['candidate']['code']})" for run in regression) + "."
                if regression else "No baseline regression run is configured; only the candidate's checks passed."))
            report["reason_code"] = "behavior_preserving_refactor"
    else:
        category = "new_feature" if intent == "feature" else "bug_fix"
        if category == "new_feature" and report["pass_on_both"] and settled:
            report["reason"] = "The changed tests also pass on the original source, so they do not show the new behavior."
            report["reason_code"] = "passes_on_both"
    report["category"] = category
    return report


def _run_problem(before, after, listed=False):
    """listed: every changed test of this module is a declared UI check the candidate reported as skipped. Its run
    is then read as what it is, a skip, and is never credited as a pass."""
    for side, run, codes in (("baseline", before, (0, 1)), ("candidate", after, (0,))):
        # Evidence errors guard regression checks. A baseline whose changed tests all skip is still an observation.
        error = run["error"] if (side == "candidate" and not listed) or run["error"] != run.get("evidence_error") else ""
        if error:
            return f"{side} run error: {error[:300]}"
        if run["code"] not in codes:
            return f"{side} run did not complete" if run["code"] is None else f"{side} run exited {run['code']}"
        if not run.get("inventory_complete"):
            return f"{side} check did not report a complete unittest inventory. " + run.get("inventory_diagnostic", "")
        if not run["tests_run"]:
            return f"{side} run reported no tests"
    return ""


def compare_tests(engine, repo, record, tree, paths, checks, cases, diff="", *, observation=None, fixtures=(),
                  not_automated=()):
    """fixtures: new data files a changed test declares as its fixture. The original is run with them as well, so
    both versions are fed the same approved file. Never a module, and never a file the original already has.

    not_automated: labels of declared UI checks. When all of a module's changed tests are among them and the
    candidate skipped them, the pair is recorded with those skips instead of as unusable evidence.
    """
    report = {"status": "not_demonstrated", "comparisons": [], "fail_to_pass": [], "pass_on_both": []}
    fixtures = list(fixtures)
    if not cases:
        report.update(reason="No identifiable new or modified unittest methods.", reason_code="no_changed_tests")
        return report
    baseline = record.state["base"]
    modules = sorted({path for path in paths if test_module(path)} | {path for path, _, _ in cases.values()})
    eligible = [(c, _discovery(c.argv)) for c in checks if c.kind == "behavioral" and c.visibility != "hidden"]
    eligible = [(check, found) for check, found in eligible if found is not None]
    if not eligible:
        report.update(reason="No selected direct unittest discovery command with visible results.",
                      reason_code="no_comparable_check")
        return report
    try:
        initializers = []
        existing = repo.entries(baseline)
        for path in paths:
            if path.endswith("/__init__.py") and path not in existing and any(
                    PurePosixPath(path).parent in PurePosixPath(m).parents for m in modules):
                # Import markers are needed by older unittest discovery. Never overlay package logic.
                raw = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=4097)
                if len(raw) <= 4096 and all(not line.strip() or line.lstrip().startswith(b"#") for line in raw.splitlines()):
                    initializers.append(path)
        support = [p for p in paths if "tests" in PurePosixPath(p).parts[:-1]
                   and p not in modules and p not in initializers and p not in fixtures]
        if support:
            report.update(reason="Changed test support would differ between environments: " + ", ".join(support),
                          reason_code="test_support_differs")
            return report
        overlay = repo.overlay_tests(baseline, tree, modules + initializers + fixtures, record.directory)
        application_changed = overlay != tree
    except (Stop, OSError) as exc:
        report.update(reason=f"Could not build isolated comparison: {exc}", reason_code="comparison_unavailable")
        return report
    baseline_import_error = unattributed = False
    incomplete, errored, compared = [], [], set()
    additions = _additions(diff)
    for check, found in eligible:
        for path in sorted({case[0] for case in cases.values()}):
            command = module_command(found, path)
            if command is None:
                continue
            argv, module = command
            compared.add(path)
            # Identical narrowed discovery on both trees keeps output proportional to the changed tests.
            def observed(side):
                if not observation or check.name not in observation["checks"]:
                    return {}
                tests = {k: v for k, v in observation["tests"].items() if v["file"] == path}
                if not tests:
                    return {}
                functions = {name: (file, lines[side]) for name, (file, lines) in observation["functions"].items()}
                return {"observe": dict(tests=tests, functions=functions, examples=observation["examples"])}

            # The declared UI checks of this module: their report lines are read from each run's complete output.
            declared = sorted(f"{case[1]}.{case[2]}" for label, case in cases.items()
                              if case[0] == path and label in not_automated)
            reports = {"ui_tests": declared} if declared else {}
            before = engine._run_check(repo, record, overlay, check, reviewed_paths=modules + initializers + fixtures,
                                       module_argv=argv, **observed(0), **reports)
            after = engine._run_check(repo, record, tree, check, module_argv=argv, **observed(1), **reports)
            comparison = {"check": check.name, "module": path, "baseline_with_tests": before,
                          "candidate": after, "cases": {}}
            report["comparisons"].append(comparison)
            mine = [label for label, case in cases.items() if case[0] == path]
            listed = bool(mine) and all(
                label in not_automated and (after.get("unittest_outcomes") or {}).get(
                    f"{module}.{cases[label][1]}.{cases[label][2]}", {}).get("status", "").startswith("skipped")
                for label in mine)
            problem = _run_problem(before, after, listed)
            if problem:
                incomplete.append(f"{check.name} on {path}: {problem}")
                continue
            previous, current = (row["unittest_outcomes"] for row in (before, after))
            if "Failed to import test module" in before["output"]:
                baseline_import_error = True
            attributed = before["errors_attributed"]
            blocks = {}
            for name, owner, body in _BLOCK.findall(before["output"]):
                blocks.setdefault(_test_id(name, owner), []).append(body)
            # Import and class-fixture failures prevent the tests from being reported at all.
            shared = [body for key, bodies in blocks.items() for body in bodies
                      if "_FailedTest" in key or key.rpartition(".")[2] in ("setUpClass", "setUpModule")]
            for label, (case_path, cls, method) in sorted(cases.items()):
                if case_path != path:
                    continue
                key = f"{module}.{cls}.{method}"
                was = previous.get(key, {"status": "not_reported", "failures": 0})
                now = current.get(key, {"status": "not_reported"})["status"]
                comparison["cases"][label] = {"baseline": was["status"], "candidate": now}
                if was["status"] == "FAIL":
                    comparison["cases"][label]["baseline_failures"] = was["failures"]
                if now != "ok":
                    continue
                if was["status"] in ("ERROR", "not_reported") and not was["failures"]:
                    # Only when every baseline error names an API the diff adds and no assertion failed.
                    bodies = blocks.get(key) or (shared if was["status"] == "not_reported" else [])
                    missing_apis = [_candidate_only(body, additions) for body in bodies]
                    if missing_apis and all(missing_apis):
                        comparison["cases"][label]["candidate_only"] = sorted({name for names in missing_apis for name in names})
                if was["status"] == "FAIL" and not attributed:
                    unattributed = True
                elif application_changed and was["status"] == "FAIL" and before["code"] == 1:
                    report["fail_to_pass"].append(label)
                elif was["status"] == "ok":
                    report["pass_on_both"].append(label)
                elif was["status"] == "ERROR":
                    errored.append(label)
    for field in ("fail_to_pass", "pass_on_both"):
        report[field] = sorted(set(report[field]))
    uncompared = sorted({case[0] for case in cases.values()} - compared)
    if incomplete:
        report["incomplete"] = incomplete
    if uncompared:
        report["not_discovered"] = uncompared
    if report["fail_to_pass"]:
        report.update(status="demonstrated", reason_code="fail_before_pass_after")
    elif incomplete:
        report["reason"] = "Paired test runs did not produce usable evidence: " + "; ".join(incomplete)
        report["reason_code"] = "incomplete_evidence"
    elif baseline_import_error:
        report["reason"] = ("Baseline discovery could not import a test module. Exercise an existing public "
                            "entry point and isolate imports of candidate-only APIs in separate tests.")
        report["reason_code"] = "baseline_import_failure"
    elif unattributed:
        report["reason"] = ("Baseline output did not attribute every reported error to a test, so assertion "
                            "failures could not be separated from errors. Split the changed tests into smaller modules.")
        report["reason_code"] = "unattributed_errors"
    elif errored:
        report["reason"] = ("Changed tests raised errors on the baseline instead of failing an assertion: "
                            + ", ".join(sorted(set(errored))) + ". Exercise behavior that exists on both versions.")
        report["reason_code"] = "baseline_errors"
    elif uncompared and not compared:
        report["reason"] = "No selected unittest discovery runs the changed test modules: " + ", ".join(uncompared)
        report["reason_code"] = "not_discovered"
    else:
        report["reason"] = "No changed test was observed failing on the baseline and passing on the candidate."
        report["reason_code"] = "insufficient_behavioral_evidence"
    return report


def run_counts(run):
    return {"code": run["code"], "tests_run": run["tests_run"]}


def proof_summary(report):
    summary = {k: v for k, v in report.items() if k != "comparisons"}
    runs = [{"check": item["check"], "module": item.get("module"),
             "baseline": run_counts(item["baseline_with_tests"]), "candidate": run_counts(item["candidate"]),
             "cases": item.get("cases", {})} for item in report.get("comparisons", [])]
    if runs:
        summary["runs"] = runs
    return summary


# What a reproduction run observed. Each outcome stops the run: none is corrected, reviewed or offered for Accept.
REPRODUCTION_OUTCOMES = {
    "defect_reproduced": "A new test failed its own assertion on the original code, and nothing else changed outcome.",
    "reproduction_incomplete": "A run did not complete: a timeout, a runner that never started, or an incomplete "
                               "unittest inventory.",
    "reproduction_import_error": "A new test module could not be imported.",
    "reproduction_not_collected": "No mandatory unittest discovery check collected a new test.",
    "reproduction_error": "A new test raised an exception instead of failing an assertion.",
    "reproduction_unrelated_failure": "A test or check outside the new tests changed outcome from the original run.",
    "reproduction_unattributed": "A new test failed, but its failing assertion was not located in a new test module.",
    "reproduction_skipped": "A new test was skipped or marked as an expected failure, so it observed nothing.",
    "not_reproduced": "Every new test passed on the original code.",
}


def reproduction(checks, results, baseline, paths):
    """Classify the one run of a reproduction: the original plus new test modules (paths), already approved and run.

    checks and results are the selected checks and their runs on that tree, in order; baseline maps a check name to its
    run on the original alone. Reproduced only when every run completed, a mandatory, non-hidden unittest discovery
    check collected the new tests, at least one new test failed with its AssertionError raised in a new test module, no
    new test raised another exception or failed to import, every test of the original kept its status, and every other
    check behaved as on the original. Anything else is the first of the typed outcomes in REPRODUCTION_OUTCOMES that
    applies. Pure: reads the recorded results only.
    """
    problems, tests, observed_by = {}, [], set()

    def problem(code, detail):
        problems.setdefault(code, detail[:600])

    for check, result in zip(checks, results):
        before = baseline.get(check.name)
        modules = sorted({m for m in (discovered_module(check, path) for path in paths) if m}) if _discovery(check.argv) else []
        if result["code"] is None or result.get("error") or not result.get("runner_invoked"):
            problem("reproduction_incomplete", f"{check.name} did not complete on the candidate: "
                    + (result.get("error") or "the runner reported no result"))
            continue
        outcomes = result.get("unittest_outcomes")
        complete = outcomes is not None and result.get("inventory_complete") and result.get("errors_attributed")
        if modules and not complete:
            problem("reproduction_incomplete", f"{check.name} did not report a complete unittest inventory. "
                    + result.get("inventory_diagnostic", ""))
            continue
        # Only a new module's own import failure is one. An original module that fails to import on the original as
        # well kept its result; one that no longer imports changed outcome, an unrelated failure, below.
        failed = sorted(key.partition("_FailedTest.")[2] for key in (outcomes if modules else ())
                        if key.partition("_FailedTest.")[2] in modules)
        if failed:
            problem("reproduction_import_error", f"{check.name} could not import " + ", ".join(failed[:6]))
            continue

        def new(key):
            return any(key.startswith(module + ".") for module in modules)

        earlier = (before or {}).get("unittest_outcomes")
        base_complete = (before is not None and before.get("code") is not None and not before.get("error")
                         and earlier is not None and before.get("inventory_complete"))
        if measures_inventory(check) and not base_complete:
            problem("reproduction_incomplete", f"{check.name} has no complete run of the original to compare with. "
                    + ((before or {}).get("error") or (before or {}).get("inventory_diagnostic", "")))
            continue
        if outcomes is not None and complete:
            if base_complete:
                changed = sorted({key for key, row in earlier.items() if outcomes.get(key, {}).get("status") != row["status"]}
                                 | {key for key in outcomes if key not in earlier and not new(key)})
            else:  # Nothing of the original to compare with: what is not new must pass.
                changed = sorted(key for key, row in outcomes.items() if not new(key) and row["status"] != "ok")
            if changed:
                problem("reproduction_unrelated_failure", f"{check.name}: " + ", ".join(changed[:8])
                        + (" changed from the original run" if base_complete else " did not pass"))
        elif before is not None and (before.get("code"), bool(before.get("error"))) != (result["code"], False):
            problem("reproduction_unrelated_failure", f"{check.name} exited {result['code']}; on the original it "
                    f"exited {before.get('code')}")
        elif before is None and result["code"] != 0:
            problem("reproduction_unrelated_failure", f"{check.name} exited {result['code']} and has no run of the "
                    "original to compare with")
        if not (modules and measures_inventory(check) and check.visibility != "hidden"):
            continue
        sites = result.get("assertion_sites") or {}
        for key in sorted(key for key in outcomes if new(key)):
            observed_by.add(check.name)
            site = next(([path, line] for path, line, _ in sites.get(key, ()) if path in paths), None)
            module = next(module for module in modules if key.startswith(module + "."))
            path = next(path for path in sorted(paths) if discovered_module(check, path) == module)
            tests.append({"check": check.name, "identity": key, "path": path, "status": outcomes[key]["status"],
                          "site": site})
    statuses = [row["status"] for row in tests]
    reproduced = [row for row in tests if row["status"] == "FAIL" and row["site"]]
    for code, applies in (
            ("reproduction_incomplete", "reproduction_incomplete" in problems),
            ("reproduction_import_error", "reproduction_import_error" in problems),
            ("reproduction_not_collected", not tests),
            ("reproduction_error", "ERROR" in statuses),
            ("reproduction_unrelated_failure", "reproduction_unrelated_failure" in problems),
            ("defect_reproduced", bool(reproduced)),
            ("reproduction_unattributed", "FAIL" in statuses),
            ("reproduction_skipped", any(status != "ok" for status in statuses))):
        if applies:
            break
    else:
        code = "not_reproduced"
    detail = problems.get(code, "")
    if code == "reproduction_not_collected":
        detail = "no new test identity was reported by a mandatory, visible unittest discovery check"
    elif code == "reproduction_error":
        detail = ", ".join(row["identity"] for row in tests if row["status"] == "ERROR")[:600]
    elif code == "reproduction_unattributed":
        detail = ", ".join(row["identity"] for row in tests if row["status"] == "FAIL")[:600]
    elif code == "reproduction_skipped":
        detail = ", ".join(f"{row['identity']} ({row['status']})" for row in tests if row["status"] != "ok")[:600]
    elif code == "defect_reproduced":
        detail = ", ".join(f"{row['identity']} at {row['site'][0]} line {row['site'][1]}" for row in reproduced)[:600]
    elif code == "not_reproduced":
        detail = ", ".join(row["identity"] for row in tests)[:600]
    return {"outcome": code, "reason": REPRODUCTION_OUTCOMES[code] + (" " + detail if detail else ""),
            "tests": tests[:50], "checks": sorted(observed_by)}


def assertion_values(source, line, block):
    """(expected, observed, message) of a failed direct equality assertion, each bounded, or None where unreadable.

    Read without running anything: the AssertionError line from the failure listing (block), and from the test's
    source the assertEqual call on the reported line. When exactly one of its two arguments is a literal, that
    literal is the expected value, and the observed value is the other side of the listing's "first != second".
    """
    message = next((text[len("AssertionError: "):].strip() for text in (block or "").splitlines()
                    if text.startswith("AssertionError: ")), None)
    message = message[:300] if message else None
    expected = observed = None
    try:
        module = bounded_parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError, TypeError):
        return expected, observed, message
    for node in ast.walk(module):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("assertEqual", "assertEquals") and len(node.args) == 2
                and node.lineno <= line <= getattr(node, "end_lineno", node.lineno)):
            continue
        literals = []
        for index, arg in enumerate(node.args):
            try:
                literals.append((index, ast.literal_eval(arg)))
            except (ValueError, TypeError, SyntaxError, RecursionError, MemoryError):
                pass
        if len(literals) == 1:
            index, value = literals[0]
            shown = repr(value)
            expected = shown[:300]
            if message and len(shown) <= 300:
                first, separator, second = message.partition(" != ")
                if separator and index == 1 and second == shown:
                    observed = first[:300]
                elif separator and index == 0 and first == shown:
                    observed = second[:300]
        break
    return expected, observed, message
