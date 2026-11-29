"""Check every figure on the one-pager without reusing the model code.

1. Recompute the base case, the running costs, break-even, the stress cases
   and the one-at-a-time swings by hand-written arithmetic.
2. Recompute the power calculation with erf-based normal functions.
3. Re-run the simulation with its own loop and compare percentiles.
4. Confirm each figure appears on the page, the synthetic labels are there,
   and no wording claims a measured METRO result.
Exits 1 on any failure.
"""
import json
import math
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, "results", "model.json")))
page_raw = open(os.path.join(ROOT, "docs", "index.html")).read()
page = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page_raw))
fails = []


def close(name, a, b, tol=1e-6):
    if abs(a - b) > tol * max(1, abs(b)):
        fails.append(f"{name}: model {a} vs recomputed {b}")


def on_page(txt):
    if txt not in page:
        fails.append(f"not on page: {txt!r}")


def eur(v):
    return ("−" if v < 0 else "") + f"€{abs(v) / 1000:,.0f}k"


# ---- 1. base case by hand: 1,200 x 55% x 4 x 44 x 60% ...
users, weeks = 1200, 44
adopt, qpw, res, amin, esh, emin, cost = .55, 4, .60, 9, .35, 12, 40
active = users * adopt                         # 660
q = active * qpw * weeks                       # 116,160
r = q * res                                    # 69,696
ah = r * amin / 60                             # 10,454.4
eh = r * esh * emin / 60                       # 4,878.72
hours = ah + eh
value = hours * cost
costs = {"usage": q * .03, "platform": 60000, "kb_upkeep": 1.0 * 65000,
         "quality_grading": 200 * 12 * 6 / 60 * 55, "training_y1": active * 2 * cost}
run = sum(costs.values())
B = M["base"]
for k, v in {"active_users": active, "questions": q, "resolved": r, "asker_hours": ah, "expert_hours": eh,
             "capacity_hours": hours, "capacity_value_eur": value, "running_cost_eur": run,
             "net_capacity_value_eur": value - run, "net_y2_eur": value - run + costs["training_y1"],
             "capacity_fte": hours / 1600}.items():
    close(k, B[k], v)
for k, v in costs.items():
    close(f"cost {k}", B["costs"][k], v)
close("breakeven", B["breakeven_resolved_per_active_week"],
      run / (active * weeks * (amin + esh * emin) / 60 * cost))
if B["cash_base_eur"] != 0:
    fails.append("base case books cash")
# avoided double counting: expert hours only on resolved questions, no onboarding/forecast lines in the value
if abs(B["capacity_hours"] - (B["asker_hours"] + B["expert_hours"])) > 1e-6:
    fails.append("capacity hours include something beyond asker + expert time")

# stress cases and swings, by hand
D = M["drivers"]
cost_keys = {"usage_cost_eur_per_q", "platform_eur", "kb_upkeep_fte"}


def net(dv):
    a = users * dv["adoption_wau_share"]
    qq = a * dv["questions_per_active_week"] * weeks
    rr = qq * dv["resolution_rate"]
    h = rr * dv["asker_min_saved"] / 60 + rr * dv["expert_share"] * dv["expert_min_per_contact"] / 60
    rc = qq * dv["usage_cost_eur_per_q"] + dv["platform_eur"] + dv["kb_upkeep_fte"] * 65000 + 13200 + a * 2 * dv["loaded_cost_eur_h"]
    return h * dv["loaded_cost_eur_h"] - rc


worst = {k: (v[2] if k in cost_keys else v[0]) for k, v in D.items()}
best = {k: (v[0] if k in cost_keys else v[2]) for k, v in D.items()}
close("stress all_low", M["stress"]["all_low"], net(worst))
close("stress all_high", M["stress"]["all_high"], net(best))
base_d = {k: v[1] for k, v in D.items()}
swings = []
for k, (lo, _, hi) in D.items():
    vals = [net({**base_d, k: lo}), net({**base_d, k: hi})]
    swings.append((max(vals) - min(vals), k))
swings.sort(reverse=True)
if [k for _, k in swings[:3]] != [t["driver"] for t in M["tornado"][:3]]:
    fails.append("tornado order differs")

# ---- 2. power with erf
Phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
z975, z80 = 1.959963984540054, 0.8416212335729143
if abs(Phi(z975) - 0.975) > 1e-9 or abs(Phi(z80) - 0.80) > 1e-9:
    fails.append("normal quantiles wrong")
P = M["power"]
de = 1 + 39 * 0.05
se = math.sqrt(2 * 1.2 ** 2 / (12 * 40) * de)
mde = (z975 + z80) * se
eff = .55 * 4 * .60 * .35
close("design_effect", P["design_effect"], de)
close("mde_abs", P["mde_abs"], mde)
close("expected_abs", P["expected_abs"], eff)
close("achieved_power", P["achieved_power"], Phi(eff / se - z975))
close("power_at_half_effect", P["power_at_half_effect"], Phi(eff / 2 / se - z975))
k_needed = 1
while True:                                    # smallest k with >= 80% power at half effect
    se_k = math.sqrt(2 * 1.2 ** 2 / (k_needed * 40) * de)
    if Phi(eff / 2 / se_k - z975) >= 0.80:
        break
    k_needed += 1
if k_needed != P["clusters_needed_half_effect"]:
    fails.append(f"clusters needed: model {P['clusters_needed_half_effect']} vs search {k_needed}")

# ---- 3. simulation, own loop
rng = random.Random(M["sim"]["seed"])
nets = []
for _ in range(M["sim"]["n"]):
    dv = {k: rng.triangular(v[0], v[2], v[1]) for k, v in D.items()}
    nets.append(net(dv))
nets.sort()
pct = lambda p: nets[math.ceil(p / 100 * len(nets)) - 1]
for p in (10, 50, 90):
    close(f"sim p{p}", M["sim"][f"net_p{p}"], pct(p), 1e-6)
close("prob negative", M["sim"]["prob_net_negative"], sum(x < 0 for x in nets) / len(nets))
if not (M["stress"]["all_low"] < M["sim"]["net_p10"] < M["sim"]["net_p50"] < M["sim"]["net_p90"] < M["stress"]["all_high"]):
    fails.append("uncertainty ordering broken")
if not M["sim"]["net_p50"] < B["net_capacity_value_eur"]:
    fails.append("claim 'P50 below base case' is false")

# ---- 4. the page
for txt in [eur(B["capacity_value_eur"]), eur(B["running_cost_eur"]), eur(B["net_capacity_value_eur"]), eur(B["net_y2_eur"]),
            f"{B['capacity_hours']:,.0f} h", f"{B['asker_hours']:,.0f} h", f"{B['expert_hours']:,.0f} h",
            f"{B['questions']:,.0f}", f"{B['resolved']:,.0f}", f"{B['capacity_fte']:.1f} FTE",
            f"P10 {eur(M['sim']['net_p10'])}", f"P50 {eur(M['sim']['net_p50'])}", f"P90 {eur(M['sim']['net_p90'])}",
            f"{M['sim']['prob_net_negative']:.1%}", eur(M["stress"]["all_low"]),
            f"{P['mde_pct']:.0%}", f"{P['expected_pct']:.0%}", f"{P['achieved_power']:.0%} power", f"{P['power_at_half_effect']:.0%}",
            f"{P['clusters_needed_half_effect']} teams per arm", f"{B['breakeven_resolved_per_active_week']:.2f}",
            "Synthetic assumptions.", "€0k in the base case", "16 METRO countries"]:
    on_page(txt)
# headline claims and caveats
if not (B["net_capacity_value_eur"] > 0 and M["sim"]["net_p10"] > 0):
    fails.append("headline 'worth more than it costs' not supported by base case and P10")
for txt in [f"{B['active_users']:,.0f} users", f"{B['resolved']:,.0f} answered questions/yr", f"{B['capacity_hours']:,.0f} h freed",
            "Cash stays €0", "not METRO policy", "not METRO data, no measured outcomes", "stories.metroag.de"]:
    on_page(txt)
# bridge geometry: running-cost bar must span exactly capacity value -> net value
svg = re.search(r'<svg[^>]*class="bridge".*?</svg>', page_raw, re.S).group(0)
rects = re.findall(r'<rect x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="([\d.]+)" class="(cap|cost|net|cash)"', svg)
geo = {k: (float(y), float(h)) for y, h, k in rects}
base_y = geo["cap"][0] + geo["cap"][1]
scale = geo["cap"][1] / B["capacity_value_eur"]
close("bridge cost bar", geo["cost"][1] / scale, B["running_cost_eur"], 0.01)
close("bridge net bar", geo["net"][1] / scale, B["net_capacity_value_eur"], 0.01)
close("bridge net baseline", geo["net"][0] + geo["net"][1], base_y, 0.001)
n_synth = page_raw.count('class="s"')
if n_synth < 30:
    fails.append(f"only {n_synth} synthetic markers")
for bad in ["METRO saved", "METRO achieved", "we measured", "measured at METRO", "realised savings of", "resulted in"]:
    if bad.lower() in page.lower():
        fails.append(f"outcome claim wording found: {bad}")
for m in re.finditer(r"(left|width):(-?[\d.]+)%", page_raw):
    if not 0 <= float(m.group(2)) <= 100:
        fails.append(f"range bar out of bounds: {m.group(0)}")

if fails:
    print("FAILED")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print(f"OK: base case ({len(costs)} cost lines), 2 stress cases, tornado order, power (5 values + cluster search), "
      f"{M['sim']['n']:,}-draw simulation re-run, {n_synth} synthetic markers, no outcome claims")
