"""Compile versioned chapter JSON from the already-audited public source."""
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from collections import Counter
import hashlib
import json
import math
import re

API = '/api/v1'
EDITION = 'kn'
WEB = '/kn/mudgala-purana/'
VERSE = re.compile(r'kh(\d+)-ch(\d+)-v(\d+)')
PRIVATE_ATTRIBUTES = re.compile(r' data-state="[^"]*"')
KNOWN_GAP = '5.41.35'
ALLOWED_EDITORIAL = {'invocation', 'refnote', 'colophon', 'review-entry'}
AVAILABLE = {'sanskrit': ['sa-Knda'], 'translations': ['kn']}


@dataclass
class Node:
    tag: str
    attrs: dict
    children: list = field(default_factory=list)

    def walk(self):
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.walk()

    def has(self, cls):
        return cls in self.attrs.get('class', '').split()

    def plain(self, exclude=()):
        if any(self.has(c) for c in exclude):
            return ''
        if self.tag == 'br':
            return '\n'
        return ''.join(x.plain(exclude) if isinstance(x, Node) else x for x in self.children)

    def nodes(self):
        return [x for x in self.children if isinstance(x, Node)]


class Tree(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.root = Node('', {})
        self.stack = [self.root]
        self.feed(html)
        self.close()
        if len(self.stack) != 1 or len(self.root.nodes()) != 1:
            raise ValueError('Invalid chapter body')

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs))
        self.stack[-1].children.append(node)
        if tag not in ('br', 'hr'):
            self.stack.append(node)

    def handle_endtag(self, tag):
        current = self.stack.pop()
        if current.tag != tag or not self.stack:
            raise ValueError(f'Unexpected closing tag {tag}')

    def handle_data(self, text):
        self.stack[-1].children.append(text)


def reader_path(k, c=None):
    return WEB + f'khanda-{k}/' + (f'{c}/' if c is not None else '')


def api_path(k=None, c=None):
    stem = f'{API}/editions/{EDITION}'
    if k is None:
        return stem + '.json'
    stem += f'/khandas/{k}'
    return stem + (f'/chapters/{c}.json' if c is not None else '.json')


def navigation(k, c):
    return {'id': f'{k}.{c}', 'number': c, 'apiUrl': api_path(k, c), 'webUrl': reader_path(k, c)}


def plain(p):
    return p.plain(('num', 'reading-uncertain')).strip()


def paragraphs(nodes, lang=None):
    return [p for p in nodes if p.tag == 'p' and
            (p.attrs.get('lang') == lang or (lang == 'kn' and p.has('meaning')))]


def reading(k, c, html):
    # Do not carry editorial workflow states into the new public API.
    html = PRIVATE_ATTRIBUTES.sub('', html)
    root = Tree(html).root.nodes()[0]
    if root.attrs.get('id') != f'ch{c}':
        raise ValueError(f'Chapter mismatch: {k}.{c}')
    nodes = list(root.walk())
    slokas = [n for n in nodes if VERSE.fullmatch(n.attrs.get('id', ''))]
    meanings = {n.attrs['data-meaning-for']: n for n in nodes if 'data-meaning-for' in n.attrs}
    if len(meanings) != sum('data-meaning-for' in n.attrs for n in nodes):
        raise ValueError(f'Duplicate meaning reference: {k}.{c}')
    verses = {}
    for v in slokas:
        anchor = v.attrs['id']
        vk, vc, number = map(int, VERSE.fullmatch(anchor).groups())
        ref = f'{k}.{c}.{number}'
        if (vk, vc) != (k, c) or ref in verses:
            raise ValueError(f'Unexpected verse reference: {anchor}')
        original = paragraphs(v.nodes(), 'sa-Knda')
        meaning = paragraphs(meanings.get(anchor, v).nodes(), 'kn')
        originals = [plain(p) for p in original]
        translations = [plain(p) for p in meaning]
        if not all(originals + translations) or len(originals) > 1 or len(translations) > 1:
            raise ValueError(f'Malformed verse content: {ref}')
        item = {
            'id': ref, 'number': number, 'anchor': anchor,
            'webUrl': reader_path(k, c) + '#' + anchor,
            'sanskrit': {'sa-Knda': originals[0]} if originals else {},
            'translations': {'kn': translations[0]} if translations and originals else {},
            'status': 'sourceGap' if ref == KNOWN_GAP else ('text' if originals else 'textUnavailable'),
        }
        # Notes are not translations. Do not fabricate a Sanskrit reading.
        if translations and not originals:
            item['note'] = {'language': 'kn', 'text': translations[0]}
        if ref == KNOWN_GAP and (originals or not translations or '೩೪ರಿಂದ ನೇರವಾಗಿ ೩೬ಕ್ಕೆ' not in translations[0]):
            raise ValueError('The known 5.41.35 numbering note changed')
        if any('data-reading-uncertain' in p.attrs for p in original):
            item['sanskritReadingUncertain'] = True
        if any(x.has('reading-uncertain') for p in meaning for x in p.walk()):
            item['translationReadingUncertain'] = True
        verses[ref] = item

    if not verses or set(meanings) - {v['anchor'] for v in verses.values()}:
        raise ValueError(f'Missing verse inventory or orphaned meaning: {k}.{c}')
    by_anchor = {v['anchor']: v['id'] for v in verses.values()}
    blocks = []
    for node in root.nodes():
        if node.tag == 'h2':
            continue
        name = node.attrs.get('class', '')
        anchor = node.attrs.get('id', '')
        if name == 'review-group':
            blocks.append({
                'type': 'verseGroup', 'anchor': anchor, 'label': node.attrs['aria-label'],
                'verseIds': [by_anchor[x.attrs['id']] for x in node.nodes() if x.has('review-sloka')],
            })
        elif anchor in by_anchor:
            blocks.append({'type': 'verse', 'verseId': by_anchor[anchor]})
        elif name in ALLOWED_EDITORIAL:
            kind = ('sourceNote' if name == 'refnote' else 'colophon'
                    if name == 'colophon' or anchor.endswith('-colophon') else 'invocation')
            b = {'type': kind, 'paragraphs': []}
            if anchor:
                b['anchor'] = anchor
            for part in node.walk():
                if part.tag in ('p', 'h2', 'h3'):
                    value = {'text': plain(part)}
                    if 'lang' in part.attrs:
                        value['language'] = part.attrs['lang']
                    if part.tag.startswith('h'):
                        value['role'] = 'heading'
                    links = [{'url': link.attrs['href'], 'label': link.plain()} for link in part.walk()
                             if link.tag == 'a']
                    if links:
                        value['links'] = links
                    b['paragraphs'].append(value)
            blocks.append(b)
        else:
            raise ValueError(f'Unmapped chapter block: {k}.{c}: {node.tag} {node.attrs}')

    order = [v for b in blocks for v in (b.get('verseIds') or ([b['verseId']] if 'verseId' in b else []))]
    if order != list(verses) or [v['number'] for v in verses.values()] != sorted(v['number'] for v in verses.values()):
        raise ValueError(f'Verse order changed: {k}.{c}')
    return {
        **navigation(k, c), 'khanda': k,
        'verses': list(verses.values()), 'blocks': blocks,
        'readerHtml': html,
    }


def serialized(data):
    return (json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def emit(out, path, data):
    target = out / path.lstrip('/')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(serialized(data))


def load(out, k, c):
    return json.loads((out / api_path(k, c).lstrip('/')).read_text(encoding='utf-8'))


def build(out, counts, sources, audio_manifest=None):
    # Audio is additive and separate from the text-only contentRevision.
    # Future chapters enter through the same per-verse manifest and source hash.
    audio_manifest = audio_manifest or {}
    audio_ids = set()
    # A deterministic digest over ordered chapter records identifies the published
    # snapshot. Clients should persist/recheck this when staging offline downloads.
    revision = hashlib.sha256()
    chapters = {}
    for k, count in enumerate(counts, 1):
        for c, html in sources(k, count):
            chapter = reading(k, c, html)
            revision.update(serialized(chapter))
            for verse in chapter['verses']:
                clip = audio_manifest.get(verse['id'])
                if clip is None:
                    continue
                audio_ids.add(verse['id'])
                source = verse['sanskrit'].get('sa-Knda')
                if (verse['status'] != 'text' or not source or verse.get('sanskritReadingUncertain')
                        or hashlib.sha256(source.encode('utf-8')).hexdigest() != clip.get('sourceSha256')):
                    raise ValueError(f"Audio source mismatch: {verse['id']}")
                sha = clip['sha256']
                url = f"/redesign-assets/audio/{verse['id'].replace('.', '-')}.{sha[:12]}.mp3"
                if (not re.fullmatch(r'[a-f0-9]{64}', sha) or clip['url'] != url
                        or clip['mediaType'] != 'audio/mpeg' or clip['language'] != 'sa'
                        or clip['kind'] != 'synthetic-chant' or clip['generator'] != 'Vāgdhenu'
                        or not math.isfinite(clip['durationSeconds']) or clip['durationSeconds'] <= 0
                        or hashlib.sha256((out / url[1:]).read_bytes()).hexdigest() != sha):
                    raise ValueError(f"Invalid audio clip: {verse['id']}")
                verse['audio'] = clip
            chapters[k, c] = chapter

    if audio_ids != set(audio_manifest):
        raise ValueError("Orphaned verse audio entries")
    if len(chapters) != sum(counts):
        raise ValueError('Chapter count mismatch')
    rev = revision.hexdigest()
    meta = {'apiVersion': 1, 'contentRevision': rev, 'edition': EDITION}
    summaries = []
    totals = Counter()
    for k, count in enumerate(counts, 1):
        index = []
        for c in range(1, count + 1):
            chapter = chapters[k, c]
            metrics = dict(Counter(v['status'] for v in chapter['verses']))
            totals.update(metrics)
            index.append({**navigation(k, c), 'verseCount': metrics.get('text', 0)})
            prev = ((k, c - 1) if c > 1 else ((k - 1, counts[k - 2]) if k > 1 else None))
            nxt = ((k, c + 1) if c < count else ((k + 1, 1) if k < len(counts) else None))
            emit(out, api_path(k, c), {**meta, **chapter, 'languages': AVAILABLE,
                                     'previous': navigation(*prev) if prev else None,
                                     'next': navigation(*nxt) if nxt else None})
        summary = {'number': k, 'chapterCount': count, 'webUrl': reader_path(k), 'apiUrl': api_path(k)}
        summaries.append(summary)
        emit(out, api_path(k), {**meta, **summary, 'chapters': index})
    if totals['sourceGap'] != 1:
        raise ValueError('Expected precisely one documented source numbering note')
    edition = {
        'code': 'kn', 'title': 'ಮುದ್ಗಲ ಪುರಾಣ', 'webUrl': WEB, 'apiUrl': api_path(),
        'languages': AVAILABLE, 'khandaCount': len(counts), 'chapterCount': sum(counts),
        'verseCountsByStatus': dict(totals),
    }
    emit(out, api_path(), {**meta, **edition, 'khandas': summaries,
                          'downloads': {'pdf': '/book/mudgala-purana-nine-khandas-kannada.pdf',
                                        'epub': '/book/mudgala-purana.epub'}})
    emit(out, API + '/catalog.json', {'apiVersion': 1, 'contentRevision': rev,
                                     'title': 'Mudgala Purana', 'editions': [edition]})
    print(f'PASS: content API {sum(counts)} chapters, {dict(totals)}, revision {rev[:12]}')
