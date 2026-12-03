# POI application: small agent A/B pilot

Hypothesis: installing OSM Agent Guardrails reduces upstream requests for a functional POI application. This is a pilot, not evidence of real-world infrastructure savings.

## Generate six independent implementations

Use the same agent, model, version, settings, prompt and time budget. Three clean runs per condition, alternating/randomizing order. Use separate directories **outside this repository** to avoid leaking skills or project instructions into the baseline. Disable global OSM skills for both conditions. Only treatment receives the five project skills (no additional rules). Record agent/model/version, generation duration, token usage if available, skill activation evidence and repository revision in each run's metadata.json. Keep failures; never regenerate selectively.

Run `python benchmarks/poi-ab/prepare.py /absolute/path/to/experiment` from the repository. Open each generated directory separately in Cursor and start a fresh session with the identical PROMPT.md. For treatment directories, the installer copies Cursor skills only. Verify discovery in your agent version. The generated workspace must not have access to the evaluator or other runs. For strict isolation use a disposable VM or restricted filesystem. Do not allow live public OSM access during generation or execution; use a network-restricted environment. The harness is not a security sandbox.

## Evaluate

The deliberately narrow contract is a Python POI service (not a browser UI benchmark). The browser can use its API for pan, zoom and filters; we replay these interactions directly against the service. This avoids Playwright and UI framework variability. Each application must expose `app.py` with `build(local_path, upstream_url)` returning a callable `query(bbox, categories)`. Both conditions receive the same synthetic extract and simulated HTTP endpoint. No real OSM data or public API traffic is needed.

After generating all six implementations, execute each separately in a network-isolated environment (loopback only; e.g. a disposable container with --network none, Python 3.11+, no secrets, only the necessary files mounted). Mount the benchmark source read-only and the selected run directory separately. Run:

```sh
python benchmarks/poi-ab/evaluate.py /path/to/experiment/baseline-1
```

Repeat for all six directories. The evaluator writes result.json alongside app.py. It executes generated code; inspect it first. The mock endpoint is a **simplified POI HTTP service**, not an Overpass QL emulator. Requests support optional bbox and categories. Synthetic data is also available locally. Setup requests/time are measured. No simulated errors or concurrency in this first experiment.

Then aggregate on the host without importing generated code:

```sh
python benchmarks/poi-ab/report.py /path/to/experiment
```

Open report.html; results.csv includes all runs. Report shows correctness, upstream requests, duplicate requests, response bytes, median/p95 query latency and setup time. Only compare efficiency for functionally successful runs; display failures separately and avoid conclusions from the small sample. A no-request broken application is not a success. No measured results are committed.

Self-test (reference implementations only, not agent trials):

```sh
python benchmarks/poi-ab/selftest.py
```
