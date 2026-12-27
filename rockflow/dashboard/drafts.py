"""Keeps a half-typed message for each project, in the browser page's memory only. No Streamlit here.

Streamlit draws the message box anew when its hint changes, and leaves it out of a page that does not show it, so the text
in it would be lost on opening another project. This script writes down what is typed, per project, and puts it back. The
server says which project the box belongs to, and when a message was taken or refused, in the marker drawn before it.
"""
from html import escape
import json


def marker(place, sent, refused):
    """An invisible element. place: what the box writes to. sent, refused: how many of its messages were."""
    return (f'<span class="rf-draft" data-place="{escape(str(place), quote=True)}" data-sent="{int(sent)}" '
            f'data-refused="{int(refused)}"></span>')


_SCRIPT = """(() => {
  const texts = {}, seen = {}, sending = {};
  let box = null, place = null, planned = false;
  const mark = () => document.querySelector('.rf-draft');
  const find = () => document.querySelector('.st-key-composer textarea');
  function put(element, text) {
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(element, text);
    element.dispatchEvent(new Event('input', {bubbles: true}));
  }
  function look() {
    planned = false;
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
    if (!found || found.disabled || (found === box && !refused && !sent)) { place = now; return; }
    box = found;
    place = now;
    const text = texts[now] || '';
    if (found.value !== text) put(found, text);
  }
  document.addEventListener('input', event => {
    const marked = mark();
    if (marked && event.target === find()) texts[marked.dataset.place] = event.target.value;
  }, true);
  const send = () => { const marked = mark(), found = find(); if (marked && found) sending[marked.dataset.place] = found.value; };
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
