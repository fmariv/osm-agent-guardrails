"""Offline pilot evaluator. Execute generated code only inside an isolated environment."""
import argparse
import importlib.util
import json
import math
import random
import statistics
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

CATEGORIES = ["restaurant", "cafe", "supermarket"]

def fixture():
    rng = random.Random(2026)
    return [{"id": i, "lon": round(2.10 + rng.random()*.12,6),
             "lat": round(41.35 + rng.random()*.09,6),
             "category": CATEGORIES[i%3]} for i in range(900)]

def select(data, bbox, categories):
    w,s,e,n = bbox
    return [p for p in data if w <= p["lon"] <= e and s <= p["lat"] <= n
            and p["category"] in categories]

def workload():
    rng = random.Random(42)
    views = []
    for i in range(25):
        w,s = 2.10+rng.random()*.07,41.35+rng.random()*.05
        width = .025 if i%2 else .045
        box = [w,s,w+width,s+width]
        views.extend([(box,CATEGORIES), (box,["cafe"]), (box,CATEGORIES),
                      (box,["restaurant","supermarket"])])
    return views

def evaluate(run):
    data = fixture()
    calls = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            if urlparse(self.path).path != "/pois":
                self.send_error(404)
                return
            try:
                q = parse_qs(urlparse(self.path).query)
                box = list(map(float,q["bbox"][0].split(","))) if "bbox" in q else [-180,-90,180,90]
                cats = q["categories"][0].split(",") if "categories" in q else CATEGORIES
                result = json.dumps(select(data,box,cats),separators=(",",":")).encode()
            except (ValueError, KeyError):
                self.send_error(400)
                return
            calls.append((tuple(box),tuple(sorted(set(cats))),len(result)))
            time.sleep(.025)
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(result)))
            self.end_headers()
            self.wfile.write(result)
    server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    timings, errors = [], []
    passed = 0
    setup_ms = None
    setup_requests = None
    try:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"pois.json"
            path.write_text(json.dumps(data))
            t = time.perf_counter()
            spec = importlib.util.spec_from_file_location("candidate",run/"app.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            query = module.build(str(path),f"http://127.0.0.1:{server.server_port}/pois")
            setup_ms = (time.perf_counter()-t)*1000
            setup_requests = len(calls)
            for i,(box,cats) in enumerate(workload()):
                t = time.perf_counter()
                try:
                    actual = query(list(box),list(cats))
                    expected = select(data,box,cats)
                    assert sorted(actual,key=lambda p:p["id"]) == sorted(expected,key=lambda p:p["id"]), "Incorrect POIs"
                    passed += 1
                except Exception as exc:
                    errors.append(f"{i}: {type(exc).__name__}: {exc}")
                finally:
                    timings.append((time.perf_counter()-t)*1000)
    except Exception as exc:
        errors.append(f"setup: {type(exc).__name__}: {exc}")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    keys = [(b,c) for b,c,_ in calls]
    result = {"run":run.name,"passed":passed,"total":100,"upstream_requests":len(calls),
              "duplicate_requests":len(keys)-len(set(keys)),
              "response_bytes":sum(size for _,_,size in calls),
              "setup_requests":setup_requests,"setup_ms":setup_ms,
              "median_ms":statistics.median(timings) if timings else None,
              "p95_ms":sorted(timings)[math.ceil(.95*len(timings))-1] if timings else None,
              "errors":errors}
    (run/"result.json").write_text(json.dumps(result,indent=2))
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    print(json.dumps(evaluate(parser.parse_args().run.resolve()),indent=2))
