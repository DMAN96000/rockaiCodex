"""One button that copies a prepared text, also where the page is embedded in another site.

An embedded page is often refused the clipboard interface. The older copy command needs only the click, so it goes first.
Where the host refuses both, the text is shown, already selected, to be copied with the keyboard. No Streamlit here.
"""
import json

HEIGHT = 74  # The button and two lines below it. The text area grows the frame.
NOTE = "Holds project code and test output. Paste it only where that is allowed."

_PAGE = """<!doctype html><html lang="en"><style>
* { box-sizing: border-box; }
body { margin: 0; font: 14px system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif; color: INK2; background: transparent; }
button { width: 100%; min-height: 32px; padding: 4px 10px; font: inherit; font-weight: 600; cursor: pointer; color: INK;
  background: SURFACE; border: 1px solid RULE; border-radius: 6px; }
button:hover { color: ACCENT; border-color: ACCENT; }
button:focus-visible { outline: 2px solid ACCENT; outline-offset: -3px; }
p { margin: 3px 2px 0; font-size: 12px; line-height: 1.4; }
textarea { width: 100%; height: 150px; margin-top: 4px; font: 11px ui-monospace, Menlo, Consolas, monospace; color: INK;
  background: SURFACE; border: 1px solid RULE; border-radius: 6px; }
</style><button id="copy-all" type="button">Copy all</button><p id="said" role="status">NOTE</p><script>
const text = TEXT;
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
  if (!done) {
    try { window.frameElement.style.height = '250px'; } catch (error) {}
    area();
  }
});
</script></html>"""


def copy_button(text, colors):
    """The button's page. colors: theme.palette. The text is data in a script, so nothing in it can end that script."""
    data = json.dumps(text).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    page = _PAGE
    for name, value in (("INK2", "ink2"), ("ACCENT", "accent"), ("INK", "ink"), ("SURFACE", "surface"), ("RULE", "rule2")):
        page = page.replace(name, colors[value])
    return page.replace("NOTE", NOTE).replace("TEXT", data, 1)
