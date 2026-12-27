"""Local release gate. Check relative links, SVG syntax, model and media consistency."""
from pathlib import Path
import json,re,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
files=[p for p in ROOT.rglob('*') if p.is_file() and not {'.git','build','__pycache__'}.intersection(p.parts)]
count=0
for p in files:
    if p.suffix=='.md':
        s=p.read_text()
        for ref in re.findall(r'(?:\]\(|src=")([^\s\)"]+)',s):
            if ref.startswith(('https:','http:','#')):continue
            ref=ref.split('#')[0]
            assert (p.parent/ref).exists(),(p,ref)
            count+=1
    if p.suffix=='.svg':ET.parse(p)
    if p.suffix=='.json':json.loads(p.read_text())
    if p.suffix in ('.mp4','.gif','.jpg','.png','.pdf'):assert p.stat().st_size>4096,p
for name in ['lab.html','lab.en.html']:
    lab=(ROOT/name).read_text()
    assert '/*@DATA@*/' not in lab
    rep=json.loads(lab.split('const database=',1)[1].split(';\nconst $',1)[0])
    assert all(len(rep[x])==21 for x in ('ArcCases','Box-ECases'))
    assert all(key in rep for key in ['body0','body1','Flat','Box','Arc','Box-E'])
print('PASS —',count,'relative links and both downloadable labs')
