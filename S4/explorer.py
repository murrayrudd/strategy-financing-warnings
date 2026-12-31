"""Portable offline browser for the 36 paired comparisons."""
from pathlib import Path
import pandas as pd, json
root=Path(__file__).resolve().parent
def records(name,cols=''):
    d=pd.read_csv(root/'summary'/(name+'.csv'))
    if cols:d=d[cols.split()]
    return json.loads(d.to_json(orient='records',double_precision=9))
x={'grid':records('decision_grid'),'p':records('performance'),
   'omit':records('omissions'),'finance':records('financial','family policy day cases stops preferred_omissions median_BTC_sold median_common_issued'),
   'pol':records('policies','family delay endpoint model policy events timely alerts false loss missed paths burden'),
   'reps':records('replicates','family delay endpoint contrast rep delta lo hi event_parents flagged_A flagged_B')}
data=json.dumps(x,separators=(',',':'),allow_nan=False)
path=root/'Strategy-Test-Explorer-v01.html'
path.write_text((root/'viewer.html.in').read_text().replace('@@DATA@@',data))
print(path.name,path.stat().st_size)
