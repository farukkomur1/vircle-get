#!/usr/bin/env python3
"""Build the language pages (/de/, /ja/, ...) from /index.html.

/index.html (English) is the only page to edit by hand. This script copies it
once per language in _i18n/strings.json, swaps the English text for that
language's strings, and writes <dir>/index.html. Run it after every change to
index.html or strings.json, and commit the output:

    python3 _i18n/build.py

`python3 _i18n/build.py --check` writes nothing and fails if a committed page
differs from what it would build (run it before pushing).

The developer comments in index.html are left out of the copies.

Every English fragment below must appear in index.html exactly as written (the
script stops if one is missing), so an edit to the English copy that is not
mirrored here fails loudly instead of shipping a half-English page.

The pages carry no extra script: the script in index.html is copied as is.
This folder starts with an underscore, so GitHub Pages (Jekyll) does not
publish it.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://get.vircle.ai/"

ALTS_EN = [
    "Create AI helpers for every part of your life",
    "Your personal AI experts, mentors, assistants and friends",
    "An AI that initiates, not just reacts",
    "Let AI be part of your daily life",
    "Smart reminders that actually remember you",
]


def esc(s):
    """Escape for an attribute value or text node, leaving markup we wrote alone."""
    return html.escape(s, quote=True)


def swaps(d, p):
    """(English fragment, replacement, expected count) for one language."""
    s = [
        ('<html lang="en">', f'<html lang="{p["lang"]}">', 1),
        ("<title>Get Vircle</title>", f"<title>{esc(p['title'])}</title>", 1),
        ('content="AI characters you play by text."', f'content="{esc(p["desc"])}"', 2),
        ('<meta property="og:title" content="Vircle: AI Character Chat">',
         f'<meta property="og:title" content="{esc(p["title"])}">', 1),
        ('<meta property="og:url" content="https://get.vircle.ai/">',
         f'<meta property="og:url" content="{SITE}{d}/">', 1),
        ('<meta property="og:locale" content="en_US">',
         f'<meta property="og:locale" content="{p["locale"]}">', 1),
        ('<link rel="canonical" href="https://get.vircle.ai/">',
         f'<link rel="canonical" href="{SITE}{d}/">', 1),
        ("<h1>AI characters you play by <em>text</em>.</h1>", f"<h1>{p['h1']}</h1>", 1),
        ('<p class="sub">Stories and companions that reply like people.</p>',
         f'<p class="sub">{esc(p["sub"])}</p>', 1),
        (">Get Vircle</a>", f">{esc(p['btn'])}</a>", 1),
        ('<p class="tiny">Free to download, optional Premium. iPhone and Android. Rated 17+.</p>',
         f'<p class="tiny">{esc(p["tiny"])}</p>', 1),
        ('alt="QR code: scan it with your phone to get Vircle"', f'alt="{esc(p["qralt"])}"', 1),
        ("<p><b>On a computer?</b>Scan the code with your phone's camera.</p>",
         f"<p>{p['desk']}</p>", 1),
        ("<b>Store didn't open?</b>", f"<b>{esc(p['nostore'])}</b>", 1),
        ('Tap the menu at the top right <span class="menus" aria-hidden="true">(<span class="dots">&#8943;</span> or <span class="dots">&#8942;</span>)</span>, then\n'
         '  <b style="display:inline">Open in browser</b> or <b style="display:inline">Open in external browser</b>, and tap the button again.',
         p["tip"], 1),
        ('aria-label="App screenshots"', f'aria-label="{esc(p["aria"])}"', 1),
        ('<p class="foot">AI-generated characters; every story is fiction.</p>',
         f'<p class="foot">{esc(p["foot"])}</p>', 1),
        (">Privacy</a>", f">{esc(p['privacy'])}</a>", 1),
        (">Terms</a>", f">{esc(p['terms'])}</a>", 1),
        (">Support: info@vircle.ai</a>", f">{esc(p['support'])}: info@vircle.ai</a>", 1),
        ('<a href="/" hreflang="en" lang="en" aria-current="page">',
         '<a href="/" hreflang="en" lang="en">', 1),
        (f'<a href="/{d}/" hreflang="{p["lang"]}" lang="{p["lang"]}">',
         f'<a href="/{d}/" hreflang="{p["lang"]}" lang="{p["lang"]}" aria-current="page">', 1),
    ]
    assert len(p["alts"]) == len(ALTS_EN)
    for en, tr in zip(ALTS_EN, p["alts"]):
        s.append((f'alt="{en}"', f'alt="{esc(tr)}"', 1))
    return s


def strip_comments(page):
    """Drop HTML and block comments; index.html keeps the notes."""
    page = re.sub(r"\n?<!--.*?-->\n?", "\n", page, flags=re.S)
    page = re.sub(r"[ \t]*/\*.*?\*/[ \t]*\n?", "", page, flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", page)


def main():
    check = "--check" in sys.argv[1:]
    stale = []
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
        src = f.read()
    with open(os.path.join(ROOT, "_i18n", "strings.json"), encoding="utf-8") as f:
        pages = json.load(f)["pages"]
    for d, p in pages.items():
        out = src
        for en, tr, n in swaps(d, p):
            got = out.count(en)
            if got != n:
                raise SystemExit(f"{d}: expected {n}x {en!r} in index.html, found {got}")
            out = out.replace(en, tr)
        out = strip_comments(out)
        out = out.replace(
            "<!doctype html>\n",
            "<!doctype html>\n<!-- Generated from /index.html by _i18n/build.py. "
            "Edit those, not this file. -->\n", 1)
        if re.search(r"<em>.*</em>.*<em>", p["h1"]) or "<em>" not in p["h1"]:
            raise SystemExit(f"{d}: the h1 needs exactly one <em> word")
        path = os.path.join(ROOT, d, "index.html")
        if check:
            try:
                with open(path, encoding="utf-8") as f:
                    if f.read() != out:
                        stale.append(d)
            except FileNotFoundError:
                stale.append(d)
            continue
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(out)
        print(f"wrote {d}/index.html")
    if check:
        if stale:
            raise SystemExit("out of date, run python3 _i18n/build.py: " + ", ".join(stale))
        print("language pages are up to date")


if __name__ == "__main__":
    main()
