"""Changes that alter only what a page shows, and what counts for them when RockFlow could not open the page.

A change to how a page looks or what a person clicks can be seen by that person. A calculation, a mapping, saved data or
what a click does behind the page cannot. The engine tells them apart from both versions' source, parsed and never run:
the request's words and the model's opinion do not decide it, and whatever is not on the short list below is logic. Logic
keeps every rule of proof it had.

Every step of the page's program must be the same, in the same order. Only this may differ: a button's name, tooltip and
look; the place of a button, or of an input whose name tells it apart, under the same words; the place of a caption that
says when something happened (_WHEN), also in a button's tooltip; new columns or containers for these; and in a style sheet the
values of _STYLES, while the text can still be read. New test files count as nothing only while no part of the program could
read them. That a check opened the page does not widen this: it shows that something changed, not all that did.
"""
import ast
import builtins
import io
import posixpath
import re
import tokenize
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
_LAYOUT = frozenset("columns container".split())
_INPUTS = frozenset("checkbox toggle radio selectbox multiselect slider select_slider text_input text_area number_input "
                    "date_input time_input file_uploader".split())
_BUTTONS = frozenset("button download_button form_submit_button".split())
_LINK = re.compile(r"\]\s*[\[(:]|://|www\.|<|@|javascript:|&#", re.I)
# Arguments that change only how something looks. Any other argument belongs to the program.
# Words that say when something happened. Any other value may be a number, and nothing in the source tells them apart.
_WHEN = re.compile(r"(?:last|latest) (?:refresh|update|check|load|sync|sav)(?:e?d|e|ing)?(?: (?:at|on))?|(?:last )?(?:refreshed|updated|checked|loaded|synced|"
                   r"saved|imported) (?:at|on)")
_TIMES = frozenset("time date day when at now stamp timestamp last latest refresh refreshed update updated check checked load loaded sync synced save saved imported modified".split())
_COUNTS = frozenset("count sum mean median nunique size min max len total".split())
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
        self.dividers = []  # How much was shown before each line across the page.
        self.sayings = []  # Texts that say themselves what their value is.
        self.controls = []  # Buttons and inputs, with their names and places.
        self.shown = []  # What the request's words are compared with.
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

    def _passed(self):
        """How many steps so far may show something themselves. A button and what a press of it does may go to another place."""
        controls = [control or self._pressed(node) for _, _, control, node in self.steps]
        return sum(not control and not any(controls[step - 1] for step, _ in path) for control, (path, _) in zip(controls, self.program))

    def _saying(self, node, path, line, where=None):
        """Keep a text that says when something happened, with its one value last, when it can be shown elsewhere and still be the same."""
        if not isinstance(node, ast.JoinedStr) or [isinstance(part, ast.FormattedValue) for part in node.values][:3] not in ([False, True], [False, True, False]):
            return False
        if len(node.values) > 2 and str(node.values[2].value).strip() not in ("", ".") or len(node.values) > 3 or not _WHEN.fullmatch(
                " ".join(str(node.values[0].value).lower().replace(":", " ").split())) or not self._moment(node.values[1]):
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

    def _moment(self, part):
        """Whether this value may be a time: its name says so, or that of a value kept between visits, and nothing in the source
        shows a number or words of its own."""
        value, form = part.value, "".join(str(one.value) if isinstance(one, ast.Constant) else "?" for one in part.format_spec.values) if part.format_spec else ""
        if part.conversion != -1 or form and not re.fullmatch(r"(?=.*%)(?:%[aAbBcdHIjmMpSxXyYzZ]|[-/.:, T])+", form):
            return False
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and value.func.attr in ("strftime", "isoformat"):
            value = value.func.value
        kept = isinstance(value, ast.Attribute) and self._session(value)
        name = value.attr if kept else getattr(value, "id", "")
        if not name or not _TIMES & set(name.lower().split("_")) or not kept and self.bound[name] != 1:
            return False
        return all(self._timed(*given) for node in ast.walk(self.module) for given in self._given(node, name, kept))

    def _given(self, node, name, kept):
        """[(value or None when it cannot be told, annotation)] of what this node gives the name, or the value kept between visits."""
        def named(target):
            if not kept:
                return isinstance(target, ast.Name) and target.id == name and not isinstance(target.ctx, ast.Load)
            return isinstance(target, ast.Attribute) and target.attr == name and self._session(target) or isinstance(target, ast.Subscript) and (
                isinstance(target.value, ast.Attribute) and target.value.attr == "session_state")

        if isinstance(node, ast.arg) and not kept and node.arg == name:
            return [(ast.Attribute(), node.annotation)]
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            inner = [part for target in targets if isinstance(target, (ast.Tuple, ast.List)) for part in target.elts]
            return [(node.value, getattr(node, "annotation", None))] * any(map(named, [*targets, *inner]))
        others = [getattr(node, "target", None), *(item.optional_vars for item in getattr(node, "items", ()) if isinstance(item, ast.withitem))]
        return [(None, None)] * any(named(part) for other in others if other is not None for part in ast.walk(other))

    def _timed(self, value, annotation):
        """Whether the source leaves it open that this is a time: read from elsewhere, not counted, chosen or put together here."""
        def number(note):
            return note is not None and bool({getattr(part, "id", getattr(part, "attr", "")) for part in ast.walk(note)} & {"int", "float", "Decimal"})

        if number(annotation):
            return False
        if isinstance(value, ast.Subscript):
            return isinstance(value.value, (ast.Name, ast.Attribute, ast.Call))
        if isinstance(value, ast.Call):
            called = value.func.attr if isinstance(value.func, ast.Attribute) else getattr(value.func, "id", "")
            return bool(called) and not (hasattr(builtins, called) and isinstance(value.func, ast.Name) or called in _COUNTS or self._call(value)[0]) and not any(
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == called and number(node.returns) for node in ast.walk(self.module))
        return isinstance(value, ast.Attribute) or isinstance(value, ast.Constant) and (value.value is None or isinstance(value.value, str) and not value.value)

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
        self.flow.append(dict(dict(kind="value", path=path, dump=dump, where=where, moment=moment, guards=self._guards(path), heading=False, line=line), **more))

    def _output(self, node, kind, path, where):
        self._show(kind, node, where, [*node.args, *(key.value for key in node.keywords)])
        looks = all(key.arg in _LOOKS and _constant(key.value) for key in node.keywords)
        if kind == "divider" and not node.args and looks:
            self.dividers.append((len(self.flow), self._passed()))
            return
        if kind in _WORDS and looks and len(node.args) == 1:
            said = node.args[0]
            if _worded(said) and said.value.strip() and not _LINK.search(said.value):
                return self._fix(node, kind + ast.dump(said), path, where, node.lineno, kind="words", heading=True, title=kind == "title")
            if kind in ("caption", "text", "write") and self._saying(said, path, node.lineno, where):
                return
        said = ast.Call(func=ast.Name(id=kind, ctx=ast.Load()), args=node.args, keywords=node.keywords)  # Its place is kept beside it.
        self._fix(node, ast.dump(said), path, where, node.lineno, heading=kind in _HEADINGS or kind in ("markdown", "write") and isinstance(
            node.args[0] if node.args else None, ast.JoinedStr))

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
            return None if title == [found] else (sum(row["kind"] != "part" for row in page.flow[:found]), page.flow[found]["dump"])
        if not where or where[-1][0] == "sidebar":
            return None
        at, where = next(n for n, row in enumerate(page.flow) if row.get("name") == where[-1]), where[:-1]


def _labelled(old, one, new, other):
    """Whether this moves into, out of or within a column or part of the page that shows something of its own, which may
    say what the column is for."""
    def inside(page, row):
        return [n for n, shown in enumerate(page.flow) if shown["kind"] != "part" and shown["where"] == row["where"] and row["where"]]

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


def compare(before, after):
    """{"logic": why this change is more than what the page shows, or "", "touched": the words of what it shows differently}."""
    try:
        old, new = _Page(before), _Page(after)
        logic = _logic(old, new)
    except (_Unclear, SyntaxError, ValueError, RecursionError, MemoryError):
        return dict(logic="its code could not be read as page code", touched=set())
    if logic:
        line, what = logic
        lines = after.splitlines()
        found = lines[line - 1].strip()[:80] if 0 < line <= len(lines) else ""
        return dict(logic=what + (f" at line {line}" + (f" ({found})" if found else "") if line else ""), touched=set())
    return dict(logic="", touched=_touched(old.shown, new.shown))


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
            return other[-1], "a value, a message or words change or move"
    if len(was) != len(now):
        return 0, "a value, a message or words are added or taken away"
    lines = [Counter((sum(row["kind"] != "part" or row["name"] in old.layouts for row in page.flow[:at]), steps) for at, steps in page.dividers)
             for page in (old, new)]
    if lines[0] - lines[1] and lines[1] - lines[0]:  # Lines may be added or taken away. Otherwise something went to the other side of one.
        return 0, "a value, a message or words move across a line that divides the page"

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

    # Controls: the program already says that they are the same ones, in the same order.
    names = [[_normal(row["name"] or "") for row in page.controls] for page in (old, new)]
    if len(names[0]) != len(names[1]):
        return 0, "a control is added or taken away"
    for at, (one, other) in enumerate(zip(old.controls, new.controls)):
        places = [(row["where"], sum(shown["kind"] != "part" or shown["name"] in old.layouts for shown in page.flow[:row["at"]]))
                  for page, row in ((old, one), (new, other))]
        alike = one["name"] is None or not names[0][at] or one["hidden"] or max(names[0].count(names[0][at]), names[1].count(names[1][at])) > 1
        if places[0] != places[1] and (
                alike or _labelled(old, one, new, other) or not _kept_heading(old, one, new, other) or one["kind"] == "input" and (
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
_SCANS = frozenset("walk fwalk rglob glob iglob walk_packages iter_modules discover copytree make_archive dircmp loadTestsFromName loadTestsFromNames".split())
_LISTS = frozenset("iterdir listdir scandir".split())  # One folder alone.
_STARTS = re.compile(r"run|call|check_call|check_output|Popen|getoutput|getstatusoutput|system|popen|startfile|spawn\w*|exec[lv]\w*|posix_spawnp?|fork\w*|"
                     r"create_subprocess_\w+|subprocess_(?:exec|shell)")
_STARTERS = frozenset("subprocess os pty asyncio pexpect sh".split())
_LOADS = frozenset("import_module __import__ run_path run_module spec_from_file_location SourceFileLoader find_spec find_module exec eval".split())
_BY_PATH = {name: at for at, names in enumerate(("run_path execfile", "spec_from_file_location SourceFileLoader")) for name in names.split()}  # Which argument is the path.
_ASKS = frozenset("exists isdir isfile is_dir is_file lexists stat lstat access getmtime getsize open read_text read_bytes mkdir makedirs".split())
_JOINS = frozenset("Path PurePath join joinpath str resolve absolute abspath realpath normpath expanduser fspath as_posix".split())
_UP = frozenset("parent parents dirname".split())
_FINDERS = frozenset("pytest nose coverage compileall zipapp filecmp modulefinder git pygit2 dulwich".split())
# Questions of Git that say nothing about the files that are there, with the options that keep them so.
_QUIET_GIT = frozenset("rev-parse describe branch config remote log".split())
_QUIET_OPTION = re.compile(r"[^-].*|--?|-\d+|-[nvaC]|--(?:format|pretty|oneline|abbrev|abbrev-ref|abbrev-commit|short|always|tags|dirty|long|show-current|verify|get|get-url|"
                           r"show-toplevel|is-inside-work-tree|git-dir|date|first-parent|reverse|max-count|since|until|author|decorate|no-decorate|list|all|exact-match|merges|no-merges)(?:=.*)?")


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


def _folders(text):
    return [part for part in re.split(r"[/\\]", text) if part not in ("", ".")]


class _Program:
    """What one module of the program could find out about a new test module, at path new. fresh: the folders that are new with it.

    reaches: it names the module or its tests folder as a path, or lists folders, starts something or loads code that is not
    plainly elsewhere. Whatever cannot be told counts as that. mentions: it has such a name as a plain text, which is harmless
    unless some module of the program (asks) opens, lists or asks about a path that cannot be told. loads: the modules it loads."""

    def __init__(self, module, path, new, fresh):
        self.path, self.new = path, PurePosixPath(new)
        self.own = set(self.new.parts[:-1])
        self.names = {"tests", self.new.name, self.new.stem} | set(fresh)
        # Among other files, or with a folder that is new too, it shows in a listing of one folder. Below tests/ it does not.
        self.beside = "tests" not in self.own or PurePosixPath(path).parent == self.new.parent or bool(fresh)
        self.reaches = self.mentions = self.asks = False
        self.loads = set()
        self.nodes = list(ast.walk(module))
        self.bound, count, self.modules, self.origin = {}, Counter(), {}, {}
        for node in self.nodes:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                self.bound[node.targets[0].id] = node.value
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                count[node.id] += 1
            elif isinstance(node, ast.arg):
                count[node.arg] += 1
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                self._import(node)
        # A name with one value in the whole module. Any other may stand for anything.
        self.bound = {name: value for name, value in self.bound.items() if count[name] == 1 and name not in self.modules and name not in self.origin}
        self.known, self.ups = {}, {}
        self._read()

    def _import(self, node):
        if isinstance(node, ast.Import):
            for alias in node.names:
                self.modules[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
            said = [alias.name for alias in node.names]
        else:
            origin = node.module or ""
            for alias in node.names:
                self.origin[alias.asname or alias.name] = (origin, alias.name)
            said = [name for name in (origin, *((origin + "." if origin else "") + alias.name for alias in node.names)) if name]
            if any(alias.name == "*" for alias in node.names) and origin.split(".")[0] in ("os", "glob", "subprocess", "shutil", "pathlib"):
                self.reaches = True
        for name in said:
            parts = name.split(".")
            self.loads |= {".".join(parts[:n]) for n in range(1, len(parts) + 1)}
            self.reaches = self.reaches or bool({"tests", self.new.stem} & set(parts)) or parts[0] in _FINDERS

    def _path(self, node):
        """(the texts this path is put together from, whether they are all of it)."""
        if id(node) not in self.known:
            self.known[id(node)] = ((), False)  # Until it is read: a name that leads to itself cannot be told.
            texts, whole = self._put(node)
            self.known[id(node)] = tuple(dict.fromkeys(texts))[:50], whole and len(set(texts)) <= 50
        return self.known[id(node)]

    def _put(self, node):
        text = _said(node)
        if text is not None:
            return (text,), True
        if isinstance(node, ast.Name):
            return self._path(self.bound[node.id]) if node.id in self.bound else ((), node.id == "__file__")
        parts = None
        if isinstance(node, ast.JoinedStr) or isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            # One text, with a star for each piece of it that cannot be told.
            found = [self._path(part.value if isinstance(part, ast.FormattedValue) else part) for part in (
                node.values if isinstance(node, ast.JoinedStr) else (node.left, node.right))]
            return ("".join("/".join(texts) if whole else "*" for texts, whole in found)[:4000],), all(whole for _, whole in found)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            parts = [node.left, node.right]
        elif isinstance(node, (ast.Attribute, ast.Subscript)):
            inner = node.value
            if isinstance(node, ast.Attribute) and node.attr == "__path__" and isinstance(inner, ast.Name):
                module = self.modules.get(inner.id) or ".".join(filter(None, self.origin.get(inner.id, ())))
                return ((module.replace(".", "/"),), True) if module else ((), False)
            if isinstance(node, ast.Subscript) and not (isinstance(inner, ast.Attribute) and inner.attr == "parents") or isinstance(
                    node, ast.Attribute) and node.attr not in _UP:
                return (), False
            return (), self._path(inner)[1]  # The folder above: what named a folder below says nothing about it.
        elif isinstance(node, ast.Call):
            kind, owner = _leaf(node.func), node.func.value if isinstance(node.func, ast.Attribute) else None
            if kind == "dirname" and len(node.args) == 1:
                return (), self._path(node.args[0])[1]
            if kind in ("cwd", "getcwd") and not node.args:
                return (), True
            if kind in _JOINS and not node.keywords:
                named = isinstance(owner, ast.Attribute) and owner.attr == "path" or isinstance(owner, ast.Name) and (
                    owner.id in self.modules or owner.id in self.origin and owner.id not in ("Path", "PurePath"))
                parts = [*([owner] if owner is not None and not named and _leaf(owner) not in ("Path", "PurePath") else []), *node.args]
        if parts is None:
            return (), False
        found = [self._path(part) for part in parts]
        return [text for texts, _ in found for text in texts], all(whole for _, whole in found)

    def _climbs(self, node, seen=()):
        """How many folders up this path goes from where it starts."""
        if id(node) in self.ups:
            return self.ups[id(node)]
        self.ups[id(node)], up = 99, 0  # Until it is read.
        for part in ast.walk(node):
            if isinstance(part, ast.Attribute) and part.attr == "parent" or isinstance(part, ast.Call) and _leaf(part.func) == "dirname":
                up += 1
            elif isinstance(part, ast.Subscript) and _leaf(part.value) == "parents":
                up += part.slice.value + 1 if isinstance(part.slice, ast.Constant) and isinstance(part.slice.value, int) and part.slice.value >= 0 else 99
            elif isinstance(part, ast.Name) and part.id in self.bound and part.id not in seen and len(seen) < 20:
                up += self._climbs(self.bound[part.id], (*seen, part.id))
        self.ups[id(node)] = min(up, 99)
        return self.ups[id(node)]

    def _away(self, node):
        """Whether this path is plainly in a folder that is none of the new module's: it names one, and nothing leads out of it."""
        texts, _ = self._path(node)
        if self._climbs(node) > len(PurePosixPath(self.path).parts):
            return False  # Above the project, where its own folder has a name that cannot be told.
        folders = [part for text in texts for part in _folders(text)]
        return (any(re.fullmatch(r"\w[\w-]*(?:\.\w+)*", folder) for folder in folders) and not any(text.startswith(("/", "\\", "~")) or ":" in text for text in texts)
                and ".." not in " ".join(texts) and not set(folders) & (self.own | self.names)
                and not any(_leaf(part) in ("pardir", "curdir", "home") for part in ast.walk(node)))

    def _other_files(self, node):
        """Whether what this pattern finds has another suffix than a module."""
        while _said(node) is None:  # The last part of it.
            if isinstance(node, ast.Name) and node.id in self.bound and not any(isinstance(part, ast.Name) for part in ast.walk(self.bound[node.id])):
                node = self.bound[node.id]
            elif isinstance(node, ast.BinOp):
                node = node.right
            elif isinstance(node, ast.JoinedStr) and node.values:
                node = node.values[-1]
            elif isinstance(node, ast.Call) and _leaf(node.func) in _JOINS and node.args:
                node = node.args[-1]
            else:
                return False
        return bool(re.search(r"\.(?!py)[A-Za-z]\w*\Z", _said(node)))

    def _hit(self, text):
        """Whether this text has the new module's name or its tests folder's as one of its parts."""
        if "://" in text or re.search(r"\s", text) and not re.fullmatch(r"[a-z\d_./,;\s-]+", text):  # An address, or words to read.
            return False
        return (bool(self.names & set(re.split(r"[/\\\s,.;:]+", text))) or self.new.name in text or _folders(text)[-1:] == ["test_"])

    def _read(self):
        docs = {id(node.value) for node in self.nodes if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)}
        docs |= {id(part) for node in self.nodes if isinstance(node, ast.Subscript) for part in ast.walk(node.slice)}  # A column, or a key.
        docs |= {id(node.args[0]) for node in self.nodes if isinstance(node, ast.Call) and _leaf(node.func) == "get" and node.args}
        called = {id(node.func) for node in self.nodes if isinstance(node, ast.Call)}
        # Where a module of the standard library is only asked for something of its own, or asked about.
        used = {id(node.value) for node in self.nodes if isinstance(node, ast.Attribute)}
        used |= {id(node.args[0]) for node in self.nodes if isinstance(node, ast.Call) and _leaf(node.func) in ("getattr", "hasattr") and node.args}
        for node in self.nodes:
            text = None if id(node) in docs else node.arg if isinstance(node, ast.keyword) else _said(node)
            if text and self._hit(text):
                self.mentions = True
                self.reaches = self.reaches or not re.search(r"\s", text) and bool(re.search(r"[/\\]|\.py\Z|\Atests\.\w", text))
            if text and re.fullmatch(r"[\w./-]+\.py", text):  # A page or a script by its path.
                self.loads |= _candidates(text)
            if isinstance(node, ast.Attribute) and id(node) not in called and self._capable(node):
                self.reaches = True  # Kept under another name, so where it is used cannot be told.
            if isinstance(node, ast.Attribute) and id(node) not in called and node.attr in ("exists", "isdir", "isfile", "is_dir", "is_file", "lexists"):
                self.asks = True
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and id(node) not in used and self.modules.get(node.id, "").split(".")[0] in (
                    "os", "subprocess", "glob", "shutil", "importlib", "runpy", "pty"):
                self.reaches = True  # Likewise the whole library.
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and id(node) not in called and node.id in self.origin and self._capable(node):
                self.reaches = True
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) or isinstance(node, ast.Call) and _leaf(node.func) in _JOINS | {"chdir"}:
                put = [node] if isinstance(node, ast.BinOp) else node.args
                self.reaches = self.reaches or any(self.names & set(_folders(text)) for one in put for text in self._path(one)[0])
            if isinstance(node, ast.Call):
                self._call(node)

    def _origin(self, owner):
        """The library this name stands for: that of os.path, of "import x as y" and of "from x import y". "" for anything else."""
        if not isinstance(owner, ast.Name):
            return ""
        origin = self.origin.get(owner.id, ("", ""))[0]
        return self.modules.get(owner.id) or (origin if origin in ("os", "importlib", "asyncio") else "")

    def _capable(self, node):
        name, owner = _leaf(node), node.value if isinstance(node, ast.Attribute) else None
        if owner is None:
            origin, name = self.origin[name]
        else:
            origin = self._origin(owner)
        origin = origin.split(".")[0]
        return owner is not None and name in ("rglob", "iterdir", "listdir", "scandir") or name in _SCANS | _LISTS and origin in ("", "os", "glob", "pkgutil", "shutil") and (owner is None or bool(origin)) or name in _LOADS and (
            origin in ("importlib", "runpy", "builtins")) or origin in _STARTERS and origin != "asyncio" and bool(_STARTS.fullmatch(name))

    def _call(self, node):
        owner = node.func.value if isinstance(node.func, ast.Attribute) else None
        kind = _leaf(node.func)
        origin = self._origin(owner) if owner is not None else ""
        if owner is None and kind in self.origin:
            origin, kind = self.origin[kind]
        origin = origin.split(".")[0]
        library = bool(origin) or isinstance(owner, ast.Attribute) and owner.attr == "path"
        given = [*node.args, *(key.value for key in node.keywords)]
        if kind == "getattr" and any(_said(arg) is None and _leaf(node.args[0]) in ("os", "subprocess", "importlib", "glob", "shutil") or
                                     _said(arg) in _SCANS | _LISTS | _LOADS for arg in node.args[1:2]):
            self.reaches = True
        elif kind in _LOADS:
            self._load(node, kind, owner)
        elif _STARTS.fullmatch(kind) and (origin in _STARTERS or _leaf(owner) in ("subprocess", "loop")) and not (origin == "asyncio" and kind == "run"):
            words = list(node.args[0].elts) if node.args and isinstance(node.args[0], (ast.List, ast.Tuple)) else []
            if [_said(word) for word in words[:2]] == ["git", "-C"]:
                del words[1:3]
            said = [_said(word) for word in words[:2]]
            # Another program may go through the folders, or run the tests. Of those that do not, a few of Git's are known.
            self.reaches = self.reaches or not (len(said) == 2 and said[0] == "git" and said[1] in _QUIET_GIT and all(
                _said(word) is not None and _QUIET_OPTION.fullmatch(_said(word)) for word in words))
        elif kind == "chdir" and not (given and self._path(given[0]) == ((), True)):
            self.reaches = True  # What "." is from here on cannot be told.
        elif kind == "writepy" or kind in ("contents", "is_resource") and origin == "importlib" or kind == "main" and origin == "unittest" or kind == "add" and "tarfile" in self.loads and not any(map(self._away, node.args[:1])):
            self.reaches = True
        elif kind in _SCANS | _LISTS and not (kind == "walk" and origin == "ast") and not (
                kind == "walk" and owner is not None and not node.args and not node.keywords and "email" in {name.split(".")[0] for name in self.loads}):
            self._list(node, kind, owner, library)
        elif kind in _ASKS:
            paths = given[:1] if library or owner is None else [owner]
            if any(self.names & {part for text in self._path(path)[0] for part in _folders(text)} for path in paths):
                self.reaches = True
            self.asks = self.asks or any(not self._path(path)[1] and not self._away(path) for path in paths)

    def _load(self, node, kind, owner):
        """Code loaded by a name or from a path, or run from a text."""
        if kind in ("exec", "eval"):
            self.reaches = self.reaches or owner is None and not (node.args and _said(node.args[0]) is not None)
            return
        by_path, at = kind in _BY_PATH, _BY_PATH.get(kind, 0)
        names = {"name", "mod_name", "path_name", "location", "path"}
        given = [*node.args[at:at + 1], *(key.value for key in node.keywords if key.arg in names)][:1]
        if not given:
            self.reaches = True
            return
        said = _said(given[0])
        if said is not None:
            module = re.sub(r"\.py\Z", "", said).replace("/", ".") if by_path else said
            parts = module.strip(".").split(".")
            self.loads |= {".".join(parts[:n]) for n in range(1, len(parts) + 1)}
            self.reaches = self.reaches or bool(self.names & set(parts))
            return
        if by_path:
            self.reaches = self.reaches or not self._away(given[0])
            return
        texts, _ = self._path(given[0])
        first = re.match(r"(\w+)\.", texts[0]) if isinstance(given[0], (ast.JoinedStr, ast.BinOp)) and texts else None
        # Of f"plugins.{name}" the package is known, and it has no tests of its own that are new.
        self.reaches = self.reaches or not (first and not {first[1]} & (self.own | self.names))

    def _list(self, node, kind, owner, library):
        """A listing of folders is harmless when it is plainly elsewhere, finds other files, or is of one known folder that has nothing new in it."""
        given = [*node.args, *(key.value for key in node.keywords if key.arg in ("top", "path", "pathname", "root_dir", "start_dir", "src", "base_dir", "pattern"))]
        pattern = None
        if kind in ("glob", "iglob", "rglob"):
            pattern = next(iter([*node.args[:1], *(key.value for key in node.keywords if key.arg in ("pattern", "pathname"))]), None)
            if pattern is not None and self._other_files(pattern):
                return
            given = [one for one in given if one is not pattern]
        if kind == "copytree":  # What is copied, not where to.
            given = given[:1]
        elif kind == "make_archive":
            given = [*node.args[2:], *(key.value for key in node.keywords if key.arg in ("root_dir", "base_dir"))]
        elif kind in ("walk", "fwalk", "listdir", "scandir", "iter_modules", "walk_packages", "discover"):
            given = given[:1]
        if owner is not None and not library and kind in ("glob", "rglob", "iterdir", "walk"):
            given = [owner]
        if pattern is not None and (library or owner is None) and self._away(pattern) or any(map(self._away, given)):
            return
        texts, whole = self._path(pattern) if pattern is not None else ((), True)
        one = kind in _LISTS or pattern is not None and kind != "rglob" and not re.search(r"[*?\]][^/]*/|\*\*", "/".join(texts))
        known = whole and all(self._path(path)[1] for path in given)
        folders = {part for path in [*given, *([pattern] if pattern is not None else [])] for text in self._path(path)[0] for part in _folders(text)}
        if not (one and known and not self.beside and not folders & (self.own | self.names)):
            self.reaches = True


def _candidates(path):
    """The names under which a program could load this module, whatever folder it looks in."""
    parts = tuple(part for part in PurePosixPath(re.sub(r"\.py\Z", "", path)).parts if part not in ("..", "/"))
    parts = parts[:-1] if parts[-1:] == ("__init__",) else parts
    return {".".join(parts[at:]) for at in range(len(parts))}


def _within_reach(repo, old, new, tree, changed):
    """A new file of the candidate that its program could find, as (path, why), or None. changed: the files of the page change itself.

    Both versions are given the same new files, so no check of the page would show what else they change. A page change
    therefore brings nothing but test modules, with their made-up data written in them, and the program may not know them.
    What the program is: every module but the project's tests, and those of them that the program could load."""
    added = sorted(path for path in new if path not in old)
    for path in added:
        parts, parent = PurePosixPath(path).parts[:-1], PurePosixPath(path).parent
        if not (test_module(path) and "pages" not in parts and str(new[path]).startswith("100") and (  # Streamlit shows every module in pages/.
                "tests" in parts or any(test_module(one) and PurePosixPath(one).parent == parent for one in old))):
            return path, "is new and no test module. Made-up data for a check of the page belongs in the check itself"
    if not added:
        return None

    def read(path):
        return repo.git("cat-file", "blob", tree + ":" + path, max_stdout=300001)

    def parsed(path):
        data = read(path)
        return bounded_parse(data.decode(tokenize.detect_encoding(io.BytesIO(data).readline)[0]))

    unread = (Stop, UnicodeError, SyntaxError, ValueError, RecursionError, MemoryError)

    def apart(path):
        """Whether this is one of the project's tests, or what they are run with. A page whose name only looks like a test's is not."""
        one = PurePosixPath(path)
        if path in changed or "pages" in one.parts[:-1]:
            return False
        if "tests" in one.parts[:-1] or one.name in ("setup.py", "conftest.py", "noxfile.py"):
            return True
        return test_module(path) and bool(re.search(rb"^\s*(?:async\s+)?def test|\b(?:unittest|pytest)\b", read(path), re.M))

    def held(path, why=""):
        return added[0], "is new, and the program could find it (" + path + why + ")"

    modules, linked = [path for path in sorted(new) if path not in added and path.endswith(".py")], set()
    for path in sorted(new):
        mode = str(new[path])
        if mode.startswith("160"):
            return held(path, " is another repository")
        if mode.startswith("120"):
            try:
                target = posixpath.normpath(posixpath.join(posixpath.dirname(path), read(path).decode("utf-8").strip()))
            except (Stop, UnicodeError):
                target = "."
            if target == "." or any(one == target or one.startswith(target + "/") for one in added):
                return held(path)
            linked |= {one for one in modules if one == target or one.startswith(target + "/")}
            modules = [one for one in modules if one != path]
        elif mode == "100755" and not PurePosixPath(path).suffix:
            try:
                if re.match(rb"#![^\n]*python", read(path)):
                    modules.append(path)
            except Stop:
                return held(path, " could not be read")
    # A file of the tests that the project's settings start, such as a command in pyproject.toml.
    helpers = {path: re.sub(r"\.py\Z", "", path[path.rindex("tests/"):]) for path in modules if "tests/" in path and not test_module(path)
               and PurePosixPath(path).name not in ("__init__.py", "conftest.py")}
    if helpers:
        args = [part for name in sorted({form for one in helpers.values() for form in (one, one.replace("/", "."))}) for part in ("-e", name)]
        for found in repo.git("grep", "-I", "-l", "-z", "-F", *args, tree, ok=(0, 1)).decode("utf-8", "replace").split("\0"):
            found = found.partition(":")[2]
            if found and PurePosixPath(found).suffix.lower() in ("", ".toml", ".cfg", ".json", ".service", ".conf") and not found.startswith("."):
                try:
                    said = read(found).decode("utf-8")
                except (Stop, UnicodeError):
                    return held(found, " could not be read")
                linked |= {path for path, name in helpers.items() if name in said or name.replace("/", ".") in said}
    fresh = {}
    for path in added:
        folders = [one for one in PurePosixPath(path).parents if str(one) != "."]
        fresh[path] = {one.name for one in folders if not any(other.startswith(str(one) + "/") for other in old)}
    try:
        waiting = [path for path in modules if path in linked or not apart(path)]
    except Stop:
        return held("a module", " could not be read")
    seen, plain = set(), {name for path in waiting for name in _candidates(path)}
    mentions = asks = ""
    if any("tests" in names for names in fresh.values()):  # The project's first such folder: its settings may list the name.
        for found in repo.git("grep", "-I", "-l", "-z", "-w", "-F", "-e", "tests", tree, ok=(0, 1)).decode("utf-8", "replace").split("\0"):
            found = found.partition(":")[2]
            if PurePosixPath(found).suffix.lower() in (".json", ".yaml", ".yml", ".ini", ".cfg", ".toml", ".csv", ".txt") and not found.startswith(".") and (
                    PurePosixPath(found).name not in ("pyproject.toml", "setup.cfg", "tox.ini", "pytest.ini", "package.json")):
                mentions = found
    while waiting:
        path = waiting.pop(0)
        if path in seen:
            continue
        seen.add(path)
        loads = set()
        try:
            module = parsed(path)
            for one in added:
                found = _Program(module, path, one, fresh[one])
                if found.reaches:
                    return held(path)
                loads |= found.loads
                mentions, asks = mentions or path * found.mentions, asks or path * found.asks
        except unread:
            return held(path, " could not be read")
        if mentions and asks:
            return held(mentions if mentions == asks else f"{mentions} names it or its folder, and {asks} asks for a path that cannot be told")
        # A module among the tests that is loaded by its name alone is part of the program, and so is what it loads.
        waiting += [one for one in modules if one not in seen and loads & _candidates(one) and (test_module(one) or not loads & _candidates(one) & plain)]
    args = [part for path in added for part in ("-e", PurePosixPath(path).name)]
    for path in repo.git("grep", "-I", "-l", "-z", "-F", *args, tree, ok=(0, 1)).decode("utf-8", "replace").split("\0"):
        path = path.partition(":")[2]
        if path and not path.endswith(".py"):
            return held("named in " + path)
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
    touched, files, old, new = set(), [], repo.entries(base), repo.entries(tree)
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
        touched |= found["touched"]
    reached = _within_reach(repo, old, new, tree, set(files))
    if reached:
        return dict(logic=" ".join(reached), touched=set())
    return dict(logic="" if files else "it changes nothing outside the tests", touched=touched)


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


def _observed(row):
    """Whether the record of a declared check still says that it ran on both versions, and the page showed what it expects."""
    before, after = row["baseline"], row["candidate"]
    return after["status"] == "ok" and after["reported"] == "displayed" and before["status"] in ("ok", "FAIL", "ERROR") and (
        row["outcome"] != "demonstrated" or before["status"] == "FAIL" and before["reported"] == "displayed")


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
            seen = bool(rows) and all(row["outcome"] in SEEN and _observed(row) for row in rows.values())
        else:
            seen = all(row["outcome"] in ("skipped", "kept") for row in rows.values())
        return (bool(tree) and (record["base"], record["tree"]) == (state["base"], tree) == (state["base"], attempt["tree"])
                and proof["status"] == ("ui_behavior_demonstrated" if record["opened"] else NOT_OPENED) and seen
                and found is not None and record["steps"] == steps(found) and "moved" not in record and not proof.get("incomplete"))
    except (Stop, AttributeError, KeyError, IndexError, TypeError):
        return False


# Outcomes of a declared check that ran on both versions and observed what it declares.
SEEN = ("demonstrated", "introduced", "moved", "kept")
