""" Terms and conditions handler and updates accordingly, to all APKs, just to make sure outdated ones don't get updated..
"""
import html
import os
import re
import threading

_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'legal')
_FILES = {'terms': 'terms.md', 'privacy': 'privacy.md'}
_cache = {}
_lock = threading.Lock()

_VERSION = re.compile(r'\*\*Version\s+([0-9]+(?:\.[0-9]+)*)')
# [SUPPORT EMAIL ADDRESS], [X], [24 months], [YOUR NAME OR TRADING\nNAME] ...
# but not a markdown link, whose ] is followed by (.

# functions are over powered
_PLACEHOLDER = re.compile(r'\[[A-Z0-9£$][^\]]{0,160}\](?!\()')
# The drafts carry notes-to-self as quoted blocks opening in capitals:
# "> **TO DECIDE — ...", "> **NOTE FOR ETHAN - ...", "> **DECISION ...".
# Any one of them left in means the document is not finished.
_NOTE = re.compile(r'^>\s*\*\*([A-Z][A-Z0-9 ,\'’]{4,}[A-Z])', re.M)


def _load(name):
    path = os.path.join(_DIR, _FILES[name])
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return None
    with _lock:
        hit = _cache.get(name)
        if hit and hit[0] == mtime:
            return hit[1]
    try:
        with open(path, encoding='utf-8') as fh:
            text = fh.read()
    except OSError:
        return None
    holes = sorted(set(m.group(0).replace('\n', ' ') for m in _PLACEHOLDER.finditer(text)))
    holes += ['note "%s"' % m.group(1).strip() for m in _NOTE.finditer(text)]
    m = _VERSION.search(text)
    doc = {
        'version': m.group(1) if m else '',
        'html': render(text),
        'holes': holes,
        'published': bool(m) and not holes,
    }
    with _lock:
        _cache[name] = (mtime, doc)
    return doc


def document(name):
    """The parsed document, or None if the file is missing."""
    return _load(name)


def terms_version():
    """The version users must accept, or '' when the Terms are not published.

    '' is the off switch: signup then asks for the age confirmation only, and
    nobody is sent to the consent gate over Terms that do not exist yet.
    """
    doc = _load('terms')
    privacy = _load('privacy')
    if not doc or not doc['published'] or not privacy or not privacy['published']:
        return ''
    return doc['version']


def status():
    """For the console: what is still missing before these can go live."""
    out = {}
    for name in _FILES:
        doc = _load(name)
        out[name] = ({'present': False} if not doc else
                     {'present': True, 'version': doc['version'],
                      'published': doc['published'], 'holes': doc['holes']})
    return out


# ---------------------------------------------------------------------------
# A deliberately small markdown renderer.
#
# Small because it only has to handle what these two documents actually use,
# and because every line of it runs on text that ends up inside the app. It
# escapes FIRST and only then adds tags back, so nothing in the source can
# smuggle markup through — the worst a typo can do is render oddly.
# Links are limited to http, https and mailto for the same reason.
# ---------------------------------------------------------------------------
_LINK = re.compile(r'\[([^\]]+)\]\(((?:https?://|mailto:)[^)\s]+)\)')


def _inline(text):
    t = html.escape(text, quote=True)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![*\w])\*([^*\n]+)\*(?![*\w])', r'<em>\1</em>', t)
    t = re.sub(r'(?<![\w])_([^_\n]+)_(?![\w])', r'<em>\1</em>', t)
    t = _LINK.sub(lambda m: '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>'
                  % (m.group(2), m.group(1)), t)
    return t


def _table(rows):
    def cells(line):
        line = line.strip()
        if line.startswith('|'):
            line = line[1:]
        if line.endswith('|'):
            line = line[:-1]
        return [c.strip() for c in line.split('|')]
    head = cells(rows[0])
    body = [cells(r) for r in rows[2:]] if len(rows) > 1 and re.match(r'^\s*\|?[\s:|-]+\|?\s*$', rows[1]) \
        else [cells(r) for r in rows[1:]]
    out = ['<div class="legal-table"><table><thead><tr>']
    out += ['<th>%s</th>' % _inline(c) for c in head]
    out.append('</tr></thead><tbody>')
    for r in body:
        out.append('<tr>' + ''.join('<td>%s</td>' % _inline(c) for c in r) + '</tr>')
    out.append('</tbody></table></div>')
    return ''.join(out)


def render(md):
    lines = md.replace('\r\n', '\n').split('\n')
    out, para, i = [], [], 0

    def flush():
        if para:
            out.append('<p>%s</p>' % _inline(' '.join(s.strip() for s in para)))
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            flush()
            i += 1
            continue
        h = re.match(r'^(#{1,4})\s+(.*)$', s)
        if h:
            flush()
            n = len(h.group(1))
            out.append('<h%d>%s</h%d>' % (n, _inline(h.group(2)), n))
            i += 1
            continue
        if re.match(r'^(-{3,}|\*{3,})$', s):
            flush()
            out.append('<hr>')
            i += 1
            continue
        if s.startswith('|'):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(lines[i])
                i += 1
            out.append(_table(rows))
            continue
        if s.startswith('>'):
            flush()
            quote = []
            while i < len(lines) and lines[i].strip().startswith('>'):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            out.append('<blockquote>%s</blockquote>' % render('\n'.join(quote)))
            continue
        lm = re.match(r'^([-*]|\d+\.)\s+(.*)$', s)
        if lm:
            flush()
            ordered = lm.group(1)[0].isdigit()
            items = []
            while i < len(lines):
                cur = lines[i]
                m2 = re.match(r'^\s*([-*]|\d+\.)\s+(.*)$', cur)
                if m2 and (m2.group(1)[0].isdigit()) == ordered:
                    items.append(m2.group(2))
                elif cur.strip() and cur.startswith((' ', '\t')) and items:
                    items[-1] += ' ' + cur.strip()     # a wrapped continuation line
                else:
                    break
                i += 1
            tag = 'ol' if ordered else 'ul'
            out.append('<%s>%s</%s>' % (tag, ''.join('<li>%s</li>' % _inline(t) for t in items), tag))
            continue
        para.append(line)
        i += 1
    flush()
    return '\n'.join(out)


PAGE = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{ --bg:#fbfaf7; --fg:#22201c; --muted:#6b665d; --line:#e4e0d7; --accent:#3d7a5a; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg:#16171a; --fg:#e8e6e1; --muted:#9a968e; --line:#2c2e33; --accent:#7cc39c; }}
}}
body {{ margin:0; background:var(--bg); color:var(--fg);
       font:16px/1.6 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
main {{ max-width:760px; margin:0 auto; padding:24px 16px 64px; }}
h1 {{ font-size:1.7rem; line-height:1.25; }} h2 {{ margin-top:2rem; font-size:1.25rem; }}
a {{ color:var(--accent); }} hr {{ border:0; border-top:1px solid var(--line); margin:2rem 0; }}
blockquote {{ margin:1rem 0; padding:.5rem 1rem; border-left:3px solid var(--line); color:var(--muted); }}
code {{ font-size:.9em; background:var(--line); padding:0 .3em; border-radius:4px; }}
.legal-table {{ overflow-x:auto; }} table {{ border-collapse:collapse; width:100%; font-size:.92rem; }}
th, td {{ text-align:left; vertical-align:top; padding:.5rem; border-bottom:1px solid var(--line); }}
.note {{ color:var(--muted); }}
</style></head><body><main>{body}</main></body></html>'''


def page(name):
    """A complete public HTML page for /legal/terms and /legal/privacy."""
    title = 'VuliStudy Terms of Use' if name == 'terms' else 'VuliStudy Privacy Notice'
    doc = _load(name)
    if not doc or not doc['published']:
        body = ('<h1>%s</h1><p class="note">This document is being finalised and '
                'will appear here shortly.</p>' % html.escape(title))
    else:
        body = doc['html']
    return PAGE.format(title=html.escape(title), body=body)
