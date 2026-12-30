"""The dashboard's appearance: the one definition behind the launcher's flags, config.toml and live presets.

`python -m rockflow.dashboard` passes THEME to Streamlit as command-line flags. Hosts that start
Streamlit themselves (a notebook Preview App, `streamlit run`) read `.streamlit/config.toml` from
the Streamlit server's working directory instead. `python -m rockflow.dashboard --write-config DIR`
writes that file from THEME, so the values are never copied by hand. This module needs no Streamlit.

THEME draws the default appearance, the RockFlow preset with the Apricot accent, from the first paint. Streamlit
reads its native theme once, at server start, so every appearance is applied live as CSS variables
(`css_variables`) used by `style.css` and `appearance.css`. Every color is defined here.
"""
import json
import re
from pathlib import Path

SERIF = "Iowan Old Style, Palatino Linotype, Palatino, Book Antiqua, Georgia, serif"
SANS = "system-ui, -apple-system, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, Liberation Mono, monospace"

# paper: page; paper2: soft panels; surface: raised panels, inputs, menus, dialogs; ink/ink2/ink3: text, strong to muted;
# rule/rule2: hairlines and control borders; ok/attn/stop/warn: status; add/del: diff backgrounds. topbar, when a preset names none, follows from paper (see palette).
PRESETS = {
    "rockflow": {"label": "RockFlow", "dark": True, "paper": "#0b2a45", "paper2": "#0f3151", "surface": "#143a5e",
                 "topbar": "#071e33", "ink": "#f4f7fa", "ink2": "#c9d6e3", "ink3": "#a5b8cb", "rule": "#22496d",
                 "rule2": "#6189b0", "ok": "#7fdca0", "attn": "#ffcf7d", "stop": "#ffb0a6", "warn": "#ffcf7d",
                 "add": "#1c4a4c", "del": "#4a3448"},
    "light": {"label": "Light", "dark": False, "paper": "#f6f3ed", "paper2": "#efebe3", "surface": "#fffdf9",
              "ink": "#23201b", "ink2": "#5d574d", "ink3": "#6f6a60", "rule": "#e3ddd2", "rule2": "#cfc7b8",
              "ok": "#2e6a43", "attn": "#8a5a10", "stop": "#8e3a2e", "warn": "#8a5a10",
              "add": "#e7f1e3", "del": "#f6e4df"},
    "dark": {"label": "Dark", "dark": True, "paper": "#1b1a18", "paper2": "#232220", "surface": "#272623",
             "ink": "#ece7dc", "ink2": "#b6afa1", "ink3": "#948c7f", "rule": "#363430", "rule2": "#5a564f",
             "ok": "#74c48b", "attn": "#e0a83c", "stop": "#e8907f", "warn": "#dcab4a",
             "add": "#1f3324", "del": "#3b2220"},
    "grey": {"label": "Grey", "dark": False, "paper": "#e9ebee", "paper2": "#dfe2e6", "surface": "#f7f8f9",
             "ink": "#1f2328", "ink2": "#515861", "ink3": "#5b626c", "rule": "#d3d7dc", "rule2": "#a9b0b8",
             "ok": "#2b6a42", "attn": "#85580f", "stop": "#9a3a30", "warn": "#85580f",
             "add": "#dfeee3", "del": "#f3dfde"},
    "red": {"label": "Red background", "dark": True, "paper": "#62181c", "paper2": "#561417", "surface": "#721f24",
            "ink": "#fcefea", "ink2": "#efcdc5", "ink3": "#cfa099", "rule": "#823036", "rule2": "#b05a5f",
            "ok": "#a6e3ae", "attn": "#ffd47c", "stop": "#ffbcae", "warn": "#ffd47c",
            "add": "#3f5a3b", "del": "#8a2b27"},
}
# More themes, each made from its page color by derived(). A person's own color goes the same way.
_PAGES = {
    "white": ("White", "#ffffff"), "sand": ("Sand", "#efe3cb"), "butter": ("Butter", "#fbf3c9"),
    "peach": ("Peach", "#fde5d4"), "rose": ("Rose", "#fbe3e6"), "lilac": ("Lilac", "#f0e4f7"),
    "lavender": ("Lavender", "#e5e4fa"), "sky": ("Sky", "#dcebfa"), "aqua": ("Aqua", "#d8f1f1"),
    "mint": ("Mint", "#dcf3e4"), "sage": ("Sage", "#e1e9d8"),
    "black": ("Black", "#000000"), "charcoal": ("Charcoal", "#22252a"), "slate": ("Slate", "#26313d"),
    "midnight": ("Midnight", "#101a33"), "ocean": ("Ocean", "#0b3140"), "forest": ("Forest", "#14301f"),
    "olive": ("Olive", "#2f3119"), "espresso": ("Espresso", "#33231a"), "plum": ("Plum", "#351a38"),
    "purple": ("Purple", "#2a1c4d"), "wine": ("Wine", "#451a2b"),
}
# Each accent has a variant for light presets and one for dark presets.
ACCENTS = {
    "apricot": {"label": "Apricot", "light": "#9a4a1c", "dark": "#ffb083"},
    "teal": {"label": "Teal", "light": "#2b5c58", "dark": "#6fc0b6"},
    "blue": {"label": "Blue", "light": "#2f5aa8", "dark": "#8db4ff"},
    "violet": {"label": "Violet", "light": "#6a4aa0", "dark": "#bba5ee"},
    "amber": {"label": "Amber", "light": "#8a590d", "dark": "#f0b94f"},
    "red": {"label": "Red", "light": "#b3362c", "dark": "#ff9a8c"},
    "graphite": {"label": "Graphite", "light": "#3a3834", "dark": "#d8d3c8"},
    "cyan": {"label": "Cyan", "light": "#0b6477", "dark": "#67d5ea"},
    "navy": {"label": "Navy", "light": "#1f3a72", "dark": "#a9c0f5"},
    "indigo": {"label": "Indigo", "light": "#4338a8", "dark": "#aaa7ff"},
    "purple": {"label": "Purple", "light": "#7a2f9e", "dark": "#d79cf2"},
    "magenta": {"label": "Magenta", "light": "#a0257a", "dark": "#f590d2"},
    "pink": {"label": "Pink", "light": "#b02a56", "dark": "#ffa3bf"},
    "coral": {"label": "Coral", "light": "#a8412a", "dark": "#ffa588"},
    "orange": {"label": "Orange", "light": "#96490a", "dark": "#ffb066"},
    "gold": {"label": "Gold", "light": "#75590a", "dark": "#f2d056"},
    "lime": {"label": "Lime", "light": "#4c6410", "dark": "#c4e25a"},
    "green": {"label": "Green", "light": "#23683a", "dark": "#7fd694"},
    "brown": {"label": "Brown", "light": "#6b4a2e", "dark": "#dcb795"},
}
DEFAULT = {"preset": "rockflow", "accent": "apricot"}

_page, _main = PRESETS[DEFAULT["preset"]], ACCENTS[DEFAULT["accent"]]["dark"]
THEME = {"base": "dark", "primaryColor": _main, "backgroundColor": _page["paper"],
         "secondaryBackgroundColor": _page["paper2"], "textColor": _page["ink"], "linkColor": _main,
         "borderColor": _page["rule"], "font": SANS, "headingFont": SERIF, "codeFont": MONO,
         "baseFontSize": 15, "baseRadius": "8px", "sidebar.backgroundColor": _page["paper2"]}
# Quiet for every launch: no usage statistics, and the minimal toolbar.
CLIENT = {"browser.gatherUsageStats": False, "client.toolbarMode": "minimal"}
MARKER = "# Generated by `python -m rockflow.dashboard --write-config` from rockflow/dashboard/theme.py."


def options():
    """Every generated option as Streamlit's dotted name: theme.primaryColor, browser.gatherUsageStats, ..."""
    return {**{"theme." + key: value for key, value in THEME.items()}, **CLIENT}


def _value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return json.dumps(str(value))  # A TOML basic string for this ASCII text.


def config_toml():
    """The text of a project-local .streamlit/config.toml that reproduces the default appearance."""
    sections = {}
    for name, value in options().items():
        section, key = name.rsplit(".", 1)
        sections.setdefault(section, []).append(f"{key} = {_value(value)}")
    lines = [MARKER, "# Edit theme.py and regenerate rather than editing this file.", ""]
    for section, entries in sections.items():
        lines += [f"[{section}]", *entries, ""]
    return "\n".join(lines)


def write_config(directory):
    """Write DIR/.streamlit/config.toml. Never the user's global file or another application's file."""
    target = Path(directory).expanduser().resolve() / ".streamlit" / "config.toml"
    if target == (Path.home() / ".streamlit" / "config.toml").resolve():
        raise ValueError(f"{target} is Streamlit's global configuration for every app. Choose the directory "
                         "the Streamlit server runs in.")
    text = config_toml()
    if target.exists():
        current = target.read_text(encoding="utf-8")
        if current == text:
            return target, False
        if not current.startswith(MARKER):
            raise ValueError(f"{target} exists and was not generated by RockFlow. It may belong to another "
                             "application, so it was left unchanged.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target, True


# ----------------------------------------------------------------------------- live appearance
def _rgb(color):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def luminance(color):
    """WCAG relative luminance of #rrggbb."""
    channels = [value / 255 for value in _rgb(color)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(one, two):
    """WCAG contrast ratio of two #rrggbb colors, from 1 to 21."""
    high, low = sorted((luminance(one), luminance(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def mix(one, two, amount):
    """one moved toward two by amount (0 to 1)."""
    return "#" + "".join(f"{round(a + (b - a) * amount):02x}" for a, b in zip(_rgb(one), _rgb(two)))


def own_color(value):
    """A color a person picked, as #rrggbb in lower case, or None for anything else."""
    return value.lower() if isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value) else None


def readable(color, backgrounds, ratio=4.5, toward=None):
    """color, moved only as far toward toward (black or white by default) as it takes to be read on every background."""
    toward = toward or max(("#000000", "#ffffff"), key=lambda end: min(contrast(end, back) for back in backgrounds))
    for step in range(101):
        moved = mix(color, toward, step / 100)
        if min(contrast(moved, back) for back in backgrounds) >= ratio:
            return moved
    return toward


def derived(page, label="Own color"):
    """A whole theme from its page color. Text has no readable color on a middling page, so such a page is moved
    lighter or darker, whichever is nearer, until it has one."""
    dark = contrast(page, "#ffffff") > contrast(page, "#000000")
    edge, ink_end = ("#000000", "#ffffff") if dark else ("#ffffff", "#000000")

    def surfaces(paper):
        return dict(paper=paper, paper2=mix(paper, ink_end, 0.05), surface=mix(paper, "#ffffff", 0.05 if dark else 0.6))

    found = next(tones for step in range(101) for tones in [surfaces(mix(page, edge, step / 100))]
                 if min(contrast(ink_end, tone) for tone in tones.values()) >= 9)
    backs, paper = list(found.values()), found["paper"]
    status = PRESETS["dark" if dark else "light"]
    ink = readable(mix(ink_end, paper, 0.08), backs, 8, ink_end)
    found.update({name: readable(status[name], backs, 4.6, ink_end) for name in ("ok", "attn", "stop", "warn")},
                 label=label, dark=dark, ink=ink, ink2=readable(mix(ink, paper, 0.4), backs, 5.8, ink_end),
                 ink3=readable(mix(ink, paper, 0.7), backs, 4.6, ink_end), rule=mix(paper, ink, 0.13),
                 rule2=mix(paper, ink, 0.28), add=mix(paper, status["ok"], 0.18), **{"del": mix(paper, status["stop"], 0.18)})
    return found


PRESETS.update({key: derived(page, label) for key, (label, page) in _PAGES.items()})


def inks(base, text):
    """The three shades of text from a color of one's own: used as picked where it can be read, and else moved only as far as it takes."""
    end, backs = "#ffffff" if base["dark"] else "#000000", [base[name] for name in ("paper", "paper2", "surface", "topbar")]
    ink = readable(readable(text, backs, 5.4, end), [base["add"], base["del"]], 4.5, end)
    return {"ink": ink, "ink2": readable(mix(ink, base["paper"], 0.2), backs, 5, end), "ink3": readable(mix(ink, base["paper"], 0.35), backs, 4.6, end)}


def palette(preset=DEFAULT["preset"], accent=DEFAULT["accent"], text=None):
    """Every color for a preset and accent, including the derived accent shades. Either can be a color of one's own, and so can the text."""
    base = dict(derived(own_color(preset)) if own_color(preset) else PRESETS[preset])
    base.setdefault("topbar", mix(base["paper"], "#000000", 0.3) if base["dark"] else base["paper2"])
    if text:
        base.update(inks(base, text))
    color = own_color(accent) or ACCENTS[accent]["dark" if base["dark"] else "light"]
    color = readable(color, [base["paper"], base["surface"]])
    # As much of the accent behind an answer as its quieter text stays readable on.
    wash = next(tone for step in range(13, -1, -1) for tone in [mix(base["surface"], color, step / 100)]
                if not step or contrast(base["ink2"], tone) >= 4.5)
    base.update(accent=color, accent_hover=mix(color, "#ffffff", 0.14) if base["dark"] else mix(color, "#000000", 0.16),
                on_accent=next(text for text in ("#ffffff", "#1b1713", "#000000") if contrast(text, color) >= 4.5),
                shade=mix(base["paper"], "#000000", 0.75), accent_wash=wash, scheme="dark" if base["dark"] else "light")
    return base


def css_variables(preset=DEFAULT["preset"], accent=DEFAULT["accent"], text=None):
    """A :root block of --rf-* variables for the stylesheets. Unknown names raise KeyError."""
    values = palette(preset, accent, text)
    lines = [f"  --rf-{key.replace('_', '-')}: {value};" for key, value in values.items()
             if key not in ("label", "dark", "scheme")]
    lines.append(f"  --rf-scheme: {values['scheme']};")
    return ":root {\n" + "\n".join(lines) + "\n}"


def swatch_css():
    """Small color samples beside the preset and accent buttons in Settings, keyed by their documented st-key class."""
    rules = []
    for key, preset in PRESETS.items():
        rules.append(f".st-key-preset-{key} button::before {{ background: {preset['paper']}; "
                     f"box-shadow: inset 0 0 0 1px {preset['rule2']}, inset 0 -6px 0 {preset['ink']}; }}")
    for key, accent in ACCENTS.items():
        rules.append(f".st-key-accent-{key} button::before {{ background: {accent['light']}; "
                     f"box-shadow: inset -9px 0 0 {accent['dark']}; }}")
    return "\n".join(rules)
