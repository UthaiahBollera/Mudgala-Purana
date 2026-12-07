"""Reviewed decorative artwork for the public reader, never the canonical API or books."""

import json
import re
from html import escape
from html.parser import HTMLParser

from content_api import VERSE


class Boundaries(HTMLParser):
    """Map each verse to the end of its enclosing top-level reading block."""

    def __init__(self, html):
        super().__init__(convert_charrefs=False)
        self.lines = [0] + [m.end() for m in re.finditer('\n', html)]
        self.depth = 0
        self.verses = []
        self.ends = {}
        self.feed(html)
        self.close()
        assert self.depth == 0

    def handle_starttag(self, tag, attrs):
        anchor = dict(attrs).get('id', '')
        if VERSE.fullmatch(anchor):
            self.verses.append(int(anchor.rsplit('-v', 1)[1]))
        if tag not in ('br', 'hr'):
            self.depth += 1

    def handle_endtag(self, tag):
        self.depth -= 1
        if self.depth != 1:
            return
        line, column = self.getpos()
        end = self.lines[line - 1] + column + len(tag) + 3
        for number in self.verses:
            assert number not in self.ends
            self.ends[number] = end
        self.verses.clear()


def load(site):
    manifest = json.loads((site / 'redesign/content/watercolor.json').read_text())
    files = set()
    for reference, plates in manifest.items():
        assert re.fullmatch(r'[1-9]\.\d+', reference) and plates
        for p in plates:
            name = p['file']
            assert re.fullmatch(r'k\d+-c\d+-v\d{3}-\d{3}\.webp', name) and name not in files
            assert (site / 'redesign/static/watercolor' / name).is_file(), name
            assert 0 < p['start'] <= p['end'] and 0 < p['height'] <= 1920 and p['width'] in (960, 720, 560, 400)
            assert p['titleKn'].strip() and p['captionKn'].strip()
            files.add(name)
    return manifest


def illustrate(html, plates, assets, code):
    by_verse = Boundaries(html).ends
    additions = {}
    for p in plates:
        assert p['start'] in by_verse and p['end'] in by_verse, p['file']
        end = by_verse[p['end']]
        localized = p.get('translations', {}).get(code)
        language = code if localized else 'kn'
        alt = localized['alt'] if localized else p['titleKn']
        caption = localized['caption'] if localized else p['captionKn']
        additions.setdefault(end, []).append(
            f'<figure class="story-art" lang="{language}" dir="ltr" data-after-verse="{p["end"]}">'
            f'<img src="{assets}watercolor/{p["file"]}" width="{p["width"]}" height="{p["height"]}" '
            f'alt="{escape(alt, quote=True)}" loading="lazy" decoding="async">'
            f'<figcaption>{escape(caption)}</figcaption></figure>'
        )
    for end, markup in sorted(additions.items(), reverse=True):
        html = html[:end] + ''.join(markup) + html[end:]
    return html


def opener(k, assets, fallback):
    alts = {
        1: 'ಸಿಂಹವನ್ನೇರಿದ ವಕ್ರತುಂಡ',
        2: 'ಮೂಷಕವನ್ನೇರಿದ ಏಕದಂತನ ಸಮೀಪ ಸಿದ್ಧಿ ಮತ್ತು ಬುದ್ಧಿ',
    }
    if k not in alts:
        return fallback
    return (f'<img class="khanda-art" src="{assets}watercolor/khanda-{k}.webp" '
            f'width="960" height="640" alt="{alts[k]}" decoding="async">')
