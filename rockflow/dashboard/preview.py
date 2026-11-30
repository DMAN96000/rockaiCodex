"""Make model-generated HTML safe to look at.

Three independent layers, so one gap cannot expose credentials, local files or the network:
1. This sanitizer rebuilds the document without scripts, embedded content, links, external
   URLs, event handlers or meta refreshes.
2. A Content-Security-Policy that allows only inline styles and data: images is placed first.
3. The dashboard renders the result in an iframe with an empty sandbox attribute: no scripts,
   an opaque origin, no forms, popups or navigation of the dashboard.
"""
from html import escape
from html.parser import HTMLParser
import re

CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; "
       "form-action 'none'; base-uri 'none'; frame-src 'none'; object-src 'none'")
DROP_WITH_CONTENT = {"script", "noscript", "iframe", "frame", "frameset", "object", "embed", "applet", "template",
                     "portal", "title", "textarea", "select", "math"}
DROP_TAG_ONLY = {"html", "head", "body", "link", "meta", "base", "form", "input", "button"}
VOID = {"area", "br", "col", "hr", "img", "source", "track", "wbr", "link", "meta", "base", "input"}
URL_ATTRIBUTES = {"href", "xlink:href", "src", "srcset", "poster", "data", "action", "formaction", "ping",
                  "background", "lowsrc", "dynsrc", "cite", "longdesc", "manifest", "codebase", "usemap"}
_SAFE_IMAGE = re.compile(r"\s*data:image/(?:png|gif|jpeg|webp);base64,[a-z0-9+/=\s]*\Z", re.I)
_CSS_URL = re.compile(r"url\s*\((?!\s*['\"]?\s*data:image/(?:png|gif|jpeg|webp);)[^)]*\)|@import[^;]*;?|expression\s*\(",
                      re.I)


def _clean_css(css):
    return _CSS_URL.sub("", css.replace("\\", ""))


class _Sanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out = []
        self.skipping = []       # stack of dropped elements whose content is also dropped
        self.in_style = False

    def _attributes(self, tag, attrs):
        kept = []
        for name, value in attrs:
            name = name.lower()
            value = value or ""
            if name.startswith("on") or name in ("srcdoc", "formtarget", "target", "http-equiv"):
                continue
            if name in URL_ATTRIBUTES:
                if name == "href" and value.strip().startswith("#"):
                    kept.append((name, value))
                elif name == "src" and tag == "img" and _SAFE_IMAGE.match(value):
                    kept.append((name, value))
                continue
            if name == "style":
                value = _clean_css(value)
            kept.append((name, value))
        return "".join(f' {name}="{escape(value, quote=True)}"' for name, value in kept)

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if self.skipping:
            if tag in DROP_WITH_CONTENT:
                self.skipping.append(tag)
            return
        if tag in DROP_WITH_CONTENT:
            if tag not in VOID:
                self.skipping.append(tag)
            return
        if tag in DROP_TAG_ONLY:
            return
        if tag == "style":
            self.in_style = True
        self.out.append(f"<{tag}{self._attributes(tag, attrs)}>")

    def handle_startendtag(self, tag, attrs):
        tag = tag.lower()
        if self.skipping or tag in DROP_WITH_CONTENT or tag in DROP_TAG_ONLY:
            return
        self.out.append(f"<{tag}{self._attributes(tag, attrs)}>")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if self.skipping:
            if tag == self.skipping[-1]:
                self.skipping.pop()
            return
        if tag in DROP_WITH_CONTENT or tag in DROP_TAG_ONLY or tag in VOID:
            return
        if tag == "style":
            self.in_style = False
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if self.skipping:
            return
        self.out.append(_clean_css(data) if self.in_style else escape(data, quote=False))

    def handle_entityref(self, name):
        if not self.skipping:
            self.out.append(f"&{name};")

    def handle_charref(self, name):
        if not self.skipping:
            self.out.append(f"&#{name};")

    def handle_comment(self, data):
        return

    def handle_decl(self, decl):
        return

    def handle_pi(self, data):
        return

    def unknown_decl(self, data):
        return


def safe_preview(html):
    """A standalone document that renders the markup and styles of html and can do nothing else."""
    parser = _Sanitizer()
    parser.feed(str(html))
    parser.close()
    body = "".join(parser.out)
    return ('<!doctype html><html><head><meta charset="utf-8">'
            f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
            f"</head><body>{body}</body></html>")


def preview_frame(html, height=380, title="HTML preview"):
    """Markup for a fully sandboxed iframe showing a sanitized preview."""
    return (f'<iframe title="{escape(title, quote=True)}" sandbox="" referrerpolicy="no-referrer" '
            f'loading="lazy" style="width:100%;height:{int(height)}px;border:1px solid #cfc7b8;'
            f'border-radius:6px;background:#fff" srcdoc="{_attribute(safe_preview(html))}"></iframe>')


def _attribute(value):
    """Escape for a double-quoted attribute on one line, so markdown keeps the iframe tag whole."""
    return escape(value, quote=True).replace("\r", "").replace("\n", "&#10;")
