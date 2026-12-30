"""Which changes only alter what a page shows, read from both versions' source and never run (rockflow/page_changes.py).

What a page computes, saves, maps or does when something is clicked is logic, and so is everything that is unclear. The
page is a fictional orchard's."""
import unittest

from rockflow import page_changes

PAGE = '''"""The orchard page."""
import streamlit as st

import store

NAMES = {"a": "Apple", "p": "Pear"}


def page():
    trees = store.load()
    ripe = sum(1 for tree in trees if tree["ripe"])
    checked = store.checked_at()
    st.title("Orchard")
    left, right = st.columns(2)
    if left.button("Refresh", key="refresh"):
        store.reload()
        st.rerun()
    if right.button("Clear", key="clear"):
        store.clear()
    st.caption(f"Last checked {checked}")
    st.metric("Ripe", ripe)
    st.metric("All", len(trees))
    kind = st.selectbox("Kind", list(NAMES), key="kind")
    if kind:
        st.table([tree for tree in trees if tree["kind"] == kind])
'''


def swap(*pairs):
    text = PAGE
    for old, new in pairs:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text


HEAD = "import streamlit as st\nimport store\n"


class Sorting(unittest.TestCase):
    def page_only(self, *pairs):
        found = page_changes.compare(PAGE, swap(*pairs))
        self.assertEqual(found["logic"], "")
        return found["touched"]

    def logic(self, *pairs):
        self.assertTrue(page_changes.compare(PAGE, swap(*pairs))["logic"], pairs)

    def test_words_places_and_looks_are_the_page(self):
        welcome = ('    st.title("Orchard")\n', '    st.caption("Welcome")\n    st.title("Orchard")\n')
        self.logic(welcome)  # Words beside values say what they are. A list of harmless ones cannot be kept.
        self.page_only(('left.button("Refresh"', 'left.button("Reload"'))
        self.page_only(('key="refresh")', 'key="refresh", type="primary", icon=":material/refresh:")'))
        self.page_only(('st.columns(2)', 'st.columns([3, 1])'))
        self.page_only(('    st.title("Orchard")\n', '    st.title("Orchard")\n    st.divider()\n'))
        self.page_only(('left.button(', 'st.sidebar.button('))

    def test_a_shown_value_can_move_into_a_tooltip_with_its_words(self):
        touched = self.page_only(('    st.caption(f"Last checked {checked}")\n', ''),
                                 ('key="refresh")', 'key="refresh", help=f"Last checked {checked}")'))
        self.assertLessEqual({"last", "checked", "refresh"}, touched)

    def test_a_control_moves_past_what_is_only_shown(self):
        select = '    kind = st.selectbox("Kind", list(NAMES), key="kind")\n'
        touched = self.page_only((select, ""), ('    st.metric("Ripe", ripe)\n', select + '    st.metric("Ripe", ripe)\n'))
        self.assertIn("kind", touched)
        self.assertNotIn("clear", touched)

    def test_calculations_data_mappings_and_clicks_are_logic(self):
        for old, new in (('if tree["ripe"])', 'if not tree["ripe"])'), ('"p": "Pear"', '"p": "Peach"'),
                         ('store.load()', 'store.load(all=True)'), ('        store.clear()\n', '        store.reload()\n'),
                         ('list(NAMES), key="kind"', 'sorted(NAMES), key="kind"'), ('key="clear"', 'key="refresh2"'),
                         ('key="refresh")', 'key="refresh", disabled=not trees)'),
                         ('key="refresh")', 'key="refresh", on_click=store.clear)'),
                         ('tree["kind"] == kind', 'tree["kind"] != kind'), ('import store\n', 'import store2 as store\n'),
                         ('    if kind:\n', '    if not kind:\n')):
            with self.subTest(new=new):
                self.logic((old, new))

    def test_a_value_that_changes_or_changes_its_words_is_logic(self):
        self.logic(('st.metric("Ripe", ripe)', 'st.metric("Ripe", len(trees))'))
        self.logic(('st.metric("Ripe", ripe)', 'st.metric("All", ripe)'), ('st.metric("All", len(trees))', 'st.metric("Ripe", len(trees))'))
        self.logic(('{checked}")', '{ripe}")'))
        self.logic(('st.metric("Ripe", ripe)', 'st.metric("Ripe", ripe * 100)'))
        self.logic(('    st.title("Orchard")\n', '    st.title("Orchard")\n    st.caption(store.path())\n'))

    def between(self, before, after):
        return page_changes.compare(HEAD + before, HEAD + after)["logic"]

    def test_words_that_give_a_result_or_a_value_its_meaning_are_logic(self):
        saved = 'if store.save():\n    st.{}("{}")\nelse:\n    st.{}("{}")\n'
        ripe = 'a, b = store.read(), store.rest()\nst.subheader("Ripe")\nst.table({})\nst.subheader("Unripe")\nst.table({})\n'
        tabs = 'a = store.read()\none, two = st.tabs(["{}", "{}"])\none.table(a)\ntwo.table(store.rest())\n'
        parts = 'a, b = store.read(), store.rest()\none, two = st.columns(2)\none.subheader("Ripe")\ntwo.subheader("Unripe")\none.table({})\ntwo.table({})\n'
        for name, before, after in (
                ("messages exchanged", saved.format("success", "Saved", "error", "Not saved"), saved.format("error", "Not saved", "success", "Saved")),
                ("captions exchanged", saved.format("caption", "Saved", "caption", "Failed"), saved.format("caption", "Failed", "caption", "Saved")),
                ("a message reworded", saved.format("caption", "Saved", "caption", "Failed"), saved.format("caption", "Saved", "caption", "Done")),
                ("the error gone", 'try:\n    store.save()\nexcept OSError:\n    st.error("Not saved")\n', 'try:\n    store.save()\nexcept OSError:\n    pass\n'),
                ("success said always", 'store.save()\n', 'store.save()\nst.success("Saved")\n'),
                ("another kind of message", 'm = store.save()\nst.error(m)\n', 'm = store.save()\nst.success(m)\n'),
                ("tables under each other's heading", ripe.format("a", "b"), ripe.format("b", "a")),
                ("the same side by side", parts.format("a", "b"), parts.format("b", "a")),
                ("tab names exchanged", tabs.format("Ripe", "Unripe"), tabs.format("Unripe", "Ripe")),
                ("the unit above", 'n = store.read()\nst.caption("All in kg")\nst.write(n)\n', 'n = store.read()\nst.caption("All in tonnes")\nst.write(n)\n'),
                ("the unit below", 'n = store.read()\nst.write(n)\nst.caption("in kg")\n', 'n = store.read()\nst.write(n)\nst.caption("in tonnes")\n'),
                ("an input's name", 'n = st.number_input("Kilos", 0, 10)\nstore.save(n)\n', 'n = st.number_input("Tonnes", 0, 10)\nstore.save(n)\n'),
                ("a fixed figure", 'st.metric("Price", 4.5)\n', 'st.metric("Price", 45)\n'),
                ("a link", 'st.markdown("[Refund](https://shop.example/refund)")\n', 'st.markdown("[Refund](https://shop.example/pay)")\n'),
                ("markup", 'st.markdown("Refund")\n', 'st.markdown("<b>Refund</b>", unsafe_allow_html=True)\n')):
            with self.subTest(name):
                self.assertTrue(self.between(before, after))

    def test_names_of_buttons_put_together_from_values_stay_with_their_effect(self):
        two = 'a, b = store.read()\nif st.button(f"Delete {{{}}}", key="1"):\n    store.delete(0)\nif st.button(f"Delete {{{}}}", key="2"):\n    store.delete(1)\n'
        self.assertTrue(self.between(two.format("a", "b"), two.format("b", "a")))
        spaced = 'if st.button("{}", key="1"):\n    store.reload()\nif st.button("{}", key="2"):\n    store.clear()\n'
        self.assertTrue(self.between(spaced.format("Refresh", "Clear"), spaced.format("Clear ", " refresh.")))

    def test_parts_of_the_page_the_program_counts_on_are_logic(self):
        for name, before, after in (
                ("read by a calculation", 'cols = st.columns(3)\nstore.save(9 / len(cols))\n', 'cols = st.columns(2)\nstore.save(9 / len(cols))\n'),
                ("a row without a column", 'cols = st.columns(3)\nfor c, r in zip(cols, store.rows()):\n    c.metric(r[0], r[1])\n',
                 'cols = st.columns(2)\nfor c, r in zip(cols, store.rows()):\n    c.metric(r[0], r[1])\n'),
                ("too many to unpack", 'a, b = st.columns(2)\na.caption("Orchard")\nstore.save()\n', 'a, b = st.columns(3)\na.caption("Orchard")\nstore.save()\n'),
                ("used before it is there", 'a, b = st.columns(2)\na.caption("Orchard")\nstore.save()\n', 'a.caption("Orchard")\na, b = st.columns(2)\nstore.save()\n')):
            with self.subTest(name):
                self.assertTrue(self.between(before, after))
        two = 'if {}.button("Add"):\n    store.add()\nif {}.button("Clear"):\n    store.clear()\n'
        self.assertFalse(self.between(two.format("st", "st"), 'a, b = st.columns(2)\n' + two.format("a", "b")))
        self.assertTrue(self.between(two.format("st", "st"), 'len, b = st.columns(2)\n' + two.format("len", "b")))

    def test_a_value_the_program_still_changes_or_reads_stays_where_it_is(self):
        fresh = 'count = 0\ndef refresh():\n    global count\n    count = store.count()\n{}'
        for name, before, after in (
                ("set again elsewhere", fresh.format('refresh()\nst.metric("Ripe", count)\n'), fresh.format('st.metric("Ripe", count)\nrefresh()\n')),
                ("under another name", 'rows = []\nr = rows\nr.extend(store.rows())\nst.metric("Ripe", len(rows))\n',
                 'rows = []\nr = rows\nst.metric("Ripe", len(rows))\nr.extend(store.rows())\n'),
                ("read only once", 'rows = store.stream()\nst.table(rows)\nstore.save(sum(rows))\n', 'rows = store.stream()\nstore.save(sum(rows))\n'),
                ("calls in another order", 'st.caption(store.flush())\nst.table(store.pending())\n', 'st.table(store.pending())\nst.caption(store.flush())\n')):
            with self.subTest(name):
                self.assertTrue(self.between(before, after))

    def test_a_value_shown_at_another_moment_is_logic(self):
        self.logic(('    st.metric("Ripe", ripe)\n', ''),
                   ('    ripe = sum(', '    ripe = 0\n    st.metric("Ripe", ripe)\n    ripe = sum('))
        table = '        st.table([tree for tree in trees if tree["kind"] == kind])\n'
        self.logic((table, '        pass\n' + table[4:]))
        metric = '    st.metric("Ripe", ripe)\n'
        self.logic((metric, ''), ('        st.rerun()\n', '    ' + metric + '        st.rerun()\n'))

    def test_labels_exchanged_between_two_buttons_are_logic(self):
        self.logic(('left.button("Refresh"', 'left.button("Clear"'), ('right.button("Clear"', 'right.button("Refresh"'))
        self.logic(('left.button("Refresh"', 'left.button("Clear"'))

    def test_a_control_that_moves_past_program_steps_is_logic(self):
        block = '    if right.button("Clear", key="clear"):\n        store.clear()\n'
        self.logic((block, ""), ('    trees = store.load()\n', '    left, right = st.columns(2)\n' + block + '    trees = store.load()\n'))

    def test_what_is_not_streamlits_own_is_logic(self):
        for old, new in (("import streamlit as st", "import helper as st"), ("left, right = st.columns(2)", "left, right = store.columns(2)")):
            other = swap((old, new))
            self.assertTrue(page_changes.compare(other, other.replace('"Refresh"', '"Reload"'))["logic"])
        rebound = PAGE + "\n\ndef other(st):\n    st.caption('x')\n"
        self.assertTrue(page_changes.compare(rebound, rebound.replace("'x'", "'y'"))["logic"])
        for line in ('vars(st)["caption"] = store.save', "s = st", "from store import *", 'st.__dict__["caption"] = store.save'):
            other = PAGE + "\n" + line + "\n"
            self.assertTrue(page_changes.compare(other, other.replace('"Refresh"', '"Reload"'))["logic"], line)
        patched = PAGE + "\nst.caption = store.save\n"
        self.assertTrue(page_changes.compare(patched, patched.replace("Last checked", "Checked"))["logic"])

    def exchanged(self, source, one, other):
        """The page with two of its texts in each other's place."""
        return self.between(source, source.replace(one, chr(1)).replace(other, one).replace(chr(1), other))

    def test_nothing_shown_passes_a_step_that_can_end_the_page(self):
        for guard in ("if not store.allowed():\n    st.stop()\n", "store.leave_unless_known()\n", "assert store.open()\n",
                      "user = store.require_login()\n"):
            for shown in ('st.caption(f"Secret key {key}")\n', 'st.subheader("Payment received")\n', "st.table(key)\n"):
                with self.subTest(guard=guard, shown=shown):
                    self.assertTrue(self.between("key = store.key()\n" + guard + shown, "key = store.key()\n" + shown + guard))
        pressed = 'when = store.when()\nif st.button("Refresh"{}):\n    store.reload()\n    st.rerun()\n'
        self.assertFalse(self.between(pressed.format("") + 'st.caption(f"Last refresh {when}")\n',
                                      pressed.format(', help=f"Last refresh {when}"')))

    def test_a_value_kept_between_visits_passes_only_what_cannot_change_it(self):
        text = 'f"Last refresh {st.session_state.when}"'
        button = 'if st.button("Refresh"{}):\n    store.reload()\n    st.rerun()\n'
        self.assertFalse(self.between(button.format("") + f"st.caption({text})\n", button.format(f", help={text}")))
        load = "rows = store.load()\n"
        self.assertTrue(self.between(button.format("") + load + f"st.caption({text})\n", button.format(f", help={text}") + load))

    def test_only_a_text_that_says_when_moves_with_its_value(self):
        """A number may be in any other text, also one that is used only there (Dot's case)."""
        load = "trees, rejected, checked = store.load()\n"
        button = 'if st.button("Refresh"{}):\n    store.reload()\n'
        for text in ("{rejected} rejected trees", "Rejected trees {rejected}", "Last count {rejected}", "Updated trees: {rejected}", "{rejected} trees checked",
                     "Last refresh {trees} of {rejected}", "Last refresh {rejected} trees", "As of today {rejected}", "Last import {rejected}", "Signed in as {rejected}"):
            with self.subTest(text):
                said = f'st.caption(f"{text}")\n'
                self.assertTrue(self.between(load + 'st.metric("All", trees)\n' + said, load + said + 'st.metric("All", trees)\n'))
                self.assertTrue(self.between(load + button.format("") + said, load + button.format(f', help=f"{text}"')))
                self.assertFalse(self.between(load + button.format("") + said, load + button.format(', type="primary"') + said))
        for value in ("{rejected:,}", "{rejected:.2f}", "{rejected:%}", "{rejected:.1%}", "{rejected:d}", "{rejected:{trees}}", "{len(rejected)}", "{rejected * 100}", "{int(rejected)}",
                      "{round(rejected, 2)}", "{f'{rejected} rejected trees'}", "{str(rejected) + ' rejected trees'}", "{checked!r}", "{checked:,}", "{len(checked)}", "{rejected}"):
            with self.subTest(value):
                said = f'st.caption(f"Last refresh {value}")\n'
                self.assertTrue(self.between(load + 'st.metric("All", trees)\n' + said, load + said + 'st.metric("All", trees)\n'))
                self.assertTrue(self.between(load + button.format("") + said, load + button.format(f', help=f"Last refresh {value}"')))
        for made in ("at = len(trees)\n", "at = 5\n", "at = trees * 2\n", "at = f'{rejected} rejected trees'\n", "at = sum(trees)\n", "a, at = store.a(), len(trees)\n",
                     "[at] = [len(trees)]\n", "at, *z = 1, 2\n", "at: int = store.count()\n", "at = st.number_input('N', 0, 9)\n", "for at in range(3):\n    pass\n",
                     "at = [len(trees)][0]\n", "def cnt() -> int:\n    return len(trees)\nat = cnt()\n", "at = trees.count('x')\n", "at = store.df['kg'].sum()\n",
                     "with store.lock() as at:\n    pass\n", "at = rejected\n"):
            with self.subTest(made):
                said = 'st.caption(f"Last refresh {at}")\n'
                self.assertTrue(self.between(load + made + button.format("") + said, load + made + button.format(', help=f"Last refresh {at}"')))
        for made in ("st.session_state.at = len(trees)\n", "st.session_state['at'] = 5\n", "st.session_state.n, st.session_state.at = 1, 2\n"):
            with self.subTest(made):
                said = 'st.caption(f"Last refresh {st.session_state.at}")\n'
                self.assertTrue(self.between(load + made + button.format("") + said, load + made + said + button.format("")))
        for made in ("at = store.checked_at()\n", "at = datetime.now()\n", "n, at = store.both()\n", "at = store.row['at']\n"):
            with self.subTest(made):
                said = 'st.caption(f"Last refresh {at}")\n'
                self.assertFalse(self.between(load + made + button.format("") + said, load + made + button.format(', help=f"Last refresh {at}"')))
        for value in ("{checked:%H:%M}", "{checked.strftime('%H:%M')}", "{checked.isoformat()}"):
            with self.subTest(value):
                self.assertFalse(self.between(load + button.format("") + f'st.caption(f"Last refresh {value}")\n',
                                              load + f'st.caption(f"Last refresh {value}")\n' + button.format("")))
        for text in ("Last refresh {checked}", "Last checked: {checked}", "Updated at {checked}", "Last updated on {checked}.", "Imported on {checked}"):
            with self.subTest(text):
                said = f'st.caption(f"{text}")\n'
                self.assertFalse(self.between(load + button.format("") + said, load + button.format(f', help=f"{text}"')))
                self.assertFalse(self.between(load + button.format("") + said, load + said + button.format("")))

    def test_nothing_with_a_value_crosses_a_divider(self):
        load = "trees, rejected = store.load()\n"
        for shown in ('st.caption(f"{rejected} rejected")\n', "st.table(rejected)\n"):
            page = load + 'st.metric("All", trees)\n{}st.divider()\n{}st.metric("Bad", rejected)\n'
            with self.subTest(shown):
                self.assertTrue(self.between(page.format(shown, ""), page.format("", shown)))
                self.assertTrue(self.between(page.format("", shown), page.format(shown, "")))
                self.assertFalse(self.between(page.format(shown, ""), page.format(shown, "").replace("st.divider()\n", "")))
                self.assertFalse(self.between(page.format(shown, "").replace("st.divider()\n", ""), page.format(shown, "")))

    def test_what_a_step_or_a_part_of_the_page_shows_does_not_cross_a_divider_either(self):
        load, line, first = "rows, checked = store.load()\n", "st.divider()\n", 'st.metric("All", rows)\n'
        for shown, rest in (("c = st.container()\n", 'c.caption(f"{rows} rejected")\n'), ("a, b = st.columns(2)\n", 'a.metric("X", rows)\n'), ('st.html(f"{rows} rejected")\n', ""),
                            ("rows\n", ""), ("st.bar_chart(rows)\n", ""), ("store.show(rows)\n", "")):
            with self.subTest(shown):
                self.assertTrue(self.between(load + first + shown + line + rest, load + first + line + shown + rest))
        for moved in ('if st.button("Refresh"):\n    store.reload()\n', 'st.caption(f"Last refresh {checked}")\n'):  # These two may move.
            with self.subTest(moved):
                self.assertFalse(self.between(load + first + moved + line, load + first + line + moved))

    def test_words_exchanged_between_cases_are_logic(self):
        said = 'def done():\n    st.caption("Saved")\ndef failed():\n    st.caption("Failed")\nif store.save():\n    done()\nelse:\n    failed()\n'
        tries = "".join(f'try:\n    store.{name}()\nexcept OSError:\n    st.error("{name} failed")\n' for name in ("load", "save"))
        bare = 'if store.save():\n    "Saved"\nelse:\n    "Not saved"\n'
        for source, one, other in ((said, '"Saved"', '"Failed"'), (tries, '"load failed"', '"save failed"'), (bare, '"Saved"', '"Not saved"')):
            with self.subTest(source=source):
                self.assertTrue(self.exchanged(source, one, other))
        self.assertTrue(self.between('try:\n    store.save()\nexcept OSError as e:\n    st.error(f"Not saved: {e}")\n',
                                     "try:\n    store.save()\nexcept OSError as e:\n    pass\n"))

    def test_headings_belong_to_the_controls_and_texts_under_them(self):
        delete = 'if {0}.button("Delete", key="{1}"):\n    store.delete({1})\n'
        tabs = 'a, b = st.tabs(["Live", "Test"])\n' + delete.format("a", 1) + delete.format("b", 2)
        heads = 'st.subheader("Live")\n' + delete.format("st", 1) + 'st.subheader("Test")\n' + delete.format("st", 2)
        inputs = 'st.header("Live")\na = st.text_input("Name", key="a")\nst.header("Test")\nb = st.text_input("Name", key="b")\nstore.save(a, b)\n'
        years = 'a, b = store.a(), store.b()\nst.header("Live")\nst.write(f"Sales {a}")\nst.header("Test")\nst.write(f"Sales {b}")\n'
        for source in (tabs, heads, inputs, years):
            with self.subTest(source=source):
                self.assertTrue(self.exchanged(source, '"Live"', '"Test"'))
        self.assertTrue(self.exchanged(years, "{a}", "{b}"))
        sides = 'l, r = st.columns(2)\nl.caption("From")\nr.caption("To")\na = l.text_input("Account", key="a")\nb = r.text_input("Account", key="b")\nstore.pay(a, b)\n'
        self.assertTrue(self.exchanged(sides, "l.text", "r.text"))
        cells = 'a, b = store.a(), store.b()\nh1, h2 = st.columns(2)\nh1.caption("Ripe")\nh2.caption("Unripe")\nc1, c2 = st.columns(2)\nc1.write(a)\nc2.write(b)\n'
        for one, other in (("c1.w", "c2.w"), ("h1.c", "h2.c"), ("c1, c2", "c2, c1")):
            self.assertTrue(self.exchanged(cells, one, other), one)

    def test_what_an_input_asks_for_is_logic(self):
        amount = 'st.caption("Enter {}")\nn = st.number_input("Amount", 0, 9{})\nstore.save(n)\n'
        self.assertTrue(self.between(amount.format("kg", ""), amount.format("tonnes", "")))
        for more in (', help="in tonnes"', ', placeholder="tonnes"', ', label_visibility="collapsed"'):
            self.assertTrue(self.between(amount.format("kg", ""), amount.format("kg", more)), more)

    def test_a_new_name_is_no_other_buttons(self):
        two = 'if st.button("{}"):\n    store.reload()\nif st.button("{}"):\n    store.clear()\n'
        for one, other in (("Go", "Go"), ("Clear now", "Refresh now"), ("Refresh", "")):
            self.assertTrue(self.between(two.format("Refresh", "Clear"), two.format(one, other)), one)
        self.assertFalse(self.between(two.format("Refresh", "Clear"), two.format("Reload", "Clear")))

    def test_a_column_with_words_of_its_own_keeps_what_is_in_it(self):
        sides = 'l, r = st.columns(2)\nl.write("Live records")\nr.write("Test records")\nif l.button("Delete all"):\n    store.delete()\nif r.button("Start over"):\n    store.reset()\n'
        self.assertTrue(self.between(sides, sides.replace("l.button", "x.button").replace("r.button", "l.button").replace("x.button", "r.button")))
        pay = 'l, r = st.columns(2)\nl.write("From")\nr.write("To")\nst.write(store.n())\na = l.text_input("Account")\nb = r.text_input("Account number")\nstore.pay(a, b)\n'
        self.assertTrue(self.exchanged(pay, "l.text", "r.text"))
        years = 'a = store.a()\nl, r = st.columns(2)\nl.write("2023")\nr.write("2024")\n{}.caption(f"Sales total {{a}}")\n'
        self.assertTrue(self.between(years.format("l"), years.format("r")))
        self.assertTrue(self.between(years.format("l"), years.format("st.sidebar")))

    def test_a_caption_does_not_pass_a_change_of_its_kept_value(self):
        text = 'st.caption(f"Visits so far {st.session_state.visits}")\n'
        for step in ("st.session_state.visits += 1\n", "st.session_state.visits = 0\n", 'if "visits" not in st.session_state:\n    st.session_state.visits = 0\n',
                     'if st.button("Go"):\n    st.session_state.visits = 1\n'):
            with self.subTest(step):
                self.assertTrue(self.between(step + text, text + step))

    def test_what_could_end_the_page_is_not_judged_by_its_name(self):
        for guard in ("if store.role() != 'admin':\n    store.deny()\n", "user = store.user()\n", "with store.session():\n    pass\n"):
            with self.subTest(guard):
                self.assertTrue(self.between('key = store.key()\n' + guard + 'st.caption(f"Secret key {key}")\n',
                                             'key = store.key()\nst.caption(f"Secret key {key}")\n' + guard))

    def test_headings_and_parts_of_the_page_stay(self):
        ripe = 'a, b = store.a(), store.b()\nst.subheader(f"Ripe trees {a}")\nst.table(a)\nst.subheader(f"Unripe trees {b}")\nst.table(b)\n'
        self.assertTrue(self.exchanged(ripe, 'f"Ripe trees {a}"', 'f"Unripe trees {b}"'))
        two = 'st.subheader("Live")\nif st.button("Delete"):\n    store.delete()\nst.subheader("Test")\nif st.button("Clear"):\n    store.clear()\n'
        self.assertTrue(self.between(two, two.replace('st.subheader("Test")\n', "").replace('st.subheader("Live")\n', 'st.subheader("Live")\nst.subheader("Test")\n')))
        years = 'a = store.a()\nst.header("2023")\n{}st.header("2024")\n{}'
        self.assertTrue(self.between(years.format('st.write(f"Sales {a}")\n', ""), years.format("", 'st.write(f"Sales {a}")\n')))
        self.assertTrue(self.between("bar = st.container()\nbar.progress(5)\nstore.save()\n", "bar.progress(5)\nstore.save()\n"))
        parts = 'n, m = store.a(), store.b()\na = st.container()\nb = st.container()\nc = st.container()\na.subheader("Ripe")\nb.table(n)\nc.subheader("Unripe")\nst.table(m)\n'
        self.assertTrue(self.exchanged(parts, "a = st", "c = st"))
        self.assertTrue(self.between("n = store.kg()\nst.write(n)\n", 'n = store.kg()\nx = st.container()\nst.write(n)\nx.subheader("Tonnes")\n'))

    def test_a_style_sheet_changes_only_colours_and_the_like(self):
        sheet = ".debug {\n  display: none;\n}\n.go {\n  color: #123456;\n  padding: 4px 8px;\n}\n/* .old { display: none; } */\n"
        for old, new, page in ((("#123456"), "#654321", True), ("4px 8px", "6px", True), ("4px 8px", "900px", False), ("4px", "-4px", False),
                               ("#123456", "transparent", False), (".debug", ".warning", False), ("  color:", "  display: none; color:", False),
                               ("  color:", "  d\\69splay: none; color:", False), ("  color:", "  flex-direction: row-reverse; color:", False),
                               ("/* .old { display: none; } */", "/* */ .old { display: none; }", False),
                               ("  color: #123456;", "  color: white; background-color: white;", False), (".go {", "* {", False), (".debug {", 'a { content: "/*"; }\n.debug {', False), ("display: none;\n}", "}", False)):
            with self.subTest(new=new):
                self.assertEqual(page_changes.restyled(sheet, sheet.replace(old, new, 1)), page)

    def test_text_that_could_be_read_only_on_the_old_background_holds_the_change(self):
        for old, new in ((".card { background-color: navy; color: white; }\n.tip { color: white; }\n", ".card { background-color: white; color: black; }\n.tip { color: white; }\n"),
                         (".tip { background-color: white !important; }\n.tip { background-color: black; }\n.tip { color: black; }\n",
                          ".tip { background-color: white !important; }\n.tip { background-color: black; }\n.tip { color: white; }\n"),
                         (".tip { font-family: Arial; }\n", ".tip { font-family: Marlett; }\n")):
            with self.subTest(new):
                self.assertFalse(page_changes.restyled(old, new))
        self.assertTrue(page_changes.restyled(".card { background-color: navy; color: white; }\n.tip { color: green; }\n",
                                              ".card { background-color: white; color: black; }\n.tip { color: green; }\n"))

    LOAD = 'rejected, ready, n = store.rejected(), store.ready(), store.count()\nst.title("Orchard")\n'
    READY, REJECTED = 'st.subheader("Ready")\nst.table(ready)\n', 'st.subheader("Rejected")\nst.table(rejected)\n'

    def moved(self, before, after):
        """The reason a move is more than the page, or "page"."""
        found = page_changes.compare(HEAD + before, HEAD + after)
        return found["logic"] or "page"

    def test_a_moved_table_or_caption_with_a_number_is_logic(self):
        load, ready, rejected = self.LOAD, self.READY, self.REJECTED
        step = "rejected.append(store.more())\n"

        def block(lines):
            return "".join(f"    {line}\n" for line in lines.splitlines())

        for name, before, after in (
                ("with its heading", load + ready + rejected, load + rejected + ready),
                ("beside another", load + "st.table(ready)\nst.table(rejected)\n", load + "st.table(rejected)\nst.table(ready)\n"),
                ("a caption", load + 'st.metric("All", n)\nst.caption(f"{n} trees")\n', load + 'st.caption(f"{n} trees")\nst.metric("All", n)\n'),
                ("other rows", load + ready + rejected, load + rejected.replace("(rejected)", "(rejected[1:])") + ready),
                ("another table's data", load + ready + rejected, load + rejected.replace("(rejected)", "(ready)") + ready.replace("(ready)", "(rejected)")),
                ("another heading", load + ready + rejected, load + rejected.replace('"Rejected"', '"Accepted"') + ready),
                ("under each other's heading", load + ready + rejected, load + ready.replace("(ready)", "(rejected)") + rejected.replace("(rejected)", "(ready)")),
                ("under another heading", load + ready + rejected, load + 'st.subheader("Ready")\nst.table(ready)\nst.table(rejected)\nst.subheader("Rejected")\n'),
                ("its heading over something else", load + 'st.metric("All", 7)\n' + rejected, load + rejected + 'st.metric("All", 7)\n'),
                ("another section", load + 'st.header("Live")\n' + ready + 'st.header("Test")\n' + rejected, load + 'st.header("Live")\n' + rejected + ready + 'st.header("Test")\n'),
                ("past a step that changes it", load + step + "st.table(rejected)\n", load + "st.table(rejected)\n" + step),
                ("past any step", load + "store.save()\nst.table(rejected)\n", load + "st.table(rejected)\nstore.save()\n"),
                ("past the end of the page", load + "if not n:\n    st.stop()\nst.table(rejected)\n", load + "st.table(rejected)\nif not n:\n    st.stop()\n"),
                ("into another case", load + 'if n:\n    st.metric("All", 7)\nst.table(rejected)\n', load + 'if n:\n    st.table(rejected)\n    st.metric("All", 7)\n'),
                ("something computed for it", load + 'st.metric("All", 7)\nst.table(store.late())\n', load + 'st.table(store.late())\nst.metric("All", 7)\n'),
                ("something computed beside it", load + "st.write(store.late())\nst.table(rejected)\n", load + "st.table(rejected)\nst.write(store.late())\n"),
                ("a caption in other words", load + 'st.metric("All", n)\n' + 'st.caption(f"{n} trees")\n', load + 'st.caption(f"{n} ripe trees")\nst.metric("All", n)\n'),
                ("a caption with another number", load + 'st.metric("All", n)\n' + 'st.caption(f"{n} trees")\n', load + 'st.caption(f"{n + 1} trees")\nst.metric("All", n)\n'),
                ("a caption past a new count", load + 'st.metric("All", n)\nn = store.count()\nst.caption(f"{n} trees")\n', load + 'st.caption(f"{n} trees")\nst.metric("All", n)\nn = store.count()\n'),
                ("read once", load + "st.table(rejected)\nst.dataframe(rejected)\n", load + "st.dataframe(rejected)\nst.table(rejected)\n"),
                ("away from its unit", load + 'st.metric("All", 7)\nst.caption(f"{n}")\nst.caption("in kg")\n', load + 'st.caption(f"{n}")\nst.metric("All", 7)\nst.caption("in kg")\n'),
                ("before another's unit", load + 'st.metric("All", 7)\nst.caption("in kg")\nst.table(rejected)\n', load + 'st.metric("All", 7)\nst.table(rejected)\nst.caption("in kg")\n'),
                ("a table that is chosen from", load + 'st.metric("All", 7)\nst.dataframe(rejected, key="t", on_select="rerun")\n', load + 'st.dataframe(rejected, key="t", on_select="rerun")\nst.metric("All", 7)\n'),
                ("a metric", load + 'st.metric("All", n)\nst.metric("Ripe", 7)\n', load + 'st.metric("Ripe", 7)\nst.metric("All", n)\n'),
                ("into a column that says what it is for", load + 'l, r = st.columns(2)\nl.metric("A", 1)\nr.metric("B", 2)\nst.table(rejected)\n',
                 load + 'l, r = st.columns(2)\nl.metric("A", 1)\nl.table(rejected)\nr.metric("B", 2)\n'),
                ("two at once", load + 'st.metric("A", 1)\nst.metric("B", 2)\nst.table(ready)\nst.table(rejected)\n',
                 load + 'st.table(ready)\nst.metric("A", 1)\nst.table(rejected)\nst.metric("B", 2)\n'),
                ("a button left under another heading", load + ready + rejected + 'if st.button("Discard all"):\n    store.drop(rejected)\n',
                 load + rejected + ready + 'if st.button("Discard all"):\n    store.drop(rejected)\n'),
                ("an input left under another heading", load + ready + rejected + 'q = st.text_input("Search")\n', load + rejected + ready + 'q = st.text_input("Search")\n'),
                ("under a bold text that heads another section", load + 'st.markdown("**Live**")\n' + ready + 'st.markdown("**Test**")\n' + rejected,
                 load + 'st.markdown("**Live**")\n' + rejected + ready + 'st.markdown("**Test**")\n'),
                ("under a heading with a value", load + 'st.header(f"Live {n}")\n' + ready + 'st.header(f"Test {n}")\n' + rejected,
                 load + 'st.header(f"Live {n}")\n' + rejected + ready + 'st.header(f"Test {n}")\n'),
                ("into a part of the page made under another heading", load + 'st.subheader("Ready")\nc = st.container()\nst.table(ready)\n' + rejected,
                 load + 'st.subheader("Ready")\nc = st.container()\nc.table(rejected)\nst.table(ready)\nst.subheader("Rejected")\n'),
                ("over its heading in a loop", load + 'for g, k in ready:\n    st.subheader(f"Tree {k}")\n    st.table(g)\n', load + 'for g, k in ready:\n    st.table(g)\n    st.subheader(f"Tree {k}")\n'),
                ("over its heading in a function", load + 'def part():\n    st.subheader("Rejected")\n    st.table(rejected)\n' + ready + "part()\n",
                 load + 'def part():\n    st.table(rejected)\n    st.subheader("Rejected")\n' + ready + "part()\n"),
                ("a number without words to another number", load + 'st.metric("Trees", n)\nst.caption(f"of {n}")\nst.metric("B", 2)\n', load + 'st.metric("Trees", n)\nst.metric("B", 2)\nst.caption(f"of {n}")\n'),
                ("between a number and its caption", load + 'st.table(rejected)\nst.metric("Trees", n)\nst.caption(f"{n} kg")\n', load + 'st.metric("Trees", n)\nst.table(rejected)\nst.caption(f"{n} kg")\n'),
                ("away from a unit with a value", load + 'st.metric("All", 7)\nst.table(rejected)\nst.caption(f"prices in {n}")\n', load + 'st.table(rejected)\nst.metric("All", 7)\nst.caption(f"prices in {n}")\n'),
                ("without the words over it", load + 'st.metric("All", 7)\nst.caption("Rejected trees:")\nst.table(rejected)\nst.table(ready)\n',
                 load + 'st.table(rejected)\nst.metric("All", 7)\nst.caption("Rejected trees:")\nst.table(ready)\n'),
                ("its heading into another case", load + "if not n:\n    st.stop()\n" + ready + rejected, load + 'st.subheader("Rejected")\nif not n:\n    st.stop()\nst.table(rejected)\n' + ready),
                ("read once under two names", load + "again = iter(rejected)\nst.table(rejected)\nst.dataframe(again)\n", load + "again = iter(rejected)\nst.dataframe(again)\nst.table(rejected)\n"),
                ("its heading in a part that stands over the next", load + 'st.metric("All", 7)\n' + rejected,
                 load + 'c = st.container()\nc.subheader("Rejected")\nc.table(rejected)\nst.metric("All", 7)\n'),
                ("between a control and its words", load + 'st.write("Which tree?")\nq = st.text_input("Tree", label_visibility="collapsed")\nst.metric("All", 7)\nst.table(rejected)\n',
                 load + 'st.write("Which tree?")\nst.table(rejected)\nq = st.text_input("Tree", label_visibility="collapsed")\nst.metric("All", 7)\n'),
                ("a unit away from its table", load + 'st.table(ready)\nst.caption(f"prices in {n}")\nst.table(rejected)\n', load + 'st.caption(f"prices in {n}")\nst.table(rejected)\nst.table(ready)\n'),
                ("another last heading over what follows a call", load + 'def main():\n    part()\n    st.metric("All", 7)\ndef part():\n' + block(ready + rejected) + "main()\n",
                 load + 'def main():\n    part()\n    st.metric("All", 7)\ndef part():\n' + block(rejected + ready) + "main()\n"),
                ("another last heading over the next round", load + 'for g in ready:\n    st.metric("All", 7)\n' + block(ready + rejected), load + 'for g in ready:\n    st.metric("All", 7)\n' + block(rejected + ready)),
                *((f"read once: {again.strip()}", load + again + "st.table(rejected)\nst.dataframe(x)\n", load + again + "st.dataframe(x)\nst.table(rejected)\n")
                  for again in ("x, y = rejected, ready\n", "x: object = rejected\n", "x = rejected if n else ready\n")),
                ("a value changed beside it", load + 'st.metric("All", 7)\nst.table(rejected)\n', load + 'st.table(rejected)\nst.metric("All", 8)\n')):
            with self.subTest(name):
                self.assertNotEqual(self.moved(before, after), "page")

    def test_source_that_does_not_parse_is_logic(self):
        self.assertTrue(page_changes.compare(PAGE, PAGE + "\n  (")["logic"])


if __name__ == "__main__":
    unittest.main()
