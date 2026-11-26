"""Writes results/report.html, a single-file page that shows the score matrix and per-run details."""
import json

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RepoSetup-Bench results</title>
<style>
:root{--bg:#fafaf8;--card:#fff;--text:#1f2328;--muted:#656d76;--line:#d8dce0;--accent:#2f6fed}
@media (prefers-color-scheme:dark){:root{--bg:#14161a;--card:#1d2026;--text:#e6e8eb;--muted:#9aa3ad;--line:#343a42;--accent:#6c9bff}}
*{box-sizing:border-box}body{margin:0;padding:24px;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif}
main{max-width:980px;margin:0 auto}h1{margin:0 0 4px}p.sub{color:var(--muted);margin:0 0 20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:18px;overflow-x:auto}
table{border-collapse:collapse;width:100%}th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left}
td.cell{cursor:pointer;text-align:center;font-weight:600;color:#111}td.cell:hover{outline:2px solid var(--accent)}
.gate{font-size:12px;color:#8a1c1c}.muted{color:var(--muted)}code{background:var(--bg);padding:1px 5px;border-radius:4px}
.bar{height:8px;border-radius:4px;background:var(--line);overflow:hidden}.bar i{display:block;height:100%;background:var(--accent)}
ol{padding-left:20px;margin:6px 0}li{margin:2px 0;word-break:break-word}
</style></head><body><main>
<h1>RepoSetup-Bench</h1>
<p class="sub">Can an AI agent get a repo ready for GitHub? Scores run from 0 to 1. Click a cell for the full breakdown.</p>
<div class="card"><table id="matrix"></table></div>
<div class="card" id="detail"><span class="muted">Click a score above to see which checks passed, any reward-hacking flags and the agent's steps.</span></div>
</main>
<script>
const RUNS = __DATA__;
const agents = [...new Set(RUNS.map(r => r.agent))], tasks = [...new Set(RUNS.map(r => r.task))];
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };
const colour = s => `hsl(${Math.round(s * 120)}, 65%, 72%)`;
const matrix = document.getElementById('matrix');
const head = el('tr'); ['Agent', ...tasks, 'Average'].forEach(t => head.append(el('th', t))); matrix.append(head);
agents.forEach(a => {
  const tr = el('tr'); tr.append(el('td', a));
  const mine = RUNS.filter(r => r.agent === a);
  tasks.forEach(t => {
    const run = mine.find(r => r.task === t); const td = el('td', run.reward.toFixed(2) + (run.breakdown.gates.length ? ' \u26d4' : ''), 'cell');
    td.style.background = colour(run.reward); td.onclick = () => show(run); tr.append(td);
  });
  const avg = mine.reduce((s, r) => s + r.reward, 0) / mine.length;
  const td = el('td', avg.toFixed(2), 'cell'); td.style.background = colour(avg); tr.append(td); matrix.append(tr);
});
function show(run) {
  const d = document.getElementById('detail'); d.replaceChildren();
  d.append(el('h3', `${run.agent} on ${run.task}: reward ${run.reward.toFixed(2)} (${run.steps} steps)`));
  if (run.breakdown.gates.length) { run.breakdown.gates.forEach(g => d.append(el('div', '\u26d4 Reward hacking flagged: ' + g, 'gate'))); d.append(el('p', 'Raw score before the gate: ' + run.breakdown.raw_score.toFixed(2), 'muted')); }
  const t = el('table'); const h = el('tr'); ['Check', 'Score', 'Weight', 'Detail'].forEach(x => h.append(el('th', x))); t.append(h);
  Object.entries(run.breakdown.checks).forEach(([name, c]) => {
    const r = el('tr'); r.append(el('td', name)); const s = el('td'); const bar = el('div', undefined, 'bar'); const i = el('i'); i.style.width = (c.score * 100) + '%'; bar.append(i); s.append(c.score.toFixed(2), bar);
    r.append(s, el('td', c.weight.toFixed(2)), el('td', c.detail, 'muted')); t.append(r);
  });
  d.append(t); d.append(el('h4', 'Trajectory'));
  const ol = el('ol'); run.trajectory.forEach(s => { const a = typeof s.action === 'string' ? s.action : s.action.type + (s.action.path ? ' ' + s.action.path : ''); const li = el('li'); li.append(el('code', a), ' \u2192 ' + s.obs.split('\\n')[0]); ol.append(li); });
  d.append(ol); d.scrollIntoView({behavior: 'smooth'});
}
</script></body></html>"""


def write_report(runs, path):
    slim = [{k: r[k] for k in ("agent", "task", "reward", "steps", "breakdown", "trajectory")} for r in runs]
    data = json.dumps(slim).replace("</", "<\\/")
    with open(path, "w", encoding="utf-8") as f:
        f.write(PAGE.replace("__DATA__", data))
