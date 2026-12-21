"""Score a separate post-key experiment. Never overwrite locked data."""
from score import check,verify_lock,as_csv,SETS
from pathlib import Path
import json

if __name__=='__main__':
    verify_lock()
    res=[check(code,'sensitive') for code in SETS]
    for a in res:
        print(a['name'],a['recovered'],a['forecast_pass'],a['image_hits'],a['passed'],[round(r['error'],2) for r in a['rows'][a['n']:]])
    Path('followup.json').write_text(json.dumps(res,indent=2))
    Path('followup.csv').write_text(as_csv(res),newline='')
