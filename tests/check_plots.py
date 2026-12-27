"""Validate figure input summaries without graphics or rendering dependencies."""
import csv
from pathlib import Path
import numpy as np
def table(name):return list(csv.DictReader(open('data/'+name+'.csv')))
p=table('confirm_pose')
d=table('contacts')
for name in ('Arc','Box-E'):
    selected=[float(r['index']) for r in p if r['plan']==name and r['fast']=='1' and r['wide']=='0']
    assert len(selected)==180
    np.testing.assert_allclose(np.mean(selected),sum(float(r['index']) for r in d if r['plan']==name),rtol=1e-10)
r=table('relative_intervals');assert len(r)==8
for row in r:
    base=next(item for item in table('confirm') if item['other']=='Box-E' and item['fast']==row['fast'] and item['metric']==row['metric'])
    np.testing.assert_allclose(100*float(base['reduction']),float(row['pct']))
    assert float(row['lo'])<float(row['pct'])<float(row['hi'])
assert len(table('incidence'))==125
for path in Path('figures').rglob('*.pdf'):
    assert path.stat().st_size>1000 and path.read_bytes().startswith(b'%PDF-')
print('PASS — projected body map, interval centers and incident flow grid')
