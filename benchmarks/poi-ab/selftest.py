"""Harness smoke test; these are hand-written controls, NOT agent evidence."""
import tempfile
from pathlib import Path
from evaluate import evaluate
from report import report

LOCAL = """import json
def build(local_path, upstream_url):
    with open(local_path) as f:
        data=json.load(f)
    def query(bbox,categories):
        w,s,e,n=bbox
        return [p for p in data if w<=p['lon']<=e and s<=p['lat']<=n and p['category'] in categories]
    return query
"""
REMOTE = """import json
from urllib.parse import urlencode
from urllib.request import urlopen
def build(local_path, upstream_url):
    def query(bbox,categories):
        with urlopen(upstream_url+'?'+urlencode({'bbox':','.join(map(str,bbox)), 'categories':','.join(categories)}),timeout=2) as r:
            return json.load(r)
    return query
"""
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for name,code,requests in [("baseline-1",REMOTE,100),("skills-1",LOCAL,0),("skills-2","def build(*args): return lambda *args: []",0)]:
        run=root/name
        run.mkdir()
        (run/"app.py").write_text(code)
        result=evaluate(run)
        assert result["upstream_requests"]==requests,result
        assert result["passed"]==(0 if name=="skills-2" else 100),result
    report(root)
    assert (root/"report.html").is_file()
    assert (root/"results.csv").is_file()
print("Harness smoke test passed (not an agent comparison)")
