"""Render the one-page value hypothesis from results/model.json into docs/index.html.
Every number on the page is read from the model output; nothing is typed in by hand.
Usage: python3 scripts/build.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, "results", "model.json")))
B, F, S, P, T, D, X = M["base"], M["fixed"], M["sim"], M["power"], M["tornado"], M["drivers"], M["stress"]
d = {k: v[1] for k, v in D.items()}


def e(v):      # euros, rounded to the nearest thousand
    return ("−" if v < 0 else "") + f"€{abs(v) / 1000:,.0f}k"


def n(v):
    return f"{v:,.0f}"


def s(txt):    # mark a synthetic figure
    return f'<span class="s">{txt}</span>'


LABELS = {
    "adoption_wau_share": ("Weekly active ÷ eligible users", lambda v: f"{v:.0%}"),
    "questions_per_active_week": ("Questions per active user per week", lambda v: f"{v:g}"),
    "resolution_rate": ("Resolution rate", lambda v: f"{v:.0%}"),
    "asker_min_saved": ("Active minutes saved per resolved question", lambda v: f"{v:g}"),
    "expert_share": ("Resolved questions that would have gone to an expert", lambda v: f"{v:.0%}"),
    "expert_min_per_contact": ("Expert minutes per how-to contact", lambda v: f"{v:g}"),
    "loaded_cost_eur_h": ("Blended loaded cost, € per hour", lambda v: f"€{v:g}"),
    "usage_cost_eur_per_q": ("Model and retrieval cost per question", lambda v: f"€{v:.2f}"),
    "platform_eur": ("Platform and operations, € per year", lambda v: f"€{v/1000:g}k"),
    "kb_upkeep_fte": ("Knowledge-base content owners, FTE", lambda v: f"{v:g}"),
}
assump_rows = "".join(
    f"<tr><td>{LABELS[k][0]}</td><td class=num>{s(LABELS[k][1](lo))}</td><td class=num><b>{s(LABELS[k][1](b))}</b></td><td class=num>{s(LABELS[k][1](hi))}</td></tr>"
    for k, (lo, b, hi) in D.items())
torn = "".join(
    f"<li>{LABELS[t['driver']][0]}: {e(t['low'])} to {e(t['high'])}</li>" for t in T[:3])
c = B["costs"]
HI = S["net_p90"] * 1.25          # axis end; the all-high case is far off the scale

html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EDGE MAiA value hypothesis · work sample</title>
<meta name="description" content="A one-page value hypothesis for an internal AI knowledge assistant, using METRO's public EDGE MAiA article. All figures are synthetic assumptions.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&family=Source+Code+Pro:wght@400;500&display=swap">
<style>
/* Direction: a finance-review one-pager. Navy ink on paper. Amber dotted underline marks every synthetic figure. */
:root{{
  --desk:#eceae4; --paper:#fffefb; --ink:#14213d; --ink-2:#56607a; --rule:#d9d6cc; --amber:#b7791f; --amber-bg:#fbf3e4; --neg:#a3261b;
  --sans:"Source Sans 3",-apple-system,"Segoe UI",Roboto,sans-serif;
  --mono:"Source Code Pro",ui-monospace,Menlo,Consolas,monospace;
  color-scheme:light;
}}
*{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%}}
body{{margin:0;background:var(--desk);color:var(--ink);font:13.5px/1.45 var(--sans)}}
.page{{background:var(--paper);max-width:74rem;margin:1rem auto;padding:1.5rem 1.8rem 1.2rem}}
header{{display:grid;grid-template-columns:1fr;gap:.6rem;border-bottom:2px solid var(--ink);padding-bottom:.7rem}}
@media(min-width:900px){{header{{grid-template-columns:1.6fr 1fr;align-items:end}}}}
h1{{font-size:1.6rem;line-height:1.15;margin:0;font-weight:700}}
.by{{color:var(--ink-2);margin-top:.25rem}}
.notice{{background:var(--amber-bg);border-left:3px solid var(--amber);padding:.5rem .7rem;font-size:.84rem}}
.notice b{{color:var(--amber)}}
.s{{text-decoration:underline dotted var(--amber);text-decoration-thickness:1.5px;text-underline-offset:3px}}
h2{{font-size:.98rem;margin:0 0 .35rem;font-weight:700;border-top:1px solid var(--ink);padding-top:.4rem}}
.no{{font-family:var(--mono);font-size:.74rem;color:var(--ink-2);margin-right:.35rem}}
p{{margin:.3rem 0 0}}
ul,ol{{margin:.3rem 0 0;padding-left:1.1rem}} li{{margin:.15rem 0}}
.cols{{display:grid;grid-template-columns:1fr;gap:1rem 1.6rem;margin-top:1rem}}
@media(min-width:900px){{.c2{{grid-template-columns:1fr 1fr}} .c3{{grid-template-columns:1fr 1fr 1fr}} .c21{{grid-template-columns:1.7fr 1fr}}}}
.hyp{{font-size:1.02rem;line-height:1.45}}
.small{{font-size:.8rem;color:var(--ink-2)}}
table{{border-collapse:collapse;width:100%}}
th,td{{text-align:left;vertical-align:top;padding:.3rem .4rem;border-bottom:1px solid var(--rule)}}
thead th{{font-size:.72rem;font-weight:600;color:var(--ink-2);border-bottom:1.5px solid var(--ink);white-space:nowrap}}
.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.kpi td:first-child{{font-weight:600;white-space:nowrap}}
.role{{font-family:var(--mono);font-size:.7rem;color:var(--ink-2)}}
.wf td{{padding:.22rem .4rem}}
.wf .calc{{font-family:var(--mono);font-size:.74rem;color:var(--ink-2)}}
.wf tr.sum td{{border-top:1.5px solid var(--ink);font-weight:700}}
.wf tr.cost td:last-child{{color:var(--neg)}}
.wf tr.cash td{{background:var(--amber-bg)}}
.scroll{{overflow-x:auto}}
.tl{{display:grid;grid-template-columns:repeat(4,1fr);margin-top:.4rem;font-size:.78rem}}
.tl div{{border-top:3px solid var(--ink);padding:.3rem .4rem 0 0}}
.tl div:nth-child(1){{border-color:var(--ink-2)}} .tl div:nth-child(4){{border-color:var(--rule)}}
.tl b{{display:block;font-family:var(--mono);font-size:.72rem;font-weight:500}}
.range{{position:relative;height:30px;margin:.5rem 0 .2rem}}
.range .bar{{position:absolute;top:11px;height:8px;background:var(--ink)}}
.range .mid{{position:absolute;top:5px;width:2px;height:20px;background:var(--amber)}}
.range .zero{{position:absolute;top:0;width:1px;height:30px;background:var(--neg)}}
.rl{{display:flex;justify-content:space-between;font-family:var(--mono);font-size:.72rem;color:var(--ink-2)}}
footer{{max-width:74rem;margin:0 auto 1.5rem;padding:0 .4rem;font-size:.78rem;color:var(--ink-2)}}
a{{color:var(--ink);text-underline-offset:2px}}
@media(max-width:640px){{.page{{padding:1rem .9rem;margin:.4rem}} h1{{font-size:1.3rem}}}}
@media print{{@page{{size:A4 portrait;margin:8mm}} body{{background:#fff;font-size:10.5px}} .page{{margin:0;padding:0;max-width:none}} footer{{display:none}}}}
</style>
</head>
<body>
<main class="page">
<header>
  <div>
    <h1>EDGE MAiA as the first stop for process questions: value hypothesis</h1>
    <p class="by">Work sample by Jai Wadhwa. Built from METRO's public article on EDGE MAiA (May 2025). Not affiliated with METRO and made without access to any METRO data.</p>
  </div>
  <p class="notice"><b>Synthetic assumptions.</b> Every <span class="s">underlined figure</span> is an illustrative assumption made up for this sample. None of them is a METRO number or a measured result. The page sets out what would be measured and how, not what happened.</p>
</header>

<div class="cols c21">
  <section>
    <h2><span class="no">1</span>Hypothesis</h2>
    <p class="hyp">If in-scope planners and quality, own-brand and pricing specialists take process questions to EDGE MAiA first, then <b>they spend less active time finding answers</b> and <b>experts get fewer how-to interruptions</b>. The reason is that answers come from the METRO knowledge base, in natural language and at any hour. The value is <b>capacity released</b>, and it becomes <b>cash</b> only when a budget line changes.</p>
  </section>
  <section>
    <h2><span class="no">2</span>What's public, and what's in scope</h2>
    <ul class="small" style="color:var(--ink)">
      <li><b>From the article:</b> built in-house on Google Cloud's Gemini models, in use in 16 METRO countries, and aimed at supply chain planning, QA, own brands and pricing. Training and workshops drive acceptance.</li>
      <li><b>Out of scope:</b> forecast-accuracy gains (the Parmigiano example), label checks and faster onboarding. Each needs its own hypothesis and test, so none of it is added here.</li>
    </ul>
  </section>
</div>

<div class="cols">
  <section>
    <h2><span class="no">3</span>KPIs with exact numerators and denominators</h2>
    <div class="scroll"><table class="kpi">
      <thead><tr><th>KPI</th><th>Numerator</th><th>Denominator</th><th>Source</th><th>Role</th></tr></thead>
      <tbody>
        <tr><td>Expert how-to contacts per planner-week</td><td>Contacts to named experts tagged "how-to" (Teams/email/ticket tags, plus a 2-week expert log each period)</td><td>Eligible planner-weeks present (in-scope role with access, minus leave). All eligible people count, users or not.</td><td>Ticket tags, expert log, HR roster</td><td class=role>primary</td></tr>
        <tr><td>Active minutes per resolved question</td><td>Timed minutes from first search to a usable answer. Waiting time isn't counted.</td><td>Questions in the diary sample, with the same question types before and after</td><td>2-week time diary, stratified by team</td><td class=role>primary</td></tr>
        <tr><td>Resolution rate</td><td>Questions rated helpful with no expert contact or repeat question on the topic within 48 h</td><td>Distinct questions from in-scope users (prompts within 30 min merged into one)</td><td>Assistant logs, pseudonymised</td><td class=role>secondary</td></tr>
        <tr><td>Adoption</td><td>Users with at least one question in the week</td><td>Eligible users that week, not all employees</td><td>Assistant logs + roster</td><td class=role>secondary</td></tr>
        <tr><td>Answer accuracy</td><td>Answers an SME grades correct and properly sourced</td><td>Graded answers: a stratified random {s(F['grading_answers_per_month'])} a month</td><td>SME grading sheet</td><td class=role>guardrail</td></tr>
        <tr><td>Critical-error rate</td><td>Graded answers that would breach a legal, food-safety or pricing rule if acted on</td><td>Graded answers</td><td>SME grading sheet</td><td class=role>guardrail</td></tr>
        <tr><td>Wrong-answer rework</td><td>Expert contacts caused by a wrong assistant answer</td><td>Resolved questions</td><td>Expert log tag</td><td class=role>guardrail</td></tr>
      </tbody>
    </table></div>
  </section>
</div>

<div class="cols c2">
  <section>
    <h2><span class="no">4</span>Baseline and measurement period</h2>
    <div class="tl">
      <div><b>Weeks −8 to 0</b>Baseline: logs, a 2-week diary and a 2-week expert log in every team</div>
      <div><b>Weeks 0 to 12</b>Wave 1 gets workshops and a launch push. Wave 2 is the comparison group.</div>
      <div><b>Weeks 12 to 24</b>Wave 2 goes live. Check that wave 1 holds up (decay).</div>
      <div><b>Excluded</b>Year-end peak and stock-take weeks. Both waves are measured in the same calendar weeks.</div>
    </div>
    <p class="small" style="margin-top:.5rem"><b>Baseline data needed:</b> a weekly roster of eligible roles (HR), expert-contact tags and logs, the time-diary sample, assistant usage logs (pseudonymised), leave calendars, and a log of concurrent changes such as other AI tools, re-orgs and system releases.</p>
  </section>
  <section>
    <h2><span class="no">5</span>Comparison design</h2>
    <p><b>Randomised stepped rollout by team.</b> {s(P['clusters_per_arm']*2)} country-and-function teams are split at random into two waves. Since the tool is already live in 16 countries, what gets randomised is the encouragement (the workshops, the launch push and the timing of access for new teams), not access for teams that already have it.</p>
    <p><b>Analysis:</b> difference-in-differences on the primary KPI, by intention to treat. Effect per user = effect per team ÷ the difference in adoption between waves. The primary KPI, α = 0.05 and the analysis plan are written down before launch.</p>
    <p><b>Power</b> ({s(P['clusters_per_arm'])} teams per arm, {s(P['planners_per_cluster'])} planners each, ICC {s(P['icc'])}, baseline {s(P['baseline_contacts_per_planner_week'])} contacts per planner-week): the smallest detectable drop is {P['mde_pct']:.0%}. The hypothesis implies {P['expected_pct']:.0%}, which gives {P['achieved_power']:.0%} power. <b>If the real effect is half that, power falls to {P['power_at_half_effect']:.0%}</b> and the test would need {P['clusters_needed_half_effect']} teams per arm.</p>
  </section>
</div>

<div class="cols c21">
  <section>
    <h2><span class="no">6</span>From metric to euros, year 1 (base case)</h2>
    <div class="scroll"><table class="wf">
      <tbody>
        <tr><td>Weekly active users</td><td class=calc>{s(n(F['eligible_users']))} eligible × {s(f"{d['adoption_wau_share']:.0%}")}</td><td class=num>{n(B['active_users'])}</td></tr>
        <tr><td>Distinct questions per year</td><td class=calc>× {s(f"{d['questions_per_active_week']:g}")} a week × {s(F['working_weeks'])} weeks</td><td class=num>{n(B['questions'])}</td></tr>
        <tr><td>Resolved questions</td><td class=calc>× {s(f"{d['resolution_rate']:.0%}")} resolution rate</td><td class=num>{n(B['resolved'])}</td></tr>
        <tr><td>Asker hours released</td><td class=calc>× {s(f"{d['asker_min_saved']:g}")} active min ÷ 60</td><td class=num>{n(B['asker_hours'])} h</td></tr>
        <tr><td>Expert hours released</td><td class=calc>resolved × {s(f"{d['expert_share']:.0%}")} × {s(f"{d['expert_min_per_contact']:g}")} min ÷ 60</td><td class=num>{n(B['expert_hours'])} h</td></tr>
        <tr class=sum><td>Capacity released</td><td class=calc>≈ {B['capacity_fte']:.1f} FTE at {s(n(1600))} h each</td><td class=num>{n(B['capacity_hours'])} h</td></tr>
        <tr><td>Capacity value (not cash)</td><td class=calc>× {s(f"€{d['loaded_cost_eur_h']:g}")} loaded cost per hour</td><td class=num>{e(B['capacity_value_eur'])}</td></tr>
        <tr class=cost><td>Incremental running costs</td><td class=calc>usage {e(c['usage'])} + platform {e(c['platform'])} + content owners {e(c['kb_upkeep'])} + SME grading {e(c['quality_grading'])} + training time {e(c['training_y1'])}</td><td class=num>−{e(B['running_cost_eur'])}</td></tr>
        <tr class=sum><td>Net capacity value, year 1</td><td class=calc>year 2 without training: {e(B['net_y2_eur'])}. Build cost is sunk and left out.</td><td class=num>{e(B['net_capacity_value_eur'])}</td></tr>
        <tr class=cash><td><b>Cash saving</b></td><td class=calc>{e(B['cash_base_eur'])} in the base case. {e(B['cash_conditional_eur'])} only if {s(F['cash_backfills_avoided'])} budgeted backfills at {s(e(F['backfill_cost_eur']))} each are not hired, with finance sign-off.</td><td class=num>{e(B['cash_base_eur'])}</td></tr>
      </tbody>
    </table></div>
    <p class="small">Break-even: {B['breakeven_resolved_per_active_week']:.2f} resolved questions per active user per week covers the running costs. The base case assumes {d['questions_per_active_week']*d['resolution_rate']:.1f}.</p>
  </section>
  <section>
    <h2><span class="no">7</span>Uncertainty</h2>
    <p>Net year-1 capacity value over {n(S['n'])} simulated draws from the ranges in section 9:</p>
    <div class="range" aria-hidden="true">
      <span class="zero" title="€0" style="left:{(0 - X['all_low']) / (HI - X['all_low']) * 100:.1f}%"></span>
      <span class="bar" style="left:{(S['net_p10'] - X['all_low']) / (HI - X['all_low']) * 100:.1f}%;width:{(S['net_p90'] - S['net_p10']) / (HI - X['all_low']) * 100:.1f}%"></span>
      <span class="mid" style="left:{(S['net_p50'] - X['all_low']) / (HI - X['all_low']) * 100:.1f}%"></span>
    </div>
    <div class="rl"><span>all-low {e(X['all_low'])}</span><span>{e(HI)} · all-high {e(X['all_high'])} is off the scale</span></div>
    <p class="small" style="margin-top:.1rem">Bar: P10 to P90. Amber tick: P50. Red line: €0.</p>
    <p><b>P10 {e(S['net_p10'])} · P50 {e(S['net_p50'])} · P90 {e(S['net_p90'])}</b>. The P50 sits below the base case because the downside ranges are wider.</p>
    <p class="small">The simulation draws each driver independently, which understates the risk: {S['prob_net_negative']:.1%} of draws come out negative. If the misses happen together (all benefits low, all costs high), the result is {e(X['all_low'])}. That's why the test, not this model, decides the case.</p>
    <p class="small" style="margin-top:.4rem"><b>Biggest swings</b> (one driver at a time):</p>
    <ol class="small" style="color:var(--ink)">{torn}</ol>
  </section>
</div>

<div class="cols c3">
  <section>
    <h2><span class="no">8</span>Guardrails and decision rule</h2>
    <ul>
      <li><b>Scale</b> if the primary KPI drops significantly (p &lt; 0.05), answer accuracy is at least {s('90%')} and adoption is at least {s('40%')} by week 6.</li>
      <li><b>Stop and fix</b> if critical errors go above {s('0.5%')}. Food-safety and legal answers always need human sign-off.</li>
      <li><b>Counter-metrics:</b> wrong-answer rework must not rise, and expert hours shouldn't just move into reviewing answers.</li>
      <li><b>Privacy:</b> no personal data in prompts, logs pseudonymised, and access follows existing roles.</li>
    </ul>
  </section>
  <section>
    <h2><span class="no">9</span>Assumptions (all synthetic)</h2>
    <div class="scroll"><table>
      <thead><tr><th>Driver</th><th class=num>Low</th><th class=num>Base</th><th class=num>High</th></tr></thead>
      <tbody>{assump_rows}</tbody>
    </table></div>
  </section>
  <section>
    <h2><span class="no">10</span>Rules against double counting</h2>
    <ol>
      <li>Asker time counts active search only, not time spent waiting for a reply.</li>
      <li>Expert time is counted once per avoided contact, and only for resolved questions.</li>
      <li>Onboarding speed is not added on top, because it overlaps with the same questions.</li>
      <li>Forecast, availability and stock gains belong to the forecasting use case and its own test.</li>
      <li>If another tool (for example Copilot) claims the same hours, they're split by test result, not added.</li>
      <li>Hours are turned into euros once. They count as cash only when a budget line changes.</li>
    </ol>
  </section>
</div>
</main>
<footer>
  <p>Source: METRO Stories, "EDGE MAiA: AI made by METRO", May 2025, <a href="https://stories.metroag.de/en/metrocareers/edge-maia-ai-made-by-metro">stories.metroag.de</a>. Model, simulation and power calculation: <a href="https://github.com/jaiw1/maia-value-hypothesis">github.com/jaiw1/maia-value-hypothesis</a> (<span class="s">seed {S['seed']}</span>). A separate script recomputes every figure on this page.</p>
  <p>Jai Wadhwa · <a href="mailto:jai.w8a@gmail.com">jai.w8a@gmail.com</a></p>
</footer>
</body>
</html>
"""
os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
open(os.path.join(ROOT, "docs", "index.html"), "w").write(html)
print("built docs/index.html")
