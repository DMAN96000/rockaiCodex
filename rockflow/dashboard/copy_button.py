"""One button that copies a prepared text, also where the page is embedded in another site.

An embedded page is often refused the clipboard interface. The older copy command needs only the click, so it goes first.
Where the host refuses both, the text is shown, already selected, to be copied with the keyboard. No Streamlit here.
"""
from html import escape
import json

HEIGHT = 74  # The button and two lines below it. The text area grows the frame.
SHORT = 44  # The button alone, as the top bar and the project cards show it.
NOTE = "Holds project code and test output. Paste it only where that is allowed."

_PAGE = """<!doctype html><html lang="en"><style>
* { box-sizing: border-box; }
body { margin: 0; font: 14px system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif; color: INK2; background: transparent; }
button { width: 100%; min-height: 44px; padding: 4px 12px; font: inherit; font-weight: 600; cursor: pointer; color: INK;
  background: SURFACE; border: 1px solid RULE; border-radius: 8px; white-space: nowrap; }
button:hover { color: ACCENT; border-color: ACCENT; }
button:focus-visible { outline: 2px solid ACCENT; outline-offset: -3px; }
p { margin: 3px 2px 0; font-size: 12px; line-height: 1.4; }
textarea { color-scheme: SCHEME; width: 100%; height: 150px; margin-top: 4px; font: 11px ui-monospace, Menlo, Consolas, monospace; color: INK;
  background: SURFACE; border: 1px solid RULE; border-radius: 6px; }
body.short p { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
body.short.refused { background: SURFACE; padding: 6px; border-radius: 8px; }
body.short.refused p { position: static; width: auto; height: auto; clip-path: none; }
</style><body class="KIND"><button id="copy-all" type="button" title="NOTE">LABEL</button><p id="said" role="status">NOTE</p><script>
const text = TEXT;
const short = document.body.classList.contains('short'), name = NAME;
const button = document.getElementById('copy-all'), said = document.getElementById('said');
function area() {
  const found = document.createElement('textarea');
  found.readOnly = true;
  found.setAttribute('aria-label', 'Run details');
  found.value = text;
  document.body.appendChild(found);
  found.focus();
  found.select();
  return found;
}
function byCommand() {
  const found = area();
  let done = false;
  try { done = document.execCommand('copy'); } catch (error) {}
  found.remove();
  button.focus();
  return done;
}
button.addEventListener('click', async () => {
  document.querySelectorAll('textarea').forEach(old => old.remove());
  let done = byCommand();
  if (!done) try { await navigator.clipboard.writeText(text); done = true; } catch (error) {}
  said.textContent = done ? 'Copied. Paste it where you want help.'
                          : 'This page may not copy by itself. The text is selected: press Ctrl+C or Cmd+C.';
  document.body.classList.toggle('refused', !done);
  if (short) {
    button.textContent = done ? 'Copied' : name;
    if (done) setTimeout(() => { button.textContent = name; }, 2500);
    // Over the page, so that the row it stands in keeps its height.
    try { Object.assign(window.frameElement.style, done ? {height: '', position: '', zIndex: '', width: '', right: ''} :
      {height: '290px', position: 'absolute', zIndex: '20', width: 'min(320px, 90vw)', right: '0'}); } catch (error) {}
  } else if (!done) {
    try { window.frameElement.style.height = '250px'; } catch (error) {}
  }
  if (!done) area();
});
</script></html>"""


def _data(text):
    return json.dumps(text).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def copy_button(text, colors, label="Copy all", short=False):
    """The button's page. colors: theme.palette. The text is data in a script, so nothing in it can end that script.
    short: the button alone. It says what became of the click in its own name, and carries the note as its help."""
    page = _PAGE.replace("SCHEME", colors["scheme"]).replace("KIND", "short" if short else "full")
    for name, value in (("INK2", "ink2"), ("ACCENT", "accent"), ("INK", "ink"), ("SURFACE", "surface"), ("RULE", "rule2")):
        page = page.replace(name, colors[value])
    return page.replace("LABEL", escape(label)).replace("NAME", _data(label)).replace("NOTE", NOTE).replace("TEXT", _data(text), 1)
