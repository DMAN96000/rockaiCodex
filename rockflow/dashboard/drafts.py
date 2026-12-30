"""Opens and closes the message box, and keeps a half-typed message for each project, in the browser page's memory only.
No Streamlit here.

The box is one line. A click into it opens it over the page, large enough for a long paste, so nothing below it moves. A
click outside, Escape, leaving it with the keyboard and sending close it again, with its text. Whether it is open is the
page's to know: Streamlit draws the box anew while someone writes in it.

Streamlit draws the message box anew when its hint changes, and leaves it out of a page that does not show it, so the text
in it would be lost on opening another project. This script writes down what is typed, per project, and puts it back. The
server says which project the box belongs to, and when a message was taken or refused, in the marker drawn before it.
"""
from html import escape
import json


def marker(place, sent, refused, asks=False):
    """An invisible element. place: what the box writes to. sent, refused: how many of its messages were. asks: whether
    RockFlow waits for a reply in it, which the closed box shows too."""
    return (f'<span class="rf-draft" data-place="{escape(str(place), quote=True)}" data-sent="{int(sent)}" '
            f'data-refused="{int(refused)}" data-asks="{int(asks)}"></span>')


_SCRIPT = """(() => {
  const texts = {}, seen = {}, sending = {};
  let box = null, place = null, planned = false;
  let open = false, held = false;
  const mark = () => document.querySelector('.rf-draft');
  const find = () => document.querySelector('.st-key-composer textarea');
  function put(element, text) {
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(element, text);
    element.dispatchEvent(new Event('input', {bubbles: true}));
  }
  function show(now) {
    open = now;
    document.body.toggleAttribute('data-rf-writing', now);
    const element = find();
    if (now || !element) return;
    element.scrollTop = element.scrollLeft = 0;
    if (document.activeElement === element) element.blur();
  }
  const inside = node => !!(node && node.closest && node.closest('.st-key-composer'));
  document.addEventListener('focusin', event => {
    if (event.target === find()) { if (!open) show(true); }
    else if (open && !inside(event.target) && !held) show(false);
  });
  // The box is larger than the text field in it: a press anywhere on it writes there.
  document.addEventListener('mousedown', event => {
    const found = find();
    if (!found || found.disabled || !inside(event.target) || event.target === found || event.target.closest('button:enabled')) return;
    event.preventDefault();
    found.focus({preventScroll: true});
  }, true);
  // Text selected from the box to a point outside it ends in a click outside.
  document.addEventListener('pointerdown', event => { held = inside(event.target); }, true);
  document.addEventListener('keydown', () => { held = false; }, true);
  document.addEventListener('click', event => { if (open && !held && !inside(event.target)) show(false); }, true);
  document.addEventListener('keydown', event => { if (open && event.key === 'Escape' && !event.isComposing) show(false); }, true);
  // A click into a frame of the page, such as Copy all, is not seen here. Another window or app leaves the box open.
  window.addEventListener('blur', () => setTimeout(() => {
    if (open && document.activeElement && document.activeElement.tagName === 'IFRAME') show(false);
  }));
  function look() {
    planned = false;
    // An icon is drawn from a word, such as rate_review, which a screen reader would say before the button's name.
    document.querySelectorAll('.st-key-topnav [data-testid="stIconMaterial"]:not([aria-hidden])').forEach(
      icon => icon.setAttribute('aria-hidden', 'true'));
    const marked = mark(), found = find();
    if (!marked) return;
    const now = marked.dataset.place, before = seen[now] || marked.dataset;
    const sent = before.sent !== marked.dataset.sent, refused = before.refused !== marked.dataset.refused;
    // What was typed after sending is a new message: it stays.
    if (sent && texts[now] === sending[now]) delete texts[now];
    seen[now] = {sent: marked.dataset.sent, refused: marked.dataset.refused};
    if (now !== place) {
      const main = document.querySelector('[data-testid="stMain"]');
      if (place !== null && main) main.scrollTo(0, 0);
    }
    // A box that takes no text now is looked at again when it does.
    if (now !== place) box = null;
    if (open && (now !== place || !found || found.disabled)) show(false);
    if (!found || found.disabled || (found === box && !refused && !sent)) { place = now; return; }
    box = found;
    place = now;
    const text = texts[now] || '';
    if (found.value !== text) put(found, text);
    if (open && document.activeElement !== found) found.focus({preventScroll: true});
  }
  document.addEventListener('input', event => {
    const marked = mark();
    if (marked && event.target === find()) texts[marked.dataset.place] = event.target.value;
  }, true);
  const send = () => { const marked = mark(), found = find(); if (marked && found && found.value.trim()) { sending[marked.dataset.place] = found.value; setTimeout(() => show(false)); } };
  document.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing && event.target === find()) send();
  }, true);
  document.addEventListener('click', event => {
    if (event.target.closest('.st-key-composer [data-testid="stChatInputSubmitButton"]')) send();
  }, true);
  new MutationObserver(() => {
    if (!planned) { planned = true; requestAnimationFrame(look); }
  }).observe(document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['data-place', 'data-sent', 'data-refused', 'disabled']});
  look();
})()"""


def script():
    """The script as a JavaScript string, for the page itself to run once."""
    return json.dumps(_SCRIPT).replace("<", "\\u003c")
