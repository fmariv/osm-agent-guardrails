"""Generate a dependency-free HTML report and CSV from recorded results."""
import argparse
import csv
import html
import json
import statistics
from pathlib import Path

METRICS = [("upstream_requests","Upstream requests"),("duplicate_requests","Repeated requests"),
           ("response_bytes","Response bytes"),("median_ms","Median latency (ms)"),
           ("p95_ms","P95 latency (ms)"),("setup_ms","Setup time (ms)")]

def report(root):
    names = [f"{g}-{i}" for g in ("baseline","skills") for i in range(1,4)]
    rows = []
    for name in names:
        path = root/name/"result.json"
        if path.exists():
            row = json.loads(path.read_text())
            row["run"] = name
            row["condition"] = name.rsplit("-",1)[0]
            rows.append(row)
    fields = ["run","condition","passed","total","setup_requests"]+[k for k,_ in METRICS]+["errors"]
    with (root/"results.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    esc = html.escape
    cards = []
    for key,label in METRICS:
        values = {g:[r[key] for r in rows if r["condition"]==g and r["passed"]==r["total"]==100 and r[key] is not None] for g in ("baseline","skills")}
        means = {g:statistics.median(v) if v else None for g,v in values.items()}
        scale = max([v for v in means.values() if v is not None]+[1e-9])
        bars = []
        for g,v in means.items():
            detail = ", ".join(f"{n:,.2f}" for n in values[g])
            bars.append(f'<div class="label">{g.title()} · n={len(values[g])}</div>'+(
                f'<div class="track"><div class="bar {g}" style="width:{100*v/scale:.3f}%"></div></div><strong>{v:,.2f}</strong><small>Runs: {detail}</small>' if v is not None else '<small>No successful runs</small>'))
        cards.append(f'<section><h2>{esc(label)}</h2>{"".join(bars)}</section>')
    table = "".join(f'<tr><td>{esc(r["run"])}</td><td>{r["passed"]}/{r["total"]}</td><td>{r["upstream_requests"]}</td><td>{esc("; ".join(r["errors"][:2]))}</td></tr>' for r in rows)
    missing = ", ".join(n for n in names if n not in [r["run"] for r in rows]) or "None"
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>OSM Agent Guardrails | POI pilot</title>
<style>body{{font:16px system-ui;color:#172b35;background:#f4f7f8;max-width:1040px;margin:40px auto;padding:0 20px}}h1{{font-size:clamp(28px,5vw,44px);line-height:1.1;margin:8px 0}}h2{{font-size:18px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}}section{{background:white;border:1px solid #dce5e8;border-radius:12px;padding:20px}}.track{{height:16px;background:#edf1f3;border-radius:4px;overflow:hidden}}.bar{{height:100%}}.baseline{{background:#64748b}}.skills{{background:#087f72}}.label{{margin-top:16px;font-size:13px}}small{{display:block;color:#52636d;margin:6px 0}}table{{width:100%;border-collapse:collapse;background:white}}td,th{{text-align:left;padding:10px;border-bottom:1px solid #dce5e8;overflow-wrap:anywhere}}.note{{color:#52636d}}</style>
<body><p>OSM AGENT GUARDRAILS / OFFLINE EVALUATION</p><h1>POI application pilot</h1><p>{len(rows)} of 6 runs recorded. Median of successful runs per condition. Lower is better for all charts.</p><p class="note">Synthetic data and simulated upstream service. Exploratory results only; not real Overpass load savings. Setup included in request and byte counts.</p><div class="grid">{"".join(cards)}</div><h2>Functional correctness — all recorded runs</h2><table><thead><tr><th>Run</th><th>Checks</th><th>Requests</th><th>Errors (first two)</th></tr></thead><tbody>{table}</tbody></table><p>Missing runs: {esc(missing)}</p></body></html>"""
    (root/"report.html").write_text(page)
    print(root/"report.html")

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    report(p.parse_args().root)
