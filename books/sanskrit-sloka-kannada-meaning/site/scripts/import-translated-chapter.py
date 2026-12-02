"""Pin independently prepared prose to the exact public Kannada input."""
from pathlib import Path
import argparse
import json
import translated_editions as translated
import content_api as api

site = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('edition',choices=translated.CONFIG)
parser.add_argument('khanda',type=int)
parser.add_argument('chapter',type=int)
parser.add_argument('prose',type=Path)
parser.add_argument('--source-root',type=Path,default=site/'out')
n=parser.parse_args()
source=api.load(n.source_root,n.khanda,n.chapter)
meaning=json.loads(n.prose.read_text(encoding='utf-8'))
ids={v['id'] for v in source['verses'] if v['status']=='text'}
assert set(meaning)==ids,(ids-set(meaning),set(meaning)-ids)
out=site/'redesign'/'content'/'editions'/n.edition/str(n.khanda)/f'{n.chapter}.json'
out.parent.mkdir(parents=True,exist_ok=True)
data=dict(sourceSha256=translated.source_sha(source['verses']),meanings=meaning)
out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(f'{n.edition} {n.khanda}.{n.chapter}: {len(ids)} prose explanations pinned.')
