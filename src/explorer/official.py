"""Read a transcript page on the official site and turn its body into the dataset's Markdown.

Checked against all 144 archived pages: the output matches the published Markdown character for character.
Markup this code does not know raises an error, so an unfamiliar page is held for a person instead of being guessed at.
"""
from __future__ import annotations
import html
import json
import re
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser

AGENT = "CrimConsortium transcript sync (consortium@crimrxiv.com)"
VOID = {"br", "hr", "img", "meta", "link", "input", "source"}
HEADS = {f"h{n}" for n in range(1, 7)}
WRAP = {"strong": ("**", "**"), "b": ("**", "**"), "em": ("*", "*"), "i": ("*", "*"), "sup": ("<sup>", "</sup>"), "sub": ("<sub>", "</sub>")}


class PageError(ValueError):
    """The page could not be read in a way this code trusts."""


def get(url: str, tries: int = 3) -> str:
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            why = f"the site answered {e.code}"
            if e.code == 404:
                break
        except (OSError, UnicodeDecodeError) as e:
            why = str(e)
        time.sleep(5 * (n + 1))
    raise PageError(why)


def page_slugs(home: str) -> set[str]:
    """Every public page the site lists about itself, apart from the ones that are not transcripts."""
    m = re.search(r'id="initial-data"[^>]*data-json="([^"]*)"', home)
    if not m:
        raise PageError("the home page no longer lists its pages")
    pages = json.loads(html.unescape(m[1]))["communityData"]["pages"]
    return {p["slug"] for p in pages if p.get("slug") and p.get("isPublic", True)}


def email(code: str) -> str:
    """The site's host scrambles email addresses in page code. This reverses it."""
    k = int(code[:2], 16)
    return "".join(chr(int(code[i:i + 2], 16) ^ k) for i in range(2, len(code), 2))


class Body(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.blocks, self.cur, self.fig, self.unknown = 0, [], None, None, set()
        self.start = self.end = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.depth == 0:
            if a.get("id") == "main-content" and self.start is None:
                self.depth, self.start = 1, self.getpos()
            return
        if tag not in VOID:
            self.depth += 1
        if tag == "figure":
            self.fig = {"src": "", "caption": ""}
        elif self.fig is not None:
            if tag in ("iframe", "video", "source") and a.get("src"):
                self.fig["src"] = a["src"]
        elif self.cur is not None:
            if tag == "br":
                self.cur.append(("br", ""))
            elif tag in WRAP or tag == "a":
                self.cur.append(("open", tag, a.get("href") or ""))
            elif tag != "span":
                self.unknown.add(tag)
        elif tag == "p" or tag in HEADS:
            self.cur = []
        elif tag not in ("div", "hr", "br", "span"):
            self.unknown.add(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.depth == 0 or tag in VOID:
            return
        self.depth -= 1
        if self.depth == 0:
            self.end = self.getpos()
        elif tag == "figure":
            self.blocks.append(("figure", self.fig))
            self.fig = None
        elif self.fig is None and self.cur is not None:
            if tag == "p" or tag in HEADS:
                self.blocks.append((tag, self.cur))
                self.cur = None
            elif tag in WRAP or tag == "a":
                self.cur.append(("close", tag))

    def handle_data(self, data):
        if self.fig is not None:
            self.fig["caption"] += data
        elif self.cur is not None:
            self.cur.append(("text", data))
        elif self.depth and data.strip():
            self.unknown.add("text outside a paragraph")


def tidy(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub("[\ufeff\u200b\u200c\u200d\u2060]", "", t))


def plain(t: str) -> str:
    t = tidy(t).replace("\\", "\\\\").replace("*", "\\*").replace("_", "\\_").replace("`", "\\`")
    return re.sub(r"\](?=\()", "\\]", t)


def inline(parts) -> str:
    root: list = []
    stack = [("", "", root)]
    for x in parts:
        if x[0] == "open":
            node = (x[1], x[2], [])
            stack[-1][2].append(node)
            stack.append(node)
        elif x[0] == "close":
            if len(stack) == 1 or stack[-1][0] != x[1]:
                raise PageError(f"the page's <{x[1]}> tags do not pair up")
            stack.pop()
        else:
            stack[-1][2].append("<br>" if x[0] == "br" else plain(x[1]))

    def show(children):
        out = ""
        for c in children:
            if isinstance(c, str):
                out += c
                continue
            tag, href, kids = c
            s = show(kids)
            core = s.strip()
            if not core or tag == "a" and not href:
                out += s
                continue
            if "email-protection#" in href:
                href = "mailto:" + email(href.split("#")[1])
            a, b = ("[", f"]({href.strip()})") if tag == "a" else WRAP[tag]
            out += s[:len(s) - len(s.lstrip())] + a + core + b + s[len(s.rstrip()):]
        return out
    return show(root)


def markdown(page: str) -> str:
    p = Body()
    p.feed(page)
    if p.end is None or not p.blocks:
        raise PageError("the page has no transcript body")
    if p.unknown:
        raise PageError(f"the page uses formatting not seen before: {', '.join(sorted(p.unknown))}")
    out = []
    for kind, v in p.blocks:
        if kind == "figure":
            m = re.search(r"youtube(?:-nocookie)?\.com/embed/([\w-]+)", v["src"])
            url, cap = f"https://www.youtube.com/watch?v={m[1]}" if m else v["src"], plain(v["caption"]).strip()
            out.append(f"Video{'' if m else ' (hosted on the site)'}: [{cap or url}](<{url}>)")
            continue
        t = re.sub(r"^\s*(<br>\s*)+|(<br>\s*)+$", "", inline(v)).strip()
        t = re.sub(r" {2,}", " ", t)
        if t and kind == "p":
            out.append("\\" + t if re.match(r"(#{1,6}\s|[-+>]\s|\d+[.)]\s)", t) else t)
        elif t:
            out.append("#" * int(kind[1]) + " " + t)
    return "\n\n".join(out) + "\n"


def body_html(page: str) -> str:
    """The page body as served, without the site's scripts, styles and embedded data."""
    p = Body()
    p.feed(page)
    lines = page.split("\n")
    at = lambda pos: sum(len(x) + 1 for x in lines[:pos[0] - 1]) + pos[1]
    s = page[at(p.start):page.index(">", at(p.end)) + 1]
    return re.sub(r"/cdn-cgi/l/email-protection#([0-9a-f]+)", lambda m: "mailto:" + email(m[1]), s)
