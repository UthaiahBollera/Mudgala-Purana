"""Make separate public Khanda PDFs (local editorial tool; requires pypdf)."""
import hashlib
import json
from pathlib import Path

from pypdf import PdfReader, PdfWriter

download_dir = Path(__file__).resolve().parents[1] / 'downloads'
source = download_dir / 'mudgala-purana-nine-khandas-kannada.pdf'
expected = 'c6a9807cef0e58ccd3ca49e4fd72cb074980b92963ac290573b43472b804752a'
assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
reader = PdfReader(source)
assert len(reader.pages) == 2859
# One-based physical pages identified by the master PDF's table of contents
# and checked against the nine individual Khanda title pages.
starts = [2, 323, 741, 1069, 1451, 1772, 2143, 2251, 2596, 2860]
folder = download_dir / 'khandas'
folder.mkdir(exist_ok=True)
rows = []
for k, (first, end) in enumerate(zip(starts, starts[1:]), 1):
    file = folder / f'mudgala-purana-khanda-{k}-kannada.pdf'
    writer = PdfWriter()
    writer.append(reader, pages=(first-1, end-1), import_outline=False)
    writer.add_metadata({'/Title': f'Mudgala Purana: Khanda {k} (Kannada edition)'})
    writer.write(file)
    assert len(PdfReader(file).pages) == end-first
    rows.append({'khanda': k, 'file': file.name, 'first': first,
                 'last': end-1, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest()})
(folder / 'manifest.json').write_text(json.dumps(rows, indent=2) + '\n')
