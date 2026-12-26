"""Small Flask UI for the deterministic planning assessment demo."""
from __future__ import annotations
import json
from pathlib import Path
from uuid import uuid4
from flask import Flask, jsonify, request, render_template_string
from implement_planning_in_code.core import PlanningEngine, build_release_plan, DeterministicAdapter

app = Flask(__name__)
ROOT = Path(__file__).resolve().parent
TRACE_DIR = ROOT / "traces"
REPORT_DIR = ROOT / "reports"

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Planning Agent · Control Center</title>
<style>
:root{--bg:#0b1020;--panel:#121a2d;--panel2:#172239;--line:#263550;--text:#edf3ff;--muted:#9aabc5;--accent:#79a9ff;--good:#43c99a;--warn:#f2bd61;--bad:#ff7c89}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 10% 0%,#1a2c4b 0,transparent 40%),var(--bg);color:var(--text);font:15px/1.5 Inter,ui-sans-serif,system-ui,Segoe UI,sans-serif}
.shell{max-width:1180px;margin:auto;padding:28px 22px}.top{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.brand{font-size:21px;font-weight:750;letter-spacing:-.5px}.brand span{color:var(--accent)}.sub{color:var(--muted);font-size:13px}
.pill{border:1px solid var(--line);border-radius:99px;padding:7px 12px;color:var(--muted);font-size:12px}
.tabs{display:flex;gap:7px;overflow:auto;margin:28px 0 20px;border-bottom:1px solid var(--line)}
.tab{background:none;border:0;color:var(--muted);padding:12px 15px;cursor:pointer;font:inherit;white-space:nowrap;border-bottom:2px solid transparent}
.tab.active{color:var(--text);border-color:var(--accent)}.panel{display:none}.panel.active{display:block}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:13px}.card{background:linear-gradient(145deg,var(--panel),#10182a);border:1px solid var(--line);border-radius:15px;padding:18px}
.metric{font-size:28px;font-weight:750;margin-top:4px}.muted{color:var(--muted)}h2{font-size:18px;margin:0 0 13px}h3{font-size:14px;margin:0 0 8px}.section{margin-top:18px}
.btn{border:0;border-radius:10px;background:var(--accent);color:#071225;font-weight:700;padding:11px 16px;cursor:pointer}.btn.secondary{background:#253651;color:var(--text);border:1px solid var(--line)}select{background:#0c1425;color:var(--text);border:1px solid var(--line);padding:10px;border-radius:9px}
.actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.steps{display:grid;gap:9px}.step{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px;border:1px solid var(--line);border-radius:11px;background:#0e1729}
.status{font-size:11px;text-transform:uppercase;letter-spacing:.6px;border-radius:99px;padding:4px 8px;background:#26334b;color:var(--muted)}.completed{color:var(--good);background:#12352f}.blocked{color:var(--warn);background:#3b2d17}.failed,.timed_out{color:var(--bad);background:#3b1d2a}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#08101e;border:1px solid var(--line);padding:14px;border-radius:10px;color:#c5d7f4;font-size:12px;max-height:390px;overflow:auto}
table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid var(--line);font-size:13px}th{color:var(--muted)}
.note{color:var(--muted);font-size:13px}.notice{border-left:3px solid var(--warn);padding:10px 13px;background:#211e1a;border-radius:6px;color:#d9c6a1;font-size:13px}
@media(max-width:760px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.shell{padding:18px 13px}}@media(max-width:420px){.grid{grid-template-columns:1fr}}
</style></head><body><main class="shell">
<header class="top"><div><div class="brand">◈ <span>Planning Agent</span> Control Center</div><div class="sub">Bounded plans · dependency gates · evidence-led execution</div></div><div class="pill">DETERMINISTIC DEMO · NO LIVE RELEASE ACTIONS</div></header>
<nav class="tabs"><button class="tab active" data-tab="overview">Overview</button><button class="tab" data-tab="planner">Planner</button><button class="tab" data-tab="scenarios">Scenarios</button><button class="tab" data-tab="evidence">Evidence & Traces</button><button class="tab" data-tab="reports">Reports</button></nav>
<section id="overview" class="panel active"><div class="grid">
<div class="card"><div class="muted">Plan steps</div><div class="metric">03</div><div class="sub">Docs · Tests · Readiness</div></div>
<div class="card"><div class="muted">Readiness gate</div><div class="metric">ON</div><div class="sub">Requires passing test evidence</div></div>
<div class="card"><div class="muted">Execution mode</div><div class="metric">Safe</div><div class="sub">Synthetic adapter only</div></div>
<div class="card"><div class="muted">Latest status</div><div class="metric" id="overviewStatus">—</div><div class="sub" id="overviewCid">Run a scenario to begin</div></div></div>
<div class="section card"><h2>How the planner works</h2><div class="steps"><div class="step"><span><b>01 · Documentation</b><div class="sub">Creates a documentation artifact.</div></span><span class="status">Independent</span></div><div class="step"><span><b>02 · Tests</b><div class="sub">Produces independently verified test evidence.</div></span><span class="status">Independent</span></div><div class="step"><span><b>03 · Readiness</b><div class="sub">Depends on completed tests; blocked if tests do not pass.</div></span><span class="status blocked">Gated</span></div></div></div>
<div class="section notice">Assessment boundary: this interface runs the project's deterministic synthetic adapter. It does not execute a real test suite, connect to external tools, deploy software, or authorize a production release.</div></section>
<section id="planner" class="panel"><div class="card"><h2>Run the release plan</h2><p class="note">Choose a scenario and execute the same bounded planning engine used by the CLI.</p><div class="actions"><select id="scenario"><option value="success">Normal success</option><option value="tests-fail">Tests fail</option><option value="tests-timeout">Tests timeout</option><option value="tests-unresolved">Tests unresolved</option></select><button class="btn" id="runBtn" onclick="runScenario()">Run planner</button><span class="note" id="runMessage"></span></div></div><div class="section card"><h2>Execution steps</h2><div class="steps" id="stepList"><div class="muted">No execution yet.</div></div></div></section>
<section id="scenarios" class="panel"><div class="card"><h2>Scenario test bench</h2><p class="note">Run each path to verify terminal-state handling and readiness gating.</p><table><thead><tr><th>Scenario</th><th>Expected outcome</th><th>Action</th></tr></thead><tbody>
<tr><td>Normal success</td><td>Completed</td><td><button class="btn secondary" onclick="quickRun('success')">Run</button></td></tr>
<tr><td>Tests fail</td><td>Failed; readiness blocked</td><td><button class="btn secondary" onclick="quickRun('tests-fail')">Run</button></td></tr>
<tr><td>Tests timeout</td><td>Timed out; readiness blocked</td><td><button class="btn secondary" onclick="quickRun('tests-timeout')">Run</button></td></tr>
<tr><td>Tests unresolved</td><td>Unresolved; readiness blocked</td><td><button class="btn secondary" onclick="quickRun('tests-unresolved')">Run</button></td></tr>
</tbody></table></div></section>
<section id="evidence" class="panel"><div class="card"><h2>Latest run evidence</h2><div id="evidenceSummary" class="note">Run a scenario to populate evidence.</div><pre id="trace">No trace loaded.</pre></div></section>
<section id="reports" class="panel"><div class="card"><h2>Assessment reports</h2><p class="note">Project documentation from the repository.</p><div id="reportList" class="steps">Loading reports…</div></div></section>
</main><script>
let latest=null;
document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('.tab,.panel').forEach(x=>x.classList.remove('active'));b.classList.add('active');document.getElementById(b.dataset.tab).classList.add('active');}));
async function runScenario(){const btn=document.getElementById('runBtn');btn.disabled=true;document.getElementById('runMessage').textContent='Running…';try{const r=await fetch('/api/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario:document.getElementById('scenario').value})});const d=await r.json();if(!r.ok)throw Error(d.error||'Run failed');showRun(d);document.getElementById('runMessage').textContent='Run finished: '+d.run_status;}catch(e){document.getElementById('runMessage').textContent=e.message;}finally{btn.disabled=false;}}
async function quickRun(s){document.getElementById('scenario').value=s;await runScenario();document.querySelector('[data-tab="planner"]').click();}
function showRun(d){latest=d;document.getElementById('overviewStatus').textContent=d.run_status;document.getElementById('overviewCid').textContent=d.correlation_id;document.getElementById('stepList').innerHTML=Object.entries(d.steps).map(([k,v])=>'<div class="step"><span><b>'+k+'</b><div class="sub">'+(v.error_code||'Step execution record')+'</div></span><span class="status '+v.status.toLowerCase()+'">'+v.status+'</span></div>').join('');document.getElementById('evidenceSummary').textContent='Correlation: '+d.correlation_id+' · Evidence records: '+d.evidence.length+' · Tool calls: '+d.metrics.tool_calls+' · Cost units: '+d.metrics.cost_units;document.getElementById('trace').textContent=JSON.stringify(d,null,2);}
fetch('/api/reports').then(r=>r.json()).then(d=>document.getElementById('reportList').innerHTML=d.reports.map(x=>'<div class="step"><b>'+x.name+'</b><button class="btn secondary" onclick="viewReport(\''+x.name+'\')">View</button></div>').join('')).catch(()=>document.getElementById('reportList').textContent='Reports unavailable');
async function viewReport(name){const r=await fetch('/api/reports/'+encodeURIComponent(name));const d=await r.json();document.getElementById('trace').textContent=d.content;document.getElementById('evidenceSummary').textContent='Report: '+name;document.querySelector('[data-tab="evidence"]').click();}
</script></body></html>"""

@app.get("/")
def index():
    return render_template_string(PAGE)

@app.get("/healthz")
def health():
    return jsonify({"status":"ok","mode":"synthetic_demo"})

@app.post("/api/run")
def run_plan():
    payload = request.get_json(silent=True) or {}
    scenario = payload.get("scenario", "success")
    if scenario not in {"success", "tests-fail", "tests-timeout", "tests-unresolved"}:
        return jsonify({"error":"Unsupported scenario"}), 400
    outcome = {"tests-fail":"fail","tests-timeout":"timeout","tests-unresolved":"unresolved"}.get(scenario,"pass")
    engine = PlanningEngine(adapter=DeterministicAdapter({"tests": outcome}))
    plan, state, evidence = engine.run(build_release_plan())
    result = {
        "correlation_id": state.correlation_id, "plan_status": plan.status.value,
        "run_status": state.status.value,
        "steps": {k: {"status":v.status.value,"attempts":v.attempts,"evidence_ids":v.evidence_ids,"error_code":v.error_code} for k,v in state.records.items()},
        "events": state.events, "evidence": [e.__dict__ if hasattr(e,"__dict__") else {k:getattr(e,k) for k in e.__slots__} for e in evidence],
        "metrics": {"tool_calls":state.tool_calls,"cost_units":state.cost_units,"output_chars":state.output_chars}
    }
    TRACE_DIR.mkdir(exist_ok=True)
    (TRACE_DIR / f"web-{state.correlation_id}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return jsonify(result)

@app.get("/api/reports")
def reports():
    files = sorted(p.name for p in REPORT_DIR.glob("*.md"))
    return jsonify({"reports": [{"name":n} for n in files]})

@app.get("/api/reports/<path:name>")
def report(name):
    path = (REPORT_DIR / name).resolve()
    if path.parent != REPORT_DIR.resolve() or not path.is_file() or path.suffix != ".md":
        return jsonify({"error":"Report not found"}), 404
    return jsonify({"name":name,"content":path.read_text(encoding="utf-8")})
