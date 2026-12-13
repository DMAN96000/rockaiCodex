"""Observe calls already made by an approved narrowed unittest run. Executed by the configured interpreter."""
import json
import os
import sys
from types import FunctionType, ModuleType
import unittest


def run(manifest, destination, argv):
    with open(manifest, encoding="utf-8") as stream:
        plan = json.load(stream)
    functions = {(os.path.abspath(path), line, name.rsplit(".", 1)[1]): name
                 for name, (path, line) in plan["functions"].items()}
    methods = {(os.path.abspath(test["file"]), test["cls"], test["method"]): (label, test["lines"], test["operation"])
               for label, test in plan["tests"].items()}
    examples = {(row["operation"], row["input"], row["expected"]) for row in plan["examples"]}
    # Results travel separately from project stdout. The monitor never imports or calls a requested function.
    equal = unittest.TestCase.assertEqual.__code__
    returns, observed = {}, {}

    def profile(frame, event, value):
        code = frame.f_code
        caller = frame.f_back
        if caller is None:
            return
        if event == "return":
            operation = functions.get((code.co_filename, code.co_firstlineno, code.co_name))
            if operation is None:
                return
            module_name, _, name = operation.rpartition(".")
            module = sys.modules.get(module_name)
            if type(module) is not ModuleType or frame.f_globals is not vars(module):
                return
            target = vars(module).get(name)
            if type(target) is not FunctionType or target.__code__ is not code:
                return
        elif event != "call" or code is not equal:
            return
        test = caller.f_code
        cls = type(caller.f_locals.get("self"))
        entry = methods.get((test.co_filename, cls.__name__, test.co_name))
        if entry is None:
            return
        label, (first, last), wanted = entry
        if not first <= caller.f_lineno <= last:
            return
        if event == "return":
            arg = frame.f_locals.get(code.co_varnames[0])
            if operation == wanted and type(arg) is str and len(arg) <= 512 and type(value) is str and len(value) <= 512:
                returns[caller] = (operation, arg, value)
        else:
            call = returns.pop(caller, None)
            actual, expected = frame.f_locals["first"], frame.f_locals["second"]
            if (call and type(actual) is str and type(expected) is str and actual is call[2]
                    and (call[0], call[1], expected) in examples):
                # Repeated discovery or more than one comparison cannot attest to one named assertion.
                observed[label] = (None if label in observed else
                                   dict(operation=call[0], input=call[1], actual=actual, expected=expected))

    # unittest's module entry runs TestProgram with module=None. Preserve its actual exit status and argv.
    sys.path[0] = os.getcwd()
    sys.argv = [os.path.join(os.path.dirname(unittest.__file__), "__main__.py"), *argv]
    sys.setprofile(profile)
    try:
        unittest.main(module=None)
    finally:
        sys.setprofile(None)
        with open(destination, "x", encoding="utf-8") as stream:
            json.dump({key: row for key, row in observed.items() if row is not None}, stream)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3:])
