"""Web-only chapter reading affordances."""
import re


def verse_permalink(text):
    """Decorate the reading view without editing the API or EPUB text."""
    block = re.compile(
        r'(<(?:article|section)\b[^>]*\bid="kh\d+-ch\d+-v(\d+)"[^>]*>)'
        r'(<h2><a [^>]*>[^<]*</a></h2>)?'
    )

    def render(match):
        opening, number, _ = match.groups()
        n = int(number)
        if 'tabindex=' not in opening:
            opening = opening[:-1] + ' tabindex="-1">'
        return (opening + f'<div class="verse-label" id="verse-{n}" lang="kn">'
                f'<a class="verse-permalink" href="#verse-{n}">ಶ್ಲೋಕ {n}</a></div>')

    enhanced = block.sub(render, text)
    # Source groups label their meaning in h3; ungrouped blocks use a small link.
    enhanced = re.sub(
        r'(<section class="review-meaning"><h3>)([೦-೯0-9]+)(</h3>)',
        lambda m: f'{m[1]}ಅರ್ಥ {int(m[2])}{m[3]}',
        enhanced,
    )
    return re.sub(
        r'<a class="num" href="#kh\d+-ch\d+-v(\d+)"[^>]*>[^<]*</a>',
        lambda m: f'<a class="num" href="#verse-{int(m[1])}">ಅರ್ಥ {int(m[1])}</a>',
        enhanced,
    )
