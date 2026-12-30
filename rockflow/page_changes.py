"""Changes that alter only what a page shows, and what counts for them when RockFlow could not open the page.

A change to how a page looks or what a person clicks can be seen by that person. A calculation, a mapping, saved data or
what a click does behind the page cannot. The engine tells them apart from both versions' source, parsed and never run:
the request's words and the model's opinion do not decide it, and whatever is not on the short list below is logic. Logic
keeps every rule of proof it had.

Every step of the page's program must be the same, in the same order. Only this may differ: a button's name, tooltip and
look; the place of a button, or of an input whose name tells it apart, under the same words; the place of a caption that
says itself what its value is, also in a button's tooltip; new columns or containers for these; and in a style sheet the
values of _STYLES, while the text can still be read. New test files count as nothing only while no part of the program could
read them. That a check opened the page does not widen this: it shows that something changed, not all that did.

One thing counts only when a check opened both versions and saw it: a table, or a caption with a value, that stands elsewhere and shows
the same (see _moved and saw_move).
"""
import ast
import builtins
import json
import re
from collections import Counter
from pathlib import PurePosixPath

from .core import Stop, object_keys, text
from .dashboard.theme import contrast
from .verification import bounded_parse, test_module

NOT_OPENED = "page_reviewed"  # The owner's rule for page changes: passing tests and the independent review.
STYLE_SHEETS = (".css",)
# A request about these is about more than the page, also when it names a caption or a label.
WORKINGS = re.compile(r"\b(?:calculat|comput|formula|wrong|incorrect|bug|broken|fix(?:es|ed)?\b|data\b|value|total|sum\b|count|mapp|sav(?:e|es|ed|ing)\b)", re.I)
_HEADINGS = frozenset("title header subheader".split())
_WORDS = _HEADINGS | frozenset("caption text markdown write".split())
_OUTPUT = _WORDS | frozenset("divider info success warning error metric table dataframe code latex".split())
_RANKS = dict(title=0, header=1, subheader=2)
# What may move when RockFlow saw the move on the page, each with the arguments it may have.
_MOVES = dict(table=frozenset(), dataframe=frozenset("use_container_width hide_index height width column_order".split()), caption=frozenset())
_LAYOUT = frozenset("columns container".split())
_INPUTS = frozenset("checkbox toggle radio selectbox multiselect slider select_slider text_input text_area number_input "
                    "date_input time_input file_uploader".split())
_BUTTONS = frozenset("button download_button form_submit_button".split())
_LINK = re.compile(r"\]\s*[\[(:]|://|www\.|<|@|javascript:|&#", re.I)
# Arguments that change only how something looks. Any other argument belongs to the program.
_LOOKS = frozenset("use_container_width divider gap border vertical_alignment".split())
_CALLS = frozenset("len str round int float".split())
_METHODS = frozenset("strftime isoformat upper lower title strip".split())
_PLAIN = (ast.Name, ast.Constant, ast.JoinedStr, ast.FormattedValue, ast.BinOp, ast.UnaryOp, ast.operator, ast.unaryop,
          ast.expr_context)
_BLOCKS = ("body", "orelse", "handlers", "finalbody")
_EXITS = (ast.Return, ast.Raise, ast.Break, ast.Continue, ast.Assert, ast.Yield, ast.YieldFrom)
_GUARDS = frozenset("stop exit quit rerun switch auth authenticate authorize authorise login signin require required requires check "
                    "guard allow allowed permit permission permissions access verify validate ensure assert abort".split())
# In a style sheet: what may change, and to what.
_STYLES = re.compile(r"(?:color|background-color|font-weight|font-family|padding(?:-\w+)?|border(?:-(?:top|right|bottom|left))?(?:-(?:color|style|width|radius))?|border-radius)\Z")
_STYLE_VALUE = re.compile(r"(?:(?:#(?:[0-9a-f]{3}|[0-9a-f]{6})|[a-z][a-z-]*|[1-9]00|(?:\d|[1-3]\d)(?:\.\d+)?px|[0-2](?:\.\d+)?r?em|0|\"[\w -]+\"|'[\w -]+')(?:\s*,\s*|\s+|\Z))+\Z", re.I)


class _Unclear(Exception):
    pass


def _constant(node):
    return all(isinstance(part, (ast.Constant, ast.List, ast.Tuple, ast.UnaryOp, ast.unaryop, ast.expr_context))
               for part in ast.walk(node))


def _worded(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def _plain(node):
    """Whether reading this value cannot do anything: names, text and numbers put together, and a few pure calls."""
    if isinstance(node, ast.Call):
        if node.keywords or not all(map(_plain, node.args)):
            return False
        return (isinstance(node.func, ast.Name) and node.func.id in _CALLS
                or isinstance(node.func, ast.Attribute) and node.func.attr in _METHODS and _plain(node.func.value))
    return isinstance(node, _PLAIN) and all(map(_plain, ast.iter_child_nodes(node)))


def _still(node):
    return _plain(node) or isinstance(node, (ast.List, ast.Tuple)) and all(map(_still, node.elts)) or (
        isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("list", "sorted", "tuple")
        and len(node.args) == 1 and not node.keywords and isinstance(node.args[0], ast.Name))


def _names(node):
    return {part.id for part in ast.walk(node) if isinstance(part, ast.Name)}


def _normal(label):
    return re.sub(r"[\W_]+", " ", label).strip().casefold()


class _Page:
    """One version of a module: its program, and apart from it the few things on the page that may differ."""

    def __init__(self, source):
        self.module = bounded_parse(source)
        self.alias = self._streamlit()
        self.program = []  # Every step in order, without the names and tooltips of buttons and the places of controls.
        self.steps = []  # Of each step: (line, the names in it, whether it is a control that does nothing by itself, the statement).
        self.ends = []  # Of each step: whether it may end the page early: (it says so, it calls something that could).
        self.flow = []  # What is shown and the parts made for it, in order: dicts of kind, path, dump, where, at, moment, guards, line.
        self.sayings = []  # Texts that say themselves what their value is.
        self.controls = []  # Buttons and inputs, with their names and places.
        self.shown = []  # What the request's words are compared with.
        self.skip = frozenset()  # Rows of flow that are left out of a comparison: a table that moved, with the heading over it.
        self.moved = None
        self.layouts = {}
        self.defined, self.made = {}, Counter()
        if not self.alias:
            return
        self.bound = Counter(name for node in ast.walk(self.module) for name in _binds(node))
        self.arguments = {node.arg for node in ast.walk(self.module) if isinstance(node, ast.arg)}
        self.containers = self._containers()
        self.read = self._read()
        self._block(self.module.body, (), ())

    def _streamlit(self):
        """The one name this module gives Streamlit, or "" when it has none or the name or its parts mean anything else."""
        names = [name.asname or name.name for node in self.module.body if isinstance(node, ast.Import)
                 for name in node.names if name.name == "streamlit"]
        if len(names) != 1:
            return ""
        alias, bound = names[0], 0
        parts = {id(node.value) for node in ast.walk(self.module) if isinstance(node, ast.Attribute)}
        for node in ast.walk(self.module):
            if isinstance(node, ast.alias):
                if node.name == "*":
                    return ""
                bound += (node.asname or node.name.split(".")[0]) == alias
            elif (getattr(node, "arg", None) == alias and isinstance(node, ast.arg) or getattr(node, "name", None) == alias
                    or isinstance(node, ast.Name) and node.id == alias and not isinstance(node.ctx, ast.Load)
                    or isinstance(node, (ast.Global, ast.Nonlocal)) and alias in node.names):
                return ""
            elif isinstance(node, ast.Attribute) and not isinstance(node.ctx, ast.Load) and self._root(node) == alias:
                if not (isinstance(node.value, ast.Attribute) and node.value.attr == "session_state"):
                    return ""
            elif isinstance(node, ast.Name) and (node.id in ("setattr", "globals", "locals", "vars", "exec", "eval")
                                                 or node.id == alias and id(node) not in parts):
                return ""
            elif isinstance(node, ast.Attribute) and node.attr == "__dict__":
                return ""
        return alias if bound == 1 else ""

    @staticmethod
    def _root(node):
        while isinstance(node, ast.Attribute):
            node = node.value
        return node.id if isinstance(node, ast.Name) else ""

    def _read(self):
        """The names the program itself reads, beside what it only shows."""
        shown = set()
        for node in ast.walk(self.module):
            kind = self._call(node)[0]
            only = node.args if kind in _WORDS else [key.value for key in node.keywords if key.arg == "help"] if kind in _BUTTONS else []
            shown |= {id(part) for value in only for part in ast.walk(value)}
        return {node.id for node in ast.walk(self.module) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
                and id(node) not in shown} | {name for node in ast.walk(self.module) if isinstance(node, (ast.Global, ast.Nonlocal))
                                              for name in node.names}

    # ------------------------------------------------------------------ places
    def _containers(self):
        """Names that only ever hold a part of the page, such as the columns of st.columns(2)."""
        holding, self.containers = Counter(), set()
        while True:  # A column can be made inside another.
            holding = Counter(name for node in ast.walk(self.module) for name in self._held(node))
            found = {name for name, times in holding.items() if self.bound[name] == times}
            if found == self.containers:
                return found
            self.containers = found

    def _held(self, node):
        """The names this statement gives to parts of the page."""
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and self._call(node.value)[0] in _LAYOUT:
            target = node.targets[0]
            names = target.elts if isinstance(target, (ast.Tuple, ast.List)) else [target]
            return [name.id for name in names] if all(isinstance(name, ast.Name) for name in names) else []
        return []

    def _place(self, node):
        """The part of the page this expression is, or None."""
        if isinstance(node, ast.Name):
            return "" if node.id == self.alias else node.id if node.id in self.containers else None
        if isinstance(node, ast.Attribute) and node.attr == "sidebar" and isinstance(node.value, ast.Name) and node.value.id == self.alias:
            return "sidebar"
        return None

    def _call(self, node):
        """(what a direct Streamlit call shows, where) or ("", "")."""
        if self.alias and isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            place = self._place(node.func.value)
            if place is not None:
                return node.func.attr, place
        return "", ""

    def _inside(self, where, place):
        return where + ((place, self.made[place]),) if place else where

    def _use(self, names, path):
        """These parts of the page are there by now: made before, and not only in some other case."""
        for name in names & self.containers:
            if name not in self.defined or path[:len(self.defined[name])] != self.defined[name]:
                raise _Unclear(name)

    def _layout(self, node, path, where):
        """Names given to columns or a container. As many as the call makes, none of them squeezed away."""
        call, names = node.value, self._held(node)
        kind, place = self._call(call)
        if any(key.arg not in _LOOKS | {"spec"} or not _constant(key.value) for key in call.keywords) or not all(map(_constant, call.args)):
            raise _Unclear(node)
        made = [*call.args, *(key.value for key in call.keywords if key.arg == "spec")]
        size = 1
        if kind == "columns":
            spec = ast.literal_eval(made[0]) if len(made) == 1 else None
            size = spec if type(spec) is int else len(spec) if isinstance(spec, (list, tuple)) else 0
            several = isinstance(node.targets[0], (ast.Tuple, ast.List))
            if not 1 <= size <= 12 or several and size != len(names) or not several and size and kind == "columns" and names[0] in self.read:
                raise _Unclear(node)
            if type(spec) is not int and (not all(type(part) in (int, float) and part > 0 for part in spec) or min(spec) * 12 < max(spec)):
                raise _Unclear(node)
        elif made or isinstance(node.targets[0], (ast.Tuple, ast.List)):
            raise _Unclear(node)
        inside = self._inside(where, place)
        for at, name in enumerate(names):
            self.made[name] += 1
            self.defined[name] = path
            self.layouts[name, self.made[name]] = (kind, at, size, inside, path)
            self.flow.append(dict(kind="part", name=(name, self.made[name]), path=path, dump="", where=inside, moment=0, guards=0, heading=False, line=node.lineno))
        self._show(kind, call, inside, ())

    # ------------------------------------------------------------------ what is shown
    def _show(self, kind, node, where, parts):
        words = {part.value for value in parts for part in ast.walk(value) if _worded(part)}
        self.shown.append((kind, where, ast.dump(node), frozenset({kind, *words})))

    def _saying(self, node, path, line, where=None):
        """Keep a text that says itself what its value is, when it can be shown at another moment and still be the same."""
        if not isinstance(node, ast.JoinedStr) or not any(isinstance(part, ast.FormattedValue) for part in node.values):
            return False
        fixed = " ".join(str(part.value) for part in node.values if isinstance(part, ast.Constant))
        kept = [part for part in ast.walk(node) if isinstance(part, ast.Attribute) and self._session(part)]
        inner = {id(part) for item in kept for part in ast.walk(item)}
        bare = _swap(node, {id(item) for item in kept})
        names = {part.id for part in ast.walk(node) if isinstance(part, ast.Name) and id(part) not in inner} - _CALLS
        if (not re.search(r"[^\W\d_]{3}", fixed) or re.match(r"\s*(?:#|\*\*|__)", fixed) or _LINK.search(fixed) or not _plain(bare)
                or any(self.bound[name] != 1 or name in self.read or name in self.containers for name in names)):
            return False
        there = tuple(any(name in used for _, used, _, _ in self.steps) or name in self.arguments for name in sorted(names))
        # A value kept between two visits may be changed by any step that calls something.
        moment = sum(map(self._may_change, self._before(path))) if kept else 0
        self.sayings.append(dict(path=path, dump=ast.dump(node), there=there, moment=moment, words=_normal(fixed), line=line,
                                 where=where, at=len(self.flow), guards=self._guards(path), calls=self._guards(path, 1)))
        return True

    def _session(self, node):
        return (isinstance(node.value, ast.Attribute) and node.value.attr == "session_state"
                and isinstance(node.value.value, ast.Name) and node.value.value.id == self.alias)

    def _pressed(self, step):
        """Whether this step runs only in the moment a button is pressed."""
        return isinstance(step, ast.If) and not step.orelse and self._call(step.test)[0] == "button"

    def _restarts(self, step):
        last = step.body[-1] if self._pressed(step) and step.body else None
        return isinstance(last, ast.Expr) and self._call(last.value)[0] == "rerun"

    def _may_change(self, step):
        """Whether this step may change a value kept between visits: it calls something, or stores in more than a plain name."""
        if not self._restarts(step) and any(isinstance(part, (ast.Attribute, ast.Subscript)) and not isinstance(part.ctx, ast.Load)
                                            for part in ast.walk(step)):
            return True
        return not self._restarts(step) and any(
            isinstance(part, ast.Call) and not (self._call(part)[0] in _BUTTONS or isinstance(part.func, ast.Name) and part.func.id in _CALLS)
            for part in ast.walk(step) if not isinstance(step, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))

    def _guards(self, path, calls=0):
        """How many steps on the way here may end the page early, so that what follows shows only in some case. calls: also
        those that call something of the program's own, which may do so."""
        return sum(ends[calls] for (there, _), ends in zip(self.program, self.ends) if there == path[:len(there)])

    def _before(self, path):
        """The steps that ran before this place, without what is inside another branch or function."""
        return [step[3] for (there, _), step in zip(self.program, self.steps) if there == path[:len(there)]]

    def _guard(self, step):
        """(whether this step says that it may end the page early, whether it calls something that could)."""
        if isinstance(step, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)) or self._pressed(step):
            return False, False
        said = isinstance(step, ast.Expr) and isinstance(step.value, ast.Call) and not self._call(step.value)[0]
        calls = said or isinstance(step, (ast.With, ast.AsyncWith, ast.AsyncFor)) and not all(self._call(item.context_expr)[0] for item in getattr(step, "items", ()))
        for part in ast.walk(step):
            if isinstance(part, (*_EXITS, ast.Await)):
                return True, True
            if isinstance(part, ast.Call):
                name = part.func.attr if isinstance(part.func, ast.Attribute) else getattr(part.func, "id", "")
                if _GUARDS & set(name.lower().split("_")):
                    return True, True
                calls = calls or not (self._call(part)[0] or name in _CALLS and isinstance(part.func, ast.Name))
        return said, calls

    def _fix(self, node, dump, path, where, line, **more):
        """Something that must be shown the same. A control beside it that it does not read makes no difference to it."""
        plain, used = all(map(_plain, [*node.args, *(key.value for key in node.keywords)])), _names(node)
        moment = sum(1 for _, names, control, _ in self.steps if not control or used & names - {self.alias} or not plain)
        self.flow.append(dict(dict(kind="value", path=path, dump=dump, where=where, moment=moment, guards=self._guards(path), heading=False, line=line,
                                   calls=self._guards(path, 1), names=used - {self.alias} - _CALLS, still=plain, rows=True), **more))

    def _output(self, node, kind, path, where):
        self._show(kind, node, where, [*node.args, *(key.value for key in node.keywords)])
        looks = all(key.arg in _LOOKS and _constant(key.value) for key in node.keywords)
        if kind == "divider" and not node.args and looks:
            return
        if kind in _WORDS and looks and len(node.args) == 1:
            said = node.args[0]
            if _worded(said) and said.value.strip() and not _LINK.search(said.value):
                return self._fix(node, kind + ast.dump(said), path, where, node.lineno, kind="words", heading=True, title=kind == "title",
                                 rank=_RANKS.get(kind))
            if kind in ("caption", "text", "write") and self._saying(said, path, node.lineno, where):
                return
        said = ast.Call(func=ast.Name(id=kind, ctx=ast.Load()), args=node.args, keywords=node.keywords)  # Its place is kept beside it.
        self._fix(node, ast.dump(said), path, where, node.lineno, heading=kind in _HEADINGS or kind in ("markdown", "write") and isinstance(
            node.args[0] if node.args else None, ast.JoinedStr),
                  # What may be shown elsewhere once RockFlow saw it there: only read, and nothing done with it.
                  note=kind in ("caption", "text"), rows=kind not in ("caption", "text", "metric"), moves=self._moves(node, kind))

    @staticmethod
    def _moves(node, kind):
        if kind not in _MOVES or len(node.args) != 1 or not _plain(node.args[0]) or not _names(node.args[0]):
            return False
        words = " ".join(str(part.value) for part in ast.walk(node.args[0]) if isinstance(part, ast.Constant))
        # A caption without a word of its own is about what stands beside it.
        return (kind != "caption" or bool(re.search(r"[^\W\d_]{3}", words))) and all(
            key.arg in _MOVES[kind] and _constant(key.value) for key in node.keywords)

    def _bare(self, node, path, where):
        """This step without the names and tooltips of its buttons and the places of its controls, which are kept apart."""
        page = self

        class Controls(ast.NodeTransformer):
            def visit_Call(self, call):
                kind, place = page._call(call)
                if kind not in _BUTTONS | _INPUTS or any(isinstance(arg, ast.Starred) for arg in call.args):
                    return self.generic_visit(call)
                there = page._inside(where, place)
                page._show(kind, call, there, [*call.args[:1], *(key.value for key in call.keywords if key.arg in ("label", "help"))])
                given = next((key.value for key in call.keywords if key.arg == "label"), None)
                label = call.args[0] if call.args else given
                entry = dict(kind="button" if kind in _BUTTONS else "input", name=label.value if label is not None and _worded(label) else None,
                             where=there, line=call.lineno, tip="", path=path, at=len(page.flow), hidden=any(key.arg == "label_visibility" for key in call.keywords))
                page.controls.append(entry)
                args, keywords = list(call.args), []
                button = kind in _BUTTONS
                if button and entry["name"] is not None and _normal(entry["name"]) and not _LINK.search(entry["name"]):
                    args = args[1:] if call.args else args
                else:
                    entry["name"] = entry["name"] if not button else None
                for key in call.keywords:
                    if key.arg == "label" and button and entry["name"] is not None and not call.args:
                        continue
                    if key.arg == "help" and button and (_worded(key.value) and not _LINK.search(key.value.value)):
                        entry["tip"] = key.value.value
                        continue
                    if key.arg == "help" and button and page._saying(key.value, path, call.lineno):
                        continue
                    if _constant(key.value) and (key.arg == "use_container_width" or button and key.arg in ("type", "icon")):
                        continue
                    keywords.append(key)
                return ast.Call(func=ast.Name(id="streamlit." + kind, ctx=ast.Load()),
                                args=[self.visit(arg) for arg in args],
                                keywords=[ast.keyword(arg=key.arg, value=self.visit(key.value)) for key in
                                          sorted(keywords, key=lambda key: key.arg or "")])

        return Controls().visit(node)

    # ------------------------------------------------------------------ the program
    def _block(self, statements, path, where, documented=False):
        for at, node in enumerate(statements):
            if not at and documented and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue  # Streamlit shows any other text that stands alone.
            self._statement(node, path, where)

    def _statement(self, node, path, where):
        if isinstance(node, ast.Pass):
            return
        value = getattr(node, "value", None)
        blocks = [name for name in _BLOCKS if isinstance(getattr(node, name, None), list)]
        header = type(node)(**{name: ([] if name in blocks else part) for name, part in ast.iter_fields(node)})
        self._use({part.id for part in ast.walk(header) if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Load)}, path)
        if isinstance(node, ast.Expr):
            kind, place = self._call(value)
            if kind in _OUTPUT:
                return self._output(value, kind, path, self._inside(where, place))
        if self._held(node) and set(self._held(node)) <= self.containers:
            return self._layout(node, path, where)
        if isinstance(node, ast.With):
            places = [self._place(item.context_expr) for item in node.items]
            if all(places) and not any(item.optional_vars for item in node.items):
                for place in places:
                    where = self._inside(where, place)
                return self._block(node.body, path, where)
        bare = self._bare(_copy(header), path, where)
        kind = self._call(value)[0] if isinstance(node, (ast.Assign, ast.Expr)) else ""
        # A control whose arguments are only read does nothing a value beside it could show.
        control = kind in _INPUTS | _BUTTONS and all(map(_still, [*value.args, *(key.value for key in value.keywords)]))
        self.program.append((path, ast.dump(bare)))
        self.ends.append(self._guard(node))
        self.steps.append((node.lineno if hasattr(node, "lineno") else 1, _names(header), control, node))
        step = len(self.program)
        for name in blocks:
            self._block(getattr(node, name), path + ((step, name),), where,
                        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))


def _swap(node, gone):
    """This value with the parts in gone read as plain names."""
    if isinstance(node, ast.AST):
        if id(node) in gone:
            return ast.Name(id="kept", ctx=ast.Load())
        return type(node)(**{name: _swap(value, gone) for name, value in ast.iter_fields(node)})
    return [_swap(item, gone) for item in node] if isinstance(node, list) else node


def _binds(node):
    """The names this node gives a meaning."""
    if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
        return [node.id]
    if isinstance(node, ast.arg):
        return [node.arg]
    if isinstance(node, ast.alias):
        return [node.asname or node.name.split(".")[0]]
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.ExceptHandler) and node.name:
        return [node.name]
    return node.names if isinstance(node, (ast.Global, ast.Nonlocal)) else []


def _copy(node):
    if isinstance(node, ast.AST):
        made = type(node)(**{name: _copy(value) for name, value in ast.iter_fields(node)})
        for name in ("lineno", "col_offset"):
            if hasattr(node, name):
                setattr(made, name, getattr(node, name))
        return made
    return [_copy(item) for item in node] if isinstance(node, list) else node


def _tokens(words):
    from .ui_requests import _tokens as read  # The same reading of words as the requests'.
    return set().union(*(read(word) for word in words)) if words else set()


def _touched(before, after):
    """The words of what is shown differently: new, gone, elsewhere, or in another order to something else."""
    old, new = [row[:3] for row in before], [row[:3] for row in after]
    counts = Counter(old), Counter(new)
    changed = [row for row in [*before, *after] if counts[0][row[:3]] != counts[1][row[:3]]]
    common = [row for row in before if counts[0][row[:3]] == counts[1][row[:3]] == 1]
    at = {row[:3]: index for index, row in enumerate(after)}
    for index, row in enumerate(common):
        for other in common[index + 1:]:
            if at[other[:3]] < at[row[:3]]:
                changed += [row, other]
    return _tokens({word for row in changed for word in row[3]})


def _heading(page, entry):
    """The words this stands under: in its own part of the page, or where that part was made. The page's one title, which
    stands over everything, is none."""
    at, where = entry["at"], entry["where"]
    title = [n for n, row in enumerate(page.flow) if row.get("title")]
    while True:
        found = next((n for n in range(at - 1, -1, -1) if page.flow[n]["heading"] and page.flow[n]["where"] == where), None)
        if found is not None:
            return None if title == [found] else (sum(row["kind"] != "part" and n not in page.skip for n, row in enumerate(page.flow[:found])), page.flow[found]["dump"])
        if not where or where[-1][0] == "sidebar":
            return None
        at, where = next(n for n, row in enumerate(page.flow) if row.get("name") == where[-1]), where[:-1]


def _labelled(old, one, new, other):
    """Whether this moves into, out of or within a column or part of the page that shows something of its own, which may
    say what the column is for."""
    def inside(page, row):
        return [n for n, shown in enumerate(page.flow) if shown["kind"] != "part" and shown["where"] == row["where"] and row["where"] and n not in page.skip]

    was, now = inside(old, one), inside(new, other)
    return bool(was or now) and (one["where"] != other["where"] or sum(n < one["at"] for n in was) != sum(n < other["at"] for n in now))


def _kept_heading(old, one, new, other):
    """Whether this still stands under its heading, or under none on the page."""
    was, now = _heading(old, one), _heading(new, other)
    return was == now or now is None and all(row["path"] == other["path"][:len(row["path"])] or row["path"][:1] == other["path"][:1]
                                             for row in new.flow if row["heading"])


def _beside(page, entry):
    """Words right before or after this in its part of the page."""
    near = [*page.flow[max(entry["at"] - 1, 0):entry["at"]], *page.flow[entry["at"]:entry["at"] + 1]]
    return any(row["kind"] == "words" and not row["title"] and row["where"] == entry["where"] for row in near)


def _over(page, at):
    """The nearest heading of a higher rank over this row in its part of the page, the page's one title aside, or None."""
    row = page.flow[at]
    titles = sum(bool(one.get("title")) for one in page.flow)
    rank = row.get("rank")
    for one in reversed(page.flow[:at]):
        # Of a heading whose rank is not known, such as a bold text, it is assumed that it stands over this.
        over = rank is None or (one["rank"] < rank if one.get("rank") is not None else not one["dump"].startswith(("caption", "text")))
        if one["heading"] and one["where"] == row["where"] and over:
            return None if one.get("title") and titles == 1 else one["dump"]
    if row["where"] and row["where"][-1][0] != "sidebar":
        return _over(page, next(n for n, one in enumerate(page.flow) if one.get("name") == row["where"][-1]))
    return None


def _next_to(page, at, step):
    """What stands right after (1) or before (-1) this row in its part of the page, or None."""
    rows = page.flow[at + 1:] if step > 0 else reversed(page.flow[:at])
    return next((row for row in rows if row["kind"] != "part" and row["where"] == page.flow[at]["where"]), None)


def _noted(page, at):
    """Whether a unit or a note stands right after this row, which belongs to it."""
    row, following = page.flow[at], _next_to(page, at, 1)
    until = next((n for n, one in enumerate(page.flow) if one is following), len(page.flow))
    return bool(following and (following["kind"] == "words" and following.get("rank") is None or following.get("note"))) or any(
        at < said["at"] <= until and said["where"] == row["where"] for said in page.sayings)


def _handed(value):
    """The names whose rows this value may hand on without copying them."""
    if isinstance(value, ast.Name):
        return {value.id}
    if isinstance(value, ast.GeneratorExp):
        return _names(value)
    parts = (value.elts if isinstance(value, (ast.Tuple, ast.List)) else [value.body, value.orelse] if isinstance(value, ast.IfExp) else
             value.values if isinstance(value, ast.BoolOp) else value.args if isinstance(value, ast.Call) and getattr(value.func, "id", "") in (
                 "iter", "map", "filter", "zip", "enumerate", "reversed") else [value.value] if isinstance(value, (ast.NamedExpr, ast.Starred)) else [])
    return set().union(*map(_handed, parts))


def _same_data(page, one, other):
    """Whether these may read the same rows: the same name, or one that the program made of the other without copying it."""
    alike = {name: {name} for name in one | other}
    for *_, step in page.steps * 2:
        handed = _handed(step.value) if isinstance(step, (ast.Assign, ast.AnnAssign)) and step.value is not None else set()
        if handed:
            names = handed | {part.id for target in getattr(step, "targets", None) or [step.target] for part in ast.walk(target) if isinstance(part, ast.Name)}
            joined = set().union(*(alike.get(name, {name}) for name in names))
            alike.update({name: joined for name in joined})
    return any(alike[a] & alike[b] for a in one for b in other)


def _ends(page, path):
    """The last heading of each block around this place, which stands over whatever the page shows after that block. The one
    function that is the whole page, called once at its end, has nothing after it."""
    last = page.module.body[-1]
    last = last.body[0] if isinstance(last, ast.If) and len(last.body) == 1 and not last.orelse else last
    called = getattr(getattr(getattr(last, "value", None), "func", None), "id", None)
    found = []
    for depth in range(1, len(path) + 1):
        block = page.steps[path[depth - 1][0] - 1][3]
        if depth == 1 and isinstance(block, ast.FunctionDef) and block.name == called and not block.decorator_list and sum(
                isinstance(node, ast.Name) and node.id == called for node in ast.walk(page.module)) == 1:
            continue
        found.append(next((row["dump"] for row in reversed(page.flow) if row["heading"] and row["path"][:depth] == path[:depth]), None))
    return found


def _boxed(page, start, end, skip):
    """Whether a part of the page other than the sidebar lies between these rows and has a heading, which stands over what follows."""
    between = page.flow[min(start, end) + 1:max(start, end)]
    boxes = {row["name"] for row in between if row["kind"] == "part"} | {row["where"][-1] for row in between if row["where"]}
    return any(row["heading"] and n not in skip and row["where"] and row["where"][0][0] != "sidebar" and boxes & set(row["where"])
               and page.flow[start]["where"][:len(row["where"])] != row["where"] for n, row in enumerate(page.flow))


def _moved(old, new, held):
    """The one table or caption that stands elsewhere now, alone or with the heading right over it, and what it passed, or
    nothing when anything else about the page differs. It shows the same value, nothing that is
    computed or could change it lies between, it stands under its own heading or none, and so does all the rest. Yields
    (what moved and passed, its rows on both versions) for each way to read the change."""
    def rows(page):
        return [n for n, row in enumerate(page.flow) if row["kind"] != "part" or held(row["name"])]

    def same(row):
        return row["kind"], row["path"], row["dump"], row["where"], row["moment"], row["guards"], row.get("calls"), row.get("name")

    sides = rows(old), rows(new)
    if len(sides[0]) != len(sides[1]):
        return
    for here, one in enumerate(old.flow):
        there = [n for n, row in enumerate(new.flow) if row["dump"] == one["dump"]]
        if not one.get("moves") or len(there) != 1 or sum(row["dump"] == one["dump"] for row in old.flow) != 1:
            continue
        other = new.flow[there[0]]
        if any(one[name] != other[name] for name in ("path", "moment", "guards", "calls")):
            continue
        for block in (False, True):
            pairs = ([(here - 1, there[0] - 1)] if block else []) + [(here, there[0])]
            if min(pairs[0]) < 0:
                continue
            top = old.flow[pairs[0][0]], new.flow[pairs[0][1]]
            if block and not (top[0].get("rank") and top[0]["dump"] == top[1]["dump"] and top[0]["where"] == one["where"]
                              and top[1]["where"] == other["where"] == one["where"] and top[0]["path"] == one["path"] == top[1]["path"]
                              and all(top[0][name] == top[1][name] for name in ("moment", "guards", "calls"))):
                continue
            gone = frozenset(pair[0] for pair in pairs), frozenset(pair[1] for pair in pairs)
            left = [[n for n in side if n not in skip] for side, skip in zip(sides, gone)]
            if [same(old.flow[n]) for n in left[0]] != [same(new.flow[n]) for n in left[1]]:
                continue
            passed = [old.flow[a] for a, b in zip(*left) if (a < here) != (b < there[0])]
            if not passed and one["where"] == other["where"]:
                continue
            # Showing rows can use them up when they can be read only once. Text and figures put together from them do not.
            if any(row["kind"] != "part" and (not row["still"] or row["rows"] and one["rows"] and _same_data(old, row["names"], one["names"])) for row in passed):
                continue
            if _noted(old, here) or _noted(new, there[0]) or _ends(old, one["path"]) != _ends(new, one["path"]):
                continue
            # What it passed on either version.
            at = next((n for n in left[1] if n > there[0]), len(new.flow)), next((n for n in left[0] if n > here), len(old.flow))
            spot = [dict(zip(*left)).get(at[1], len(new.flow)), dict(zip(*reversed(left))).get(at[0], len(old.flow))]
            if _boxed(new, there[0], spot[0], gone[1]) or _boxed(old, here, spot[1], gone[0]):
                continue
            above = _over(old, pairs[0][0]), _over(new, pairs[0][1])
            # In a loop or a function what stands before it may be another round's or the caller's.
            if above[1] not in (None, above[0]) or above[0] != above[1] and one["path"]:
                continue
            near = None if block else _next_to(old, here, -1)
            if near and near["kind"] == "words" and not near["title"] and above[0] != above[1]:
                continue  # The words over it stay behind and would stand over something else.
            # A heading brought along must not come to stand over anything else, nor leave anything without its own.
            if any(_over(old, a) != _over(new, b) for a, b in zip(*left)):
                continue
            old.skip, new.skip = gone
            if _labelled(old, dict(one, at=here), new, dict(other, at=there[0])):
                old.skip = new.skip = frozenset()
                continue
            # Of two that changed places either may be the one the request names.
            yield [old.flow[here], *(old.flow[n] for n in gone[0]), *passed], gone
            old.skip = new.skip = frozenset()


def compare(before, after):
    """{"logic": why this change is more than what the page shows, or "", "touched": the words of what it shows differently,
    "moved": whether a table or a caption with a value moved, which counts only when RockFlow saw it (see saw_move)}."""
    try:
        old, new = _Page(before), _Page(after)
        logic = _logic(old, new)
    except (_Unclear, SyntaxError, ValueError, RecursionError, MemoryError):
        return dict(logic="its code could not be read as page code", touched=set(), moved=False)
    if logic:
        line, what = logic
        lines = after.splitlines()
        found = lines[line - 1].strip()[:80] if 0 < line <= len(lines) else ""
        return dict(logic=what + (f" at line {line}" + (f" ({found})" if found else "") if line else ""), touched=set(), moved=False)
    moved = {word for row in old.moved or () if row["kind"] != "part" for word in (*row["names"], row["dump"] if row["heading"] else "")}
    return dict(logic="", touched=_touched(old.shown, new.shown) | _tokens({word.replace("_", " ") for word in moved}), moved=bool(old.moved))


def _logic(old, new):
    """(line, why this is more than the page) or None."""
    if not new.alias or not old.alias:
        return 0, "it is not a Streamlit page RockFlow can read"
    if old.program != new.program:
        at = next((n for n, pair in enumerate(zip(old.program, new.program)) if pair[0] != pair[1]),
                  min(len(old.program), len(new.program)))
        return new.steps[at][0] if at < len(new.steps) else 0, "it changes a step of the program"
    known = {part for node in ast.walk(old.module) for part in (getattr(node, "id", None), getattr(node, "name", None), getattr(node, "arg", None))}
    if any(name not in old.layouts and (name[0] in known or hasattr(builtins, name[0])) for name in new.layouts):
        return 0, "a new part of the page takes a name that is in use"
    if any(new.layouts.get(name) != made for name, made in old.layouts.items()):
        return 0, "it changes or removes a column or part of the page"

    # Values, messages and words.
    def rows(page):
        return [(row["kind"], row["path"], row["dump"], row["where"], row["moment"], row.get("name"), row["line"]) for row in page.flow
                if row["kind"] != "part" or row["name"] in old.layouts]

    was, now = rows(old), rows(new)
    for one, other in zip(was, now):
        if one[:-1] != other[:-1]:
            found = None
            for moved, (old.skip, new.skip) in list(_moved(old, new, lambda name: name in old.layouts)):
                old.moved = moved
                problem = _others(old, new)
                if not problem:
                    return None
                found = found or problem
            old.moved = None
            return found or (other[-1], "a value, a message or words change or move")
    if len(was) != len(now):
        return 0, "a value, a message or words are added or taken away"
    return _others(old, new)


def _words_by(page, entry):
    """The plain words right before and right after this control in its part of the page. A heading is not one: see _kept_heading."""
    sides = reversed(page.flow[:entry["at"]]), page.flow[entry["at"]:]
    near = [next((row for row in side if row["kind"] != "part" and row["where"] == entry["where"]), None) for side in sides]
    return [row["dump"] if row and row["kind"] == "words" and row.get("rank") is None else None for row in near]


def _value_before(page, said):
    """The value this text stands right after, whose unit or note it may be, or None."""
    row = next((row for row in reversed(page.flow[:said["at"]]) if row["kind"] != "part" and row["where"] == said["where"]), None)
    return row["dump"] if row and row["kind"] == "value" else None


def _others(old, new):
    """The same for texts with a value in them and for controls, beside what is known to have moved."""
    # Texts that say themselves what their value is.
    def key(row):
        return row["path"], row["dump"], row["there"], row["moment"], row["calls"]

    keys = [Counter(map(key, page.sayings)) for page in (old, new)]
    if keys[0] != keys[1]:
        return 0, "a text with a value in it changes, or is shown at another moment"
    if list(map(key, old.sayings)) != list(map(key, new.sayings)) or [row["where"] for row in old.sayings] != [row["where"] for row in new.sayings]:
        if max(Counter(row["words"] for row in old.sayings).values(), default=0) > 1:
            return 0, "two texts use the same words for different values"
    for row in new.sayings:
        before = next(one for one in old.sayings if key(one) == key(row))
        if row["where"] is not None and (_heading(old, before) != _heading(new, row) or _labelled(old, before, new, row)):
            return row["line"], "a text moves away from the words above it, or under others"
        if old.moved and _value_before(old, before) != _value_before(new, row):
            return row["line"], "a text moves away from the value it stands beside, or to another"

    # Controls: the program already says that they are the same ones, in the same order.
    names = [[_normal(row["name"] or "") for row in page.controls] for page in (old, new)]
    if len(names[0]) != len(names[1]):
        return 0, "a control is added or taken away"
    for at, (one, other) in enumerate(zip(old.controls, new.controls)):
        places = [(row["where"], sum((shown["kind"] != "part" or shown["name"] in old.layouts) and n not in page.skip for n, shown in enumerate(page.flow[:row["at"]])))
                  for page, row in ((old, one), (new, other))]
        alike = one["name"] is None or not names[0][at] or one["hidden"] or max(names[0].count(names[0][at]), names[1].count(names[1][at])) > 1
        if old.moved and _words_by(old, one) != _words_by(new, other) or (old.moved or places[0] != places[1]) and not _kept_heading(old, one, new, other) or places[0] != places[1] and (
                alike or _labelled(old, one, new, other) or one["kind"] == "input" and (
                    _heading(old, one) != _heading(new, other) or _beside(old, one) or _beside(new, other))):
            return other["line"], "a control moves away from the words that say what it is for"
        if one["tip"] and not other["tip"]:
            return other["line"], "a tooltip is taken away"
        if names[0][at] != names[1][at] or (one["name"] or "") != (other["name"] or ""):
            lost = {word for n, name in enumerate(names[0]) if n != at for word in set(name.split()) - set(names[1][n].split())}
            if names[1].count(names[1][at]) > 1 or names[1][at] in names[0][:at] + names[0][at + 1:] or set(names[1][at].split()) & lost - set(names[0][at].split()):
                return other["line"], "a control takes the name or a word of another"
    return None


def _rules(source):
    """[(selector, property, value)] of a style sheet in order, or None when it cannot be read for certain."""
    if "\\" in source or source.count("/*") != source.count("*/") or any(re.search(r"/\*|\*/|[{};]", quoted) for line in source.splitlines()
                                                                           for quoted in re.findall(r"\"[^\"]*\"|'[^']*'", line)):
        return None
    source = re.sub(r"/\*.*?\*/", " ", source, flags=re.S)
    if "/*" in source or "*/" in source:
        return None
    found, inside, part = [], [], ""

    def declared():
        name, colon, value = part.partition(":")
        if part.strip():
            found.append((tuple(inside), name.strip().lower() if colon else part.strip(), " ".join(value.split())))

    for piece in re.split(r"([{};])", source):
        if piece == "{":
            inside.append(" ".join(part.split()))
            found.append((tuple(inside), "", "")) if part.strip().startswith("@") else None
        elif piece == "}":
            declared()
            if not inside:
                return None
            inside.pop()
        elif piece == ";":
            declared()
        else:
            part = piece
            continue
        part = ""
    if inside or part.strip():
        return None
    return found


def restyled(before, after, dark=False):
    """Whether two versions of a style sheet differ only in a few looks, with values that cannot hide or cover anything.
    dark: whether the project gives its pages a dark theme."""
    old, new = _rules(before), _rules(after)
    if old is None or new is None:
        return False

    def free(row):
        value = re.sub(r"\s*!important\Z", "", row[2])
        return bool(_STYLES.match(row[1]) and _STYLE_VALUE.match(value) and not re.search(
            r"transparent|inherit|unset|initial|revert|currentcolor|dings|symbol|marlett|barcode|code ?(?:39|128)|dingbat", value, re.I))

    colours = {}
    for rule, name, value in new:
        if name in ("color", "background-color"):
            colours.setdefault(rule, {})[name] = value.lower()
    return (old != new and [row[:2] for row in old] == [row[:2] for row in new]
            and all(one == other or free(one) and free(other) and one[2].endswith("!important") == other[2].endswith("!important") and "*" not in " ".join(one[0]) for one, other in zip(old, new))
            and not any(len(pair) == 2 and len(set(pair.values())) == 1 for pair in colours.values())
            and _legible(old, new, dark))


# The colour names a style sheet may change to. Another name cannot be told.
_COLOURS = dict(row.split(":") for row in (
    "black:#000000 white:#ffffff red:#ff0000 green:#008000 blue:#0000ff yellow:#ffff00 orange:#ffa500 purple:#800080 gray:#808080 grey:#808080 "
    "silver:#c0c0c0 maroon:#800000 olive:#808000 lime:#00ff00 aqua:#00ffff cyan:#00ffff teal:#008080 navy:#000080 fuchsia:#ff00ff magenta:#ff00ff "
    "brown:#a52a2a pink:#ffc0cb gold:#ffd700 crimson:#dc143c tomato:#ff6347 coral:#ff7f50 salmon:#fa8072 indigo:#4b0082 violet:#ee82ee ivory:#fffff0 "
    "beige:#f5f5dc khaki:#f0e68c tan:#d2b48c darkred:#8b0000 darkgreen:#006400 darkblue:#00008b darkorange:#ff8c00 darkgray:#a9a9a9 darkgrey:#a9a9a9 "
    "dimgray:#696969 dimgrey:#696969 lightgray:#d3d3d3 lightgrey:#d3d3d3 whitesmoke:#f5f5f5 lightblue:#add8e6 lightgreen:#90ee90 lightyellow:#ffffe0 "
    "forestgreen:#228b22 seagreen:#2e8b57 steelblue:#4682b4 royalblue:#4169e1 dodgerblue:#1e90ff slategray:#708090 firebrick:#b22222").split())
_SEEN_CONTRAST = 3  # What WCAG asks of large text and of controls. Less is hard to see for many people.
_PAGE = ("body", "html", ":root", ".stApp", "[data-testid=\"stApp\"]")


def _colour(value):
    """#rrggbb of a colour in any spelling read here, "" for none of its own, or None."""
    value = re.sub(r"\s*!important\Z", "", value.strip().lower())
    value = _COLOURS.get(value, value)
    if value in ("none", "transparent"):
        return ""
    if re.fullmatch(r"#[0-9a-f]{3}", value):
        value = "#" + "".join(digit * 2 for digit in value[1:])
    parts = re.fullmatch(r"rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", value)
    if parts and all(int(part) < 256 for part in parts.groups()):
        value = "#%02x%02x%02x" % tuple(map(int, parts.groups()))
    return value if re.fullmatch(r"#[0-9a-f]{6}", value) else None


def _painted(rows):
    """{the conditions a rule stands under, such as @media: {selector: {"color" or "background": its colour, or None when it cannot be told}}}."""
    given = {name: value for _, name, value in rows if name.startswith("--")}
    found, stays = {(): {}}, set()
    for rule, name, value in rows:
        if name not in ("color", "background", "background-color", "background-image") or not rule:
            continue
        variable = re.fullmatch(r"var\(\s*(--[\w-]+)\s*\)", value)
        colour = _colour(given.get(variable.group(1), "") or "?" if variable else value)
        firm, kind = value.endswith("!important"), "color" if name == "color" else "background"
        for selector in rule[-1].split(",") if colour != "" else ():
            key = rule[:-1], " ".join(selector.split())
            if firm or (key, kind) not in stays:
                found.setdefault(key[0], {}).setdefault(key[1], {})[kind] = colour
            if firm:
                stays.add((key, kind))
    return found


def _drawn(painted, when, selector, name):
    """This colour of what the selector picks: its own, that of what it is a kind of or stands in, or the page's. "" when none is said."""
    parts = [part for part in re.split(r"\s*[>+~]\s*|\s+", selector) if part]
    ways = [selector]
    for part in reversed(parts):
        plain = re.sub(r"::?[\w-]+(?:\([^)]*\))?", "", part)
        ways += [part, plain, *reversed(re.findall(r"[.#]?[\w-]+|\[[^\]]*\]", plain))]
    for way in [*ways, *_PAGE]:
        for rules in (painted.get(when, {}), painted[()]):
            if name in rules.get(way, ()):
                return rules[way][name]
    return ""


def _legible(old, new, dark):
    """Whether all text that stood out from its background still does, or does so no less, under every condition of the sheet."""
    before, after = _painted(old), _painted(new)
    # Text whose own background is not said may stand on one that changes, where it could be read only there.
    usual = "#000000" if dark else "#ffffff"
    for when, rules in after.items():
        for selector, drawn in rules.items():
            was, now = (painted.get(when, {}).get(selector, {}).get("background") for painted in (before, after))
            if was and now and was != now and any(
                    contrast(one["color"], usual) < _SEEN_CONTRAST <= contrast(one["color"], was) and contrast(one["color"], now) < _SEEN_CONTRAST
                    for texts in after.values() for name, one in texts.items() if one.get("color") and not _drawn(after, when, name, "background")):
                return False
    for when in after:
        for selector in {selector for rules in (after[when], after[()]) for selector in rules}:
            pairs = [[_drawn(painted, when, selector, name) for name in ("color", "background")] for painted in (before, after)]
            if pairs[0] == pairs[1]:
                continue
            both = ["#ffffff", "#000000"]
            seen = []
            for at in (0, 1):
                was, now, beside = pairs[0][at], pairs[1][at], pairs[1][1 - at]
                if was != now and not now:
                    return False  # Which colour it has now cannot be told.
                if beside == "":  # Said nowhere: black on white, or the other way round where the page is dark or only that could be seen.
                    usual = both[::-1] if dark else both
                    side = usual[0] if at == 0 else usual[1]
                    other = pairs[0][at]
                    if other and contrast(other, side) < _SEEN_CONTRAST:
                        side = usual[1] if at == 0 else usual[0]
                    seen.append([side])
                else:
                    seen.append([beside] if beside else both)  # Not known, such as a gradient: on either.
            for at in (0, 1):
                was, now = pairs[0][at], pairs[1][at]
                if was == now:
                    continue
                for side in seen[at]:
                    was_side = pairs[0][1 - at] or side
                    if contrast(now, side) < min(_SEEN_CONTRAST, contrast(was, was_side) if was else _SEEN_CONTRAST):
                        return False
    return True


# ---------------------------------------------------------------------- new files beside the page change
# What lists files in the folders below one, or runs what it finds there.
_SCANS = frozenset("walk fwalk rglob glob iglob walk_packages iter_modules discover copytree make_archive".split())
_LISTS = frozenset("iterdir listdir scandir".split())  # One folder alone.
_STARTS = frozenset("run call check_call check_output Popen".split())
_LISTERS = ("find", "ls-files", "unittest", "pytest", "ls", "grep", "rg", "tree")
_TEST_FOLDER = re.compile(r"(?:^|[/\\\\])tests(?:[/\\\\]|\Z)|^tests\.")


def _said(node):
    """The text of a constant or of constants added up, or None."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        parts = _said(node.left), _said(node.right)
        return None if None in parts else "".join(parts)
    return None


def _leaf(node):
    return node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""


def _elsewhere(text):
    """Whether files with this pattern or in this folder are plainly no test module: another suffix, or a named folder."""
    first, name = text.replace("\\", "/").split("/")[0], text.replace("\\", "/").rsplit("/", 1)[-1]
    return ".." not in text and (bool(re.search(r"\.(?!py\Z)[A-Za-z]\w*\Z", name)) or bool(re.fullmatch(r"[\w-]+", first)) and first != "tests")


def _reaches(source, path, new):
    """Whether this program names a new test module or its folder, or goes through folders where it could find it."""
    module, apart = bounded_parse(source), "tests" in PurePosixPath(new).parts[:-1]
    names, docs, bound = (PurePosixPath(new).name, PurePosixPath(new).stem), set(), {}
    parts = set(PurePosixPath(new).parts[:-1])
    for node in ast.walk(module):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            docs.add(node.value)
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            bound.setdefault(node.targets[0].id, []).append(node.value)

    known = {alias.asname: alias.name for node in ast.walk(module) if isinstance(node, ast.ImportFrom) for alias in node.names if alias.asname}
    joins = frozenset("Path PurePath join joinpath str resolve absolute abspath".split())
    # Where a text is a path or a part of one: beside "/", or given to what joins, opens or lists paths.
    placed = {id(part) for node in ast.walk(module) for part in (
        [node.left, node.right] if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) else
        [*node.args, *(key.value for key in node.keywords)] if isinstance(node, ast.Call) and _leaf(node.func) in joins | _SCANS | _LISTS | {"open", "chdir", "append", "insert"} else [])}
    placed |= {id(value) for values in bound.values() for value in values}

    def spelled(value):
        """The texts this path is put together from. What only leads to one, such as a setting's name, is none."""
        text = _said(value)
        if text is not None:
            return [text]
        if isinstance(value, ast.Name):
            return spelled(bound[value.id][0]) if len(bound.get(value.id, ())) == 1 and not any(
                isinstance(part, ast.Name) and part.id == value.id for part in ast.walk(bound[value.id][0])) else []
        if isinstance(value, ast.BinOp):
            return spelled(value.left) + spelled(value.right)
        if isinstance(value, ast.JoinedStr):
            return [text for part in value.values for text in spelled(part.value if isinstance(part, ast.FormattedValue) else part)]
        if isinstance(value, ast.Call) and _leaf(value.func) in joins:
            return [text for part in [*value.args, *([value.func.value] if isinstance(value.func, ast.Attribute) else [])] for text in spelled(part)]
        return []

    def named(value):
        """Whether this folder is plainly another one: the texts it is put together from name one, and not its."""
        said = [text for text in spelled(value) if text]
        return any(map(_elsewhere, said)) and not any(".." in text or parts & set(re.split(r"[/\\\\]", text)) for text in said)

    alone = 0
    for node in ast.walk(module):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for name in [alias.name for alias in node.names] + [getattr(node, "module", None) or ""]:
                if name.split(".")[0] == "tests" or names[1] in name.split("."):
                    return True
        text = None if node in docs else _said(node)
        if text and (_TEST_FOLDER.search(text) and not re.search(r"\s", text) and (text != "tests" or id(node) in placed) or re.split(r"[/\\\\]", text)[-1] in names):
            return True
        kind = known.get(_leaf(node.func), _leaf(node.func)) if isinstance(node, ast.Call) else ""
        if kind in _STARTS and any(_said(part) in _LISTERS for part in ast.walk(node)) or kind in ("system", "popen") and re.search(
                rf"\b(?:{'|'.join(_LISTERS)})\b", " ".join(filter(None, map(_said, ast.walk(node))))):
            return True  # Another program goes through the folders, or runs the tests.
        if kind not in _SCANS | _LISTS:
            continue
        owner = node.func.value if isinstance(node.func, ast.Attribute) else None
        given = [*node.args, *(key.value for key in node.keywords)]
        if kind == "walk" and owner is not None and not (isinstance(owner, ast.Name) and owner.id == "os") and not node.args and not any(
                isinstance(part, ast.Name) and part.id in ("Path", "__file__") for one in (owner, *bound.get(getattr(owner, "id", ""), ())) for part in ast.walk(one)):
            continue  # The parts of a mail, not the files of a folder.
        if isinstance(owner, ast.Name) and owner.id == "ast":
            continue
        if kind in ("copytree", "make_archive"):  # What is copied, not where to.
            given = node.args[:1] if kind == "copytree" else node.args[2:]
            given += [key.value for key in node.keywords if key.arg in ("src", "root_dir", "base_dir")]
            owner = None
        pattern = next((_said(arg) for arg in node.args[:1] if kind in ("glob", "iglob", "rglob")), None)
        if pattern and _elsewhere(pattern):
            continue  # Another kind of file.
        if any(map(named, [*given, *([owner] if owner is not None and not (isinstance(owner, ast.Name) and owner.id in ("os", "glob", "pkgutil")) else [])])):
            continue
        if apart and (kind in _LISTS or pattern and kind != "rglob" and not re.search(r"[*?\]][^/]*/|\*\*", pattern)):
            alone += 1  # What is right in that folder. The new test is in one below it.
            continue
        return True
    # Going on into the folders it found.
    return alone > 1 or alone == 1 and any(_leaf(node) in ("is_dir", "isdir") for node in ast.walk(module))


def _within_reach(repo, old, new, tree):
    """A new file of the candidate that its program could find, as (path, why), or None.

    Both versions are given the same new files, so no check of the page would show what else they change. A page change
    therefore brings nothing but test modules, with their made-up data written in them, and the program may not know them."""
    added = sorted(path for path in new if path not in old)
    for path in added:
        parts, parent = PurePosixPath(path).parts[:-1], PurePosixPath(path).parent
        if not (test_module(path) and str(new[path]).startswith("100") and (
                "tests" in parts or any(test_module(one) and PurePosixPath(one).parent == parent for one in old))):
            return path, "is new and no test module. Made-up data for a check of the page belongs in the check itself"
    if not added:
        return None
    sources, imported = {}, set()
    for path in sorted(new):
        if path in added or not path.endswith(".py") or "tests" in PurePosixPath(path).parts[:-1] or PurePosixPath(path).name in ("setup.py", "conftest.py", "noxfile.py"):
            continue
        try:
            sources[path] = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=300001).decode("utf-8")
            if not test_module(path):
                imported |= {part for node in ast.walk(bounded_parse(sources[path])) if isinstance(node, (ast.Import, ast.ImportFrom))
                             for name in [alias.name for alias in node.names] + [getattr(node, "module", None) or ""] for part in name.split(".")}
        except (Stop, UnicodeError, SyntaxError, ValueError, RecursionError):
            return added[0], f"is new, and the program could find it ({path} could not be read)"
    for path, source in sources.items():
        # The project's own tests are not its program, unless the program uses a module that is named like one.
        if (not test_module(path) or PurePosixPath(path).stem in imported) and any(_reaches(source, path, one) for one in added):
            return added[0], f"is new, and the program could find it ({path})"
    args = [part for path in added for part in ("-e", PurePosixPath(path).name)]
    for path in repo.git("grep", "-I", "-l", "-z", "-F", *args, tree, ok=(0, 1)).decode("utf-8", "replace").split("\0"):
        path = path.partition(":")[2]
        if path and not path.endswith(".py"):
            return added[0], f"is new, and the program could find it (named in {path})"
    return None


def _dark(repo, tree):
    """Whether the project's Streamlit settings give its pages a dark theme."""
    try:
        said = repo.git("cat-file", "blob", tree + ":.streamlit/config.toml", max_stdout=100001).decode("utf-8")
    except (Stop, UnicodeError):
        return False
    page = re.search(r"^\s*(?:theme\.)?backgroundColor\s*=\s*[\"'](#[0-9a-fA-F]{6})[\"']", said, re.M)
    return contrast(page.group(1).lower(), "#ffffff") > contrast(page.group(1).lower(), "#000000") if page else bool(
        re.search(r"^\s*(?:theme\.)?base\s*=\s*[\"']dark[\"']", said, re.M))


def sort(repo, base, tree, paths):
    """compare() for a whole candidate. New test files are not the program while nothing in it could read them; any other
    file that is not plainly the page is logic."""
    touched, files, old, new, moved = set(), [], repo.entries(base), repo.entries(tree), False
    dark = None
    for path in sorted(paths):
        if path not in old and (test_module(path) or "tests" in PurePosixPath(path).parts[:-1]):
            continue  # A new test, looked at below. One that was there is the project's.
        files.append(path)
        style = path.lower().endswith(STYLE_SHEETS)
        if not (style or path.endswith(".py")) or path not in old or path not in new or not (
                str(old[path]) == str(new[path]) and str(old[path]).startswith("100")):
            return dict(logic=f"{path} is not only page code", touched=set())
        try:
            before, after = (repo.git("cat-file", "blob", rev + ":" + path, max_stdout=300001).decode("utf-8") for rev in (base, tree))
        except (Stop, UnicodeError):
            return dict(logic=f"{path} could not be read", touched=set())
        if style:
            if dark is None:
                dark = _dark(repo, tree)
            if not restyled(before, after, dark):
                return dict(logic=f"{path} changes more than the values of colours, borders, padding and fonts, or text there could no longer be read", touched=set())
            continue
        found = compare(before, after)
        if found["logic"]:
            return dict(logic=f"{path}: {found['logic']}", touched=set())
        if found["moved"] and moved:
            return dict(logic=f"{path}: more than one table or caption moves", touched=set())
        touched |= found["touched"]
        moved = moved or found["moved"]
    reached = _within_reach(repo, old, new, tree)
    if reached:
        return dict(logic=" ".join(reached), touched=set())
    return dict(logic="" if files else "it changes nothing outside the tests", touched=touched, moved=moved)


# ---------------------------------------------------------------------- the independent review
REVIEW = (
    "This project has no registered UI check, so RockFlow relies on your reading of this page change. page_change.opened "
    "says whether the declared checks in page_change.checks ran on the original and on this candidate and observed the page. Return page_findings: "
    "{\"shows_request\":true or false,\"page_only\":true or false,\"evidence\":\"what in the diff, and in the check when "
    "there is one, shows it\",\"steps\":[{\"do\":\"what to open or click\",\"expect\":\"what should happen\"}]}. "
    "shows_request is true only when this candidate does what the request asks on the page and, when the page was opened, the "
    "check observes exactly the requested part and would fail without the change. page_only is true only when nothing the "
    "owner cannot see on the page changed: no calculation, data, mapping, saved value or effect of a click. When unsure, "
    "answer false. steps, one to eight, tell the owner in everyday words how to try the change in the running app, including "
    "the clicks that must still do what they did. A wrong check is a finding: block, and say what it should observe.")


REVIEW_MOVE = (" A table or a text with a value moved here. page_only is true only when it shows the same value as before, stands under the "
               "heading it belongs to, and nothing else came to stand under another heading. It is "
               "false too when the check does not read \"shown\" from that table or text itself on the opened page.")


def read_findings(value):
    """The reviewer's account of a page change, or Stop when it does not say what was assessed."""
    object_keys(value, ("shows_request", "page_only", "evidence", "steps"))
    if type(value["shows_request"]) is not bool or type(value["page_only"]) is not bool:
        raise Stop("page_findings says true or false for shows_request and page_only.")
    if len(text(value["evidence"], "Page finding evidence", 2000).split()) < 4:
        raise Stop("page_findings.evidence must say what was assessed, not only a verdict.")
    if not isinstance(value["steps"], list) or not 1 <= len(value["steps"]) <= 8:
        raise Stop("page_findings.steps lists one to eight things to try.")
    for step in value["steps"]:
        object_keys(step, ("do", "expect"))
        text(step["do"], "Step", 300)
        text(step["expect"], "Expected result", 300)
    return value


MOVED = "a table or a text with a number moves, and that counts only when RockFlow opened the page and saw it move"
MOVED_STEP = "Look at what moved. Expect: it stands under the right heading and shows the current numbers"
MOVED_CHECK = (
    "This change moves a table or a text that shows a value. Observe exactly that: report {\"location\": the parts of the page in "
    "order, or the heading it stands under, \"shown\": what the moved table or text displays}, name it in \"control\" with the request's "
    "words, and declare the same two keys as \"expected\", without \"original\". On both versions \"shown\" must be the same, and "
    "\"location\" must differ.")


def _says(value):
    """Whether this reported value says anything: a text, a number, or a list or mapping that holds one."""
    if isinstance(value, (list, dict)):
        return any(map(_says, value.values() if isinstance(value, dict) else value))
    return bool(value.strip()) if isinstance(value, str) else type(value) in (int, float)


def _observed(row):
    """Whether the record of a declared check still says that it ran on both versions, and the page showed what it expects."""
    before, after = row["baseline"], row["candidate"]
    return after["status"] == "ok" and after["reported"] == "displayed" and before["status"] in ("ok", "FAIL", "ERROR") and (
        row["outcome"] != "demonstrated" or before["status"] == "FAIL" and before["reported"] == "displayed")


def saw_move(rows):
    """Whether a declared check saw something at another place on the two versions, showing the same. That it looked at what
    moved is for the independent review to say."""
    for row in rows.values():
        if row.get("outcome") != "demonstrated" or not _observed(row):
            continue
        shown = [row[side]["displayed"] for side in ("baseline", "candidate")]
        if all(isinstance(one, dict) and sorted(one) == ["location", "shown"] and _says(one["location"]) and _says(one["shown"]) for one in shown):
            place, value = ([json.dumps(one[name], sort_keys=True) for one in shown] for name in ("location", "shown"))
            if place[0] != place[1] and value[0] == value[1]:
                return True
    return False


def steps(value):
    return [f"{row['do'].rstrip('. ')}. Expect: {row['expect']}" for row in value["steps"]]


def _agreed(review):
    if (review or {}).get("verdict") != "pass" or "page_findings" not in review:
        return None
    found = read_findings(review["page_findings"])
    return found if found["shows_request"] and found["page_only"] else None


def confirm(proof, plan, review, base, tree):
    """Count this page change when the passed review confirmed it. Whether it does.

    plan: what the engine established before the review: opened, whether a declared check observed the requested part on
    both versions. The change is one of the page alone either way."""
    found = _agreed(review)
    if not found:
        return False
    record = dict(base=base, tree=tree, opened=plan["opened"], steps=steps(found))
    if plan.get("moved"):
        record.update(moved=True, steps=[MOVED_STEP, *steps(found)])
    request = (proof.get("ui_behavior") or {}).get("request")
    if request:
        request["status"] = "verified"
        request["reason"] = "The independent review confirmed it. " + ("" if plan["opened"] else NOT_SEEN)
        request.pop("items", None)
    if proof.get("ui_behavior"):
        proof["ui_behavior"].pop("blocker", None)
    if plan["opened"]:
        proof.update(status="ui_behavior_demonstrated", reason_code="ui_check_reviewed", request_coverage="independent_review",
                     reason="The page was opened on the original and on the candidate with the same made-up data, and showed what "
                            "you asked for. The separate review confirmed that this check shows your request.")
    else:
        proof.update(status=NOT_OPENED, reason_code="page_not_opened", request_coverage="independent_review",
                     reason=NOT_SEEN + " The tests pass, the change alters only what the page shows, and the separate review "
                                       "agrees with it. Please try it yourself.")
    proof["page_change"] = record
    return True


NOT_SEEN = "RockFlow did not open the page for this change."


def settled(state):
    """Whether the recorded confirmation is about this base, candidate and review. A damaged record settles nothing."""
    try:
        proof = state["proof_of_fix"]
        record, tree = proof["page_change"], state["candidate_tree"]
        attempt = state["attempts"][-1]
        found = _agreed(attempt["review"])
        rows = (proof.get("ui_behavior") or {}).get("observations") or {}
        if record["opened"]:
            seen = bool(rows) and all(row["outcome"] in SEEN and _observed(row) for row in rows.values()) and (not record.get("moved") or saw_move(rows))
        else:
            seen = all(row["outcome"] in ("skipped", "kept") for row in rows.values()) and not record.get("moved")
        return (bool(tree) and (record["base"], record["tree"]) == (state["base"], tree) == (state["base"], attempt["tree"])
                and proof["status"] == ("ui_behavior_demonstrated" if record["opened"] else NOT_OPENED) and seen
                and found is not None and record["steps"] == [MOVED_STEP] * bool(record.get("moved")) + steps(found) and not proof.get("incomplete"))
    except (Stop, AttributeError, KeyError, IndexError, TypeError):
        return False


# Outcomes of a declared check that ran on both versions and observed what it declares.
SEEN = ("demonstrated", "introduced", "moved", "kept")
