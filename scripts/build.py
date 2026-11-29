"""Render the value hypothesis from results/model.json into docs/index.html.
Every number on the page is read from the model output; nothing is typed in by hand.
Layout: the value bridge and the proposed trial first; detail in expandable sections.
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
HI = S["net_p90"] * 1.25          # axis end for the range bar; the all-high case is far off the scale


def bridge():
    """Value bridge: capacity value − running costs = net capacity value; cash shown apart at €0.
    Includes the P10–P90 whisker on the net bar. Sized to stay readable on a phone."""
    VW, VH, L, T_, Bm = 400, 280, 8, 44, 46
    top = max(B["capacity_value_eur"], S["net_p90"])
    def y(v): return T_ + (VH - T_ - Bm) * (1 - v / top)
    cols = 4
    cw = (VW - L * 2) / cols
    bw = cw * 0.58
    xs = [L + i * cw + (cw - bw) / 2 for i in range(cols)]
    cv, rc, nv = B["capacity_value_eur"], B["running_cost_eur"], B["net_capacity_value_eur"]
    o = [f'<svg viewBox="0 0 {VW} {VH}" class="bridge" role="img" aria-label="Value bridge, synthetic base case: capacity value {e(cv)}, minus running costs {e(rc)}, equals net capacity value {e(nv)} (P10 {e(S["net_p10"])} to P90 {e(S["net_p90"])}). Cash saving {e(0)}.">']
    o.append(f'<line x1="{L}" x2="{VW-L}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="base"/>')
    # 1 capacity value
    o.append(f'<rect x="{xs[0]:.1f}" y="{y(cv):.1f}" width="{bw:.1f}" height="{y(0)-y(cv):.1f}" class="cap"/>')
    o.append(f'<text x="{xs[0]+bw/2:.1f}" y="{y(cv)-8:.1f}" class="v" text-anchor="middle">{e(cv)}</text>')
    # 2 running costs (floating down from capacity value)
    o.append(f'<line x1="{xs[0]+bw:.1f}" x2="{xs[1]:.1f}" y1="{y(cv):.1f}" y2="{y(cv):.1f}" class="link"/>')
    o.append(f'<rect x="{xs[1]:.1f}" y="{y(cv):.1f}" width="{bw:.1f}" height="{y(nv)-y(cv):.1f}" class="cost"/>')
    o.append(f'<text x="{xs[1]+bw/2:.1f}" y="{y(cv)-8:.1f}" class="v neg" text-anchor="middle">−{e(rc)}</text>')
    o.append(f'<line x1="{xs[1]+bw:.1f}" x2="{xs[2]:.1f}" y1="{y(nv):.1f}" y2="{y(nv):.1f}" class="link"/>')
    # 3 net capacity value + P10–P90 whisker
    o.append(f'<rect x="{xs[2]:.1f}" y="{y(nv):.1f}" width="{bw:.1f}" height="{y(0)-y(nv):.1f}" class="net"/>')
    wx = xs[2] + bw + 7          # whisker sits just right of the net bar, clear of its label
    o.append(f'<line x1="{wx:.1f}" x2="{wx:.1f}" y1="{y(S["net_p90"]):.1f}" y2="{y(S["net_p10"]):.1f}" class="whisk"/>'
             f'<line x1="{wx-4:.1f}" x2="{wx+4:.1f}" y1="{y(S["net_p90"]):.1f}" y2="{y(S["net_p90"]):.1f}" class="whisk"/>'
             f'<line x1="{wx-4:.1f}" x2="{wx+4:.1f}" y1="{y(S["net_p10"]):.1f}" y2="{y(S["net_p10"]):.1f}" class="whisk"/>')
    o.append(f'<text x="{xs[2]+bw/2:.1f}" y="{y(nv)+22:.1f}" class="v inv" text-anchor="middle">{e(nv)}</text>')
    o.append(f'<text x="{wx+7:.1f}" y="{y(S["net_p90"])+4:.1f}" class="sub">P90</text><text x="{wx+7:.1f}" y="{y(S["net_p10"])+4:.1f}" class="sub">P10</text>')
    # divider + 4 cash
    dx = L + 3 * cw
    o.append(f'<line x1="{dx:.1f}" x2="{dx:.1f}" y1="{T_-30}" y2="{VH-12}" class="div"/>')
    o.append(f'<rect x="{xs[3]:.1f}" y="{y(0)-3:.1f}" width="{bw:.1f}" height="3" class="cash"/>')
    o.append(f'<text x="{xs[3]+bw/2:.1f}" y="{y(0)-12:.1f}" class="v cashv" text-anchor="middle">€0</text>')
    labels = [("Capacity", "value"), ("Running", "costs"), ("Net", "capacity"), ("Cash", "saving")]
    for x, (a, b) in zip(xs, labels):
        o.append(f'<text x="{x+bw/2:.1f}" y="{y(0)+19:.1f}" class="l" text-anchor="middle">{a}</text>'
                 f'<text x="{x+bw/2:.1f}" y="{y(0)+35:.1f}" class="l" text-anchor="middle">{b}</text>')
    o.append(f'<text x="{L+1.5*cw:.1f}" y="{T_-22}" class="tag" text-anchor="middle">time released, not money</text>')
    o.append(f'<text x="{xs[3]+bw/2:.1f}" y="{T_-22}" class="tag" text-anchor="middle">money</text>')
    o.append("</svg>")
    return "".join(o)


html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EDGE MAiA value hypothesis · work sample</title>
<meta name="description" content="A value hypothesis for an internal AI knowledge assistant, using METRO's public EDGE MAiA article. All figures are synthetic assumptions.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&family=Source+Code+Pro:wght@400;500&display=swap">
<style>
/* Direction: a finance-review page that opens on the value bridge. Navy = time, amber = money and synthetic markers. */
:root{{
  --desk:#eceae4; --paper:#fffefb; --ink:#14213d; --ink-2:#56607a; --rule:#dcd9cf; --amber:#b7791f; --amber-bg:#fbf3e4; --neg:#a3261b; --navy-2:#8d9bb8;
  --sans:"Source Sans 3",-apple-system,"Segoe UI",Roboto,sans-serif;
  --mono:"Source Code Pro",ui-monospace,Menlo,Consolas,monospace;
  color-scheme:light;
}}
*{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%}}
body{{margin:0;background:var(--desk);color:var(--ink);font:15.5px/1.5 var(--sans)}}
.page{{background:var(--paper);max-width:68rem;margin:0 auto;padding:1rem 2rem 2rem}}
.label{{font-family:var(--mono);font-size:.72rem;color:var(--amber);margin:0;padding:.25rem 0 .9rem}}
.label span{{color:var(--ink-2)}}
.s{{text-decoration:underline dotted var(--amber);text-decoration-thickness:1.5px;text-underline-offset:3px}}
.hero{{display:grid;gap:1.2rem 3rem;grid-template-columns:1fr;grid-template-areas:"head" "fig" "next"}}
@media(min-width:880px){{.hero{{grid-template-columns:5fr 6fr;grid-template-areas:"head fig" "next fig";align-items:start}}}}
.head{{grid-area:head}} .fig{{grid-area:fig;margin:0}} .next{{grid-area:next}}
.kick{{font-family:var(--mono);font-size:.76rem;color:var(--ink-2)}}
h1{{font-size:2.2rem;line-height:1.1;margin:.3rem 0 .6rem;font-weight:700;letter-spacing:-.01em}}
h1 em{{font-style:normal;color:var(--amber)}}
.prob{{font-size:1.05rem;color:var(--ink-2);margin:0;max-width:34ch}}
.chain{{font-family:var(--mono);font-size:.82rem;margin:0 0 .3rem;color:var(--ink)}}
.chain b{{font-weight:500}} .chain i{{font-style:normal;color:var(--ink-2)}}
.bridge{{width:100%;height:auto;display:block;max-width:540px;font-family:var(--sans)}}
.bridge .base{{stroke:var(--ink);stroke-width:1.5}}
.bridge .cap{{fill:var(--navy-2)}} .bridge .cost{{fill:var(--neg);opacity:.85}} .bridge .net{{fill:var(--ink)}}
.bridge .cash{{fill:var(--amber)}} .bridge .link{{stroke:var(--ink-2);stroke-dasharray:3 3}}
.bridge .whisk{{stroke:var(--amber);stroke-width:2}}
.bridge .div{{stroke:var(--rule);stroke-width:1.5}}
.bridge .v{{font-size:15px;font-weight:700;fill:var(--ink)}} .bridge .v.neg{{fill:var(--neg)}} .bridge .cashv{{fill:var(--amber);font-size:17px}}
.bridge .l{{font-size:13.5px;fill:var(--ink)}} .bridge .sub{{font-size:12px;fill:var(--amber);font-weight:600}} .bridge .v.inv{{fill:#fff}}
.bridge .tag{{font-family:var(--mono);font-size:12px;fill:var(--ink-2)}}
.figcap{{font-size:.8rem;color:var(--ink-2);margin:.3rem 0 0}}
.next{{border-left:4px solid var(--amber);padding:.1rem 0 .1rem 1rem}}
.next h2{{font-family:var(--mono);font-size:.76rem;font-weight:500;color:var(--ink-2);margin:0 0 .3rem}}
.next p{{margin:.3rem 0 0;font-size:1.02rem;line-height:1.4}}
.more{{margin-top:2.2rem}}
.more>h2{{font-family:var(--mono);font-size:.76rem;font-weight:500;color:var(--ink-2);margin:0 0 .4rem}}
details{{border-top:1px solid var(--rule)}} details:last-of-type{{border-bottom:1px solid var(--rule)}}
summary{{cursor:pointer;padding:.85rem 0;font-weight:700;list-style:none;display:flex;justify-content:space-between;gap:1rem}}
summary::-webkit-details-marker{{display:none}}
summary::after{{content:"+";font-family:var(--mono);color:var(--ink-2)}}
details[open] summary::after{{content:"−"}}
summary small{{font-weight:400;color:var(--ink-2);margin-left:.5rem}}
summary:focus-visible{{outline:2px solid var(--amber);outline-offset:2px}}
.in{{padding:0 0 1.2rem}}
.in p{{margin:.4rem 0 0}}
ul,ol{{margin:.4rem 0 0;padding-left:1.15rem}} li{{margin:.2rem 0}}
table{{border-collapse:collapse;width:100%}}
th,td{{text-align:left;vertical-align:top;padding:.35rem .45rem;border-bottom:1px solid var(--rule);font-size:.9rem}}
thead th{{font-size:.72rem;font-weight:600;color:var(--ink-2);border-bottom:1.5px solid var(--ink);white-space:nowrap}}
.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.kpi td:first-child{{font-weight:600;min-width:9rem}} .kpi td{{min-width:9rem}}
.role{{font-family:var(--mono);font-size:.72rem;color:var(--ink-2)}}
.wf .calc{{font-family:var(--mono);font-size:.76rem;color:var(--ink-2)}}
.wf tr.sum td{{border-top:1.5px solid var(--ink);font-weight:700}}
.wf tr.cost td:last-child{{color:var(--neg)}} .wf tr.cash td{{background:var(--amber-bg)}}
.scroll{{overflow-x:auto}}
.tl{{display:grid;grid-template-columns:repeat(4,minmax(7rem,1fr));gap:0;font-size:.85rem}}
.tl div{{border-top:3px solid var(--ink);padding:.35rem .5rem 0 0}}
.tl div:nth-child(1){{border-color:var(--navy-2)}} .tl div:nth-child(4){{border-color:var(--rule)}}
.tl b{{display:block;font-family:var(--mono);font-size:.74rem;font-weight:500}}
.range{{position:relative;height:30px;margin:.6rem 0 .2rem;max-width:34rem}}
.range .bar{{position:absolute;top:11px;height:8px;background:var(--ink)}}
.range .mid{{position:absolute;top:5px;width:2px;height:20px;background:var(--amber)}}
.range .zero{{position:absolute;top:0;width:1px;height:30px;background:var(--neg)}}
.rl{{display:flex;justify-content:space-between;font-family:var(--mono);font-size:.72rem;color:var(--ink-2);max-width:34rem}}
.note{{font-size:.84rem;color:var(--ink-2)}}
.mono{{font-family:var(--mono);font-size:.8rem}}
pre{{font-family:var(--mono);font-size:.78rem;background:#f4f2ec;padding:.7rem .8rem;overflow-x:auto;margin:.5rem 0 0}}
footer{{max-width:68rem;margin:0 auto;padding:1rem 2rem 2rem;font-size:.8rem;color:var(--ink-2)}}
a{{color:var(--ink);text-underline-offset:2px}}
@media(max-width:600px){{
  body{{font-size:14.5px}} .page{{padding:.6rem 1rem 1.5rem}} footer{{padding:1rem}}
  h1{{font-size:1.65rem}} .prob{{font-size:.98rem}} .hero{{gap:.9rem}} .next p{{font-size:.96rem}}
}}
@media print{{body{{background:#fff}}}}
</style>
</head>
<body>
<main class="page">
  <p class="label">WORK SAMPLE · SYNTHETIC ASSUMPTIONS <span>· not METRO data, no measured outcomes</span></p>

  <div class="hero">
    <div class="head">
      <div class="kick">Value hypothesis · EDGE MAiA (METRO's in-house AI assistant) · synthetic numbers</div>
      <h1>It could free time worth more than it costs. <em>That isn't cash.</em></h1>
      <p class="prob">The idea: if planners ask MAiA first, they search less and interrupt experts less. The open question is whether that's worth its running cost.</p>
    </div>

    <figure class="fig">
      <p class="chain"><b>{n(B['active_users'])}</b> <i>users →</i> <b>{n(B['resolved'])}</b> <i>answered questions/yr →</i> <b>{n(B['capacity_hours'])} h</b> <i>freed</i></p>
      {bridge()}
      <p class="figcap">Year 1, synthetic base case. The amber whisker shows the P10–P90 range of net value.</p>
    </figure>

    <section class="next" aria-label="Proposed next step">
      <h2>PROPOSED NEXT STEP</h2>
      <p><b>Test before booking any value:</b> a randomised rollout across {s(P['clusters_per_arm']*2)} teams over 12 weeks, measuring expert interruptions per planner.</p>
      <p><b>Cash stays €0</b> until finance confirms a budget line has changed.</p>
    </section>
  </div>

  <div class="more">
    <h2>THE DETAIL</h2>

    <details>
      <summary><span>Hypothesis and scope<small>what's public, what's excluded</small></span></summary>
      <div class="in">
        <p><b>If</b> in-scope planners and quality, own-brand and pricing specialists take process questions to EDGE MAiA first, <b>then</b> they spend less active time searching and experts get fewer how-to interruptions.</p>
        <ul>
          <li><b>From METRO's article:</b> built in-house on Gemini, in use in 16 METRO countries, and aimed at planning, QA, own brands and pricing. Training and workshops drive acceptance.</li>
          <li><b>Not counted here:</b> forecast accuracy, label checks and onboarding speed. Each needs its own test.</li>
        </ul>
      </div>
    </details>

    <details>
      <summary><span>KPIs<small>exact numerators and denominators</small></span></summary>
      <div class="in scroll"><table class="kpi">
        <thead><tr><th>KPI</th><th>Numerator</th><th>Denominator</th><th>Role</th></tr></thead>
        <tbody>
          <tr><td>Expert how-to contacts per planner-week</td><td>Contacts to experts tagged "how-to" (tickets, Teams, 2-week expert log)</td><td>Eligible planner-weeks present, users or not</td><td class=role>primary</td></tr>
          <tr><td>Active minutes per resolved question</td><td>Timed search minutes, excluding waiting</td><td>Questions in the time-diary sample</td><td class=role>primary</td></tr>
          <tr><td>Resolution rate</td><td>Rated helpful, with no expert contact or repeat question within 48 h</td><td>Distinct questions (prompts within 30 min merged)</td><td class=role>secondary</td></tr>
          <tr><td>Adoption</td><td>Users with at least one question that week</td><td>Eligible users that week</td><td class=role>secondary</td></tr>
          <tr><td>Answer accuracy</td><td>Answers an SME grades correct and properly sourced</td><td>Graded answers ({s(F['grading_answers_per_month'])} a month, stratified)</td><td class=role>guardrail</td></tr>
          <tr><td>Critical-error rate</td><td>Answers that would breach a legal, food-safety or pricing rule</td><td>Graded answers</td><td class=role>guardrail</td></tr>
          <tr><td>Wrong-answer rework</td><td>Expert contacts caused by a wrong answer</td><td>Resolved questions</td><td class=role>guardrail</td></tr>
        </tbody>
      </table></div>
    </details>

    <details>
      <summary><span>Trial design and power<small>baseline, comparison group, sample size</small></span></summary>
      <div class="in">
        <div class="scroll"><div class="tl">
          <div><b>Weeks −8 to 0</b>Baseline: logs, time diary, expert log</div>
          <div><b>Weeks 0 to 12</b>Wave 1 live. Wave 2 is the comparison group.</div>
          <div><b>Weeks 12 to 24</b>Wave 2 live. Check wave 1 holds.</div>
          <div><b>Excluded</b>Year-end and stock-take weeks</div>
        </div></div>
        <ul>
          <li>{s(P['clusters_per_arm']*2)} teams split at random into two waves. Because the tool is already live, what's randomised is the workshops, the launch push and the timing of access for new teams.</li>
          <li>Difference-in-differences, by intention to treat. Effect per user = effect per team ÷ the adoption gap between waves.</li>
          <li><b>Power:</b> the smallest detectable drop is {P['mde_pct']:.0%}. The hypothesis implies {P['expected_pct']:.0%}, which gives {P['achieved_power']:.0%} power. At half that effect, power falls to {P['power_at_half_effect']:.0%}, and the test would need {P['clusters_needed_half_effect']} teams per arm.</li>
          <li class="note">Inputs: {s(P['clusters_per_arm'])} teams per arm, {s(P['planners_per_cluster'])} planners each, ICC {s(P['icc'])}, baseline {s(P['baseline_contacts_per_planner_week'])} contacts per planner-week, SD {s(P['sd'])}.</li>
          <li class="note">Baseline data needed: an eligible-roles roster, expert contact tags, a time-diary sample, pseudonymised usage logs, leave calendars, and a log of other changes (other AI tools, re-orgs, releases).</li>
        </ul>
      </div>
    </details>

    <details>
      <summary><span>From metric to euros<small>every step and formula</small></span></summary>
      <div class="in scroll"><table class="wf">
        <tbody>
          <tr><td>Weekly active users</td><td class=calc>{s(n(F['eligible_users']))} eligible × {s(f"{d['adoption_wau_share']:.0%}")}</td><td class=num>{n(B['active_users'])}</td></tr>
          <tr><td>Questions per year</td><td class=calc>× {s(f"{d['questions_per_active_week']:g}")}/week × {s(F['working_weeks'])} weeks</td><td class=num>{n(B['questions'])}</td></tr>
          <tr><td>Resolved</td><td class=calc>× {s(f"{d['resolution_rate']:.0%}")}</td><td class=num>{n(B['resolved'])}</td></tr>
          <tr><td>Asker hours</td><td class=calc>× {s(f"{d['asker_min_saved']:g}")} min ÷ 60</td><td class=num>{n(B['asker_hours'])} h</td></tr>
          <tr><td>Expert hours</td><td class=calc>× {s(f"{d['expert_share']:.0%}")} × {s(f"{d['expert_min_per_contact']:g}")} min ÷ 60</td><td class=num>{n(B['expert_hours'])} h</td></tr>
          <tr class=sum><td>Capacity released</td><td class=calc>≈ {B['capacity_fte']:.1f} FTE at {s(n(1600))} h</td><td class=num>{n(B['capacity_hours'])} h</td></tr>
          <tr><td>Capacity value (not cash)</td><td class=calc>× {s(f"€{d['loaded_cost_eur_h']:g}")}/h</td><td class=num>{e(B['capacity_value_eur'])}</td></tr>
          <tr class=cost><td>Running costs</td><td class=calc>usage {e(c['usage'])} + platform {e(c['platform'])} + content {e(c['kb_upkeep'])} + grading {e(c['quality_grading'])} + training {e(c['training_y1'])}</td><td class=num>−{e(B['running_cost_eur'])}</td></tr>
          <tr class=sum><td>Net capacity value, year 1</td><td class=calc>year 2 (no training): {e(B['net_y2_eur'])}. Build cost is sunk.</td><td class=num>{e(B['net_capacity_value_eur'])}</td></tr>
          <tr class=cash><td><b>Cash saving</b></td><td class=calc>{e(B['cash_base_eur'])} in the base case. {e(B['cash_conditional_eur'])} only if {s(F['cash_backfills_avoided'])} budgeted backfills ({s(e(F['backfill_cost_eur']))} each) are not hired.</td><td class=num>{e(B['cash_base_eur'])}</td></tr>
        </tbody>
      </table>
      <p class="note">Break-even is {B['breakeven_resolved_per_active_week']:.2f} resolved questions per active user per week. The base case assumes {d['questions_per_active_week']*d['resolution_rate']:.1f}.</p></div>
    </details>

    <details>
      <summary><span>Uncertainty<small>{n(S['n'])} simulated draws, stress case</small></span></summary>
      <div class="in">
        <div class="range" aria-hidden="true">
          <span class="zero" style="left:{(0 - X['all_low']) / (HI - X['all_low']) * 100:.1f}%"></span>
          <span class="bar" style="left:{(S['net_p10'] - X['all_low']) / (HI - X['all_low']) * 100:.1f}%;width:{(S['net_p90'] - S['net_p10']) / (HI - X['all_low']) * 100:.1f}%"></span>
          <span class="mid" style="left:{(S['net_p50'] - X['all_low']) / (HI - X['all_low']) * 100:.1f}%"></span>
        </div>
        <div class="rl"><span>all-low {e(X['all_low'])}</span><span>{e(HI)} →</span></div>
        <p><b>P10 {e(S['net_p10'])} · P50 {e(S['net_p50'])} · P90 {e(S['net_p90'])}</b> net year-1 capacity value. The red line marks €0.</p>
        <p class="note">Independent draws give {S['prob_net_negative']:.1%} below zero, which understates the risk. If every miss happens together, the result is {e(X['all_low'])}. The all-high case is {e(X['all_high'])}. The P50 sits below the base case because the downside ranges are wider.</p>
        <p class="note">Biggest swings, one driver at a time:</p>
        <ol class="note">{torn}</ol>
      </div>
    </details>

    <details>
      <summary><span>Guardrails and an example decision rule<small>illustrative thresholds</small></span></summary>
      <div class="in">
        <p class="note">These thresholds are synthetic examples to show the shape of a rule. They are not METRO policy or approved targets.</p>
        <ul>
          <li><b>Scale</b> if the primary KPI drops significantly (p &lt; 0.05), accuracy is at least {s('90%')} and adoption is at least {s('40%')} by week 6.</li>
          <li><b>Pause and fix</b> if the critical-error rate goes above {s('0.5%')}. Food-safety and legal answers always need human sign-off.</li>
          <li><b>Counter-metrics:</b> wrong-answer rework must not rise, and expert hours shouldn't just move into reviewing answers.</li>
          <li><b>Privacy:</b> no personal data in prompts, and logs are pseudonymised.</li>
        </ul>
      </div>
    </details>

    <details>
      <summary><span>Assumptions<small>all synthetic, low / base / high</small></span></summary>
      <div class="in scroll"><table>
        <thead><tr><th>Driver</th><th class=num>Low</th><th class=num>Base</th><th class=num>High</th></tr></thead>
        <tbody>{assump_rows}</tbody>
      </table>
      <p class="note">Every <span class="s">underlined figure</span> on this page is an illustrative assumption. <b>Synthetic assumptions.</b> None of them is METRO data or a measured result.</p></div>
    </details>

    <details>
      <summary><span>Rules against double counting<small>6 rules</small></span></summary>
      <div class="in"><ol>
        <li>Asker time counts active search only, not waiting.</li>
        <li>Expert time is counted once per avoided contact, and only for resolved questions.</li>
        <li>Onboarding speed is not added, because it overlaps with the same questions.</li>
        <li>Forecast and stock gains belong to the forecasting use case.</li>
        <li>Hours claimed by another tool (for example Copilot) are split by test result.</li>
        <li>Hours become euros once, and count as cash only when a budget changes.</li>
      </ol></div>
    </details>

    <details>
      <summary><span>Sources and how to reproduce<small>model, checks, article</small></span></summary>
      <div class="in">
        <p>Source: METRO Stories, "EDGE MAiA: AI made by METRO", May 2025, <a href="https://stories.metroag.de/en/metrocareers/edge-maia-ai-made-by-metro">stories.metroag.de</a>. Not affiliated with METRO, and made without access to any METRO data.</p>
<pre>python3 scripts/model.py    # base case, {n(S['n'])} draws (seed {S['seed']}), power
python3 scripts/build.py    # renders this page
python3 scripts/verify.py   # recomputes every figure independently</pre>
        <p class="note">Code: <a href="https://github.com/jaiw1/maia-value-hypothesis">github.com/jaiw1/maia-value-hypothesis</a></p>
      </div>
    </details>
  </div>
</main>
<footer>
  <p>Work sample by Jai Wadhwa · <a href="mailto:jai.w8a@gmail.com">jai.w8a@gmail.com</a>. All figures are synthetic assumptions. No METRO data was used and no outcomes were measured.</p>
</footer>
</body>
</html>
"""
os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
open(os.path.join(ROOT, "docs", "index.html"), "w").write(html)
print("built docs/index.html")
