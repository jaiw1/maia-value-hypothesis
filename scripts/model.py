"""Value model for a value hypothesis on EDGE MAiA (METRO's in-house AI assistant).

EVERY INPUT HERE IS A SYNTHETIC ASSUMPTION for illustration. None of it is
METRO data and nothing here is a measured outcome. The public facts used
(in-house assistant on Gemini, used in 16 countries, aimed at supply chain
planning, quality assurance, own brands and pricing, adoption pushed through
training and workshops) come from METRO's own article, cited on the page.

The model separates three things that business cases often blur:
  1. capacity released   hours of people's time freed (gross, not money)
  2. capacity value      those hours x loaded cost (an economic value, not cash)
  3. cash                only when a budget line actually changes; zero in the base case
Incremental running costs are subtracted from capacity value. Build cost is sunk.

Usage: python3 scripts/model.py   -> results/model.json
"""
import json
import math
import os
import random
from statistics import NormalDist

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED, N_SIMS = 7, 20000
HOURS_PER_FTE = 1600

# (low, base, high). Base is the mode of a triangular distribution in the simulation.
DRIVERS = {
    "adoption_wau_share":        (0.25, 0.55, 0.70),   # weekly active users / eligible users
    "questions_per_active_week": (1.5, 4.0, 6.0),      # distinct questions per active user per week
    "resolution_rate":           (0.45, 0.60, 0.75),   # resolved questions / distinct questions
    "asker_min_saved":           (2.0, 9.0, 14.0),     # active search minutes saved per resolved question
    "expert_share":              (0.20, 0.35, 0.50),   # share of resolved questions that would have gone to an expert
    "expert_min_per_contact":    (8.0, 12.0, 20.0),    # expert minutes per how-to contact
    "loaded_cost_eur_h":         (32.0, 40.0, 48.0),   # blended loaded cost per hour
    "usage_cost_eur_per_q":      (0.01, 0.03, 0.06),   # model + retrieval cost per question
    "platform_eur":              (40000, 60000, 90000),  # hosting, monitoring, on-call share
    "kb_upkeep_fte":             (0.5, 1.0, 1.5),      # content owners keeping the knowledge base current
}
FIXED = {
    "eligible_users": 1200,          # people in in-scope roles with access
    "working_weeks": 44,
    "kb_fte_cost_eur": 65000,        # loaded annual cost of a content owner
    "grading_answers_per_month": 200,
    "grading_min_per_answer": 6,
    "sme_cost_eur_h": 55.0,
    "training_hours_per_new_active_user": 2.0,   # year-1 one-off
    "cash_backfills_avoided": 2,     # conditional scenario only
    "backfill_cost_eur": 60000,
}


def evaluate(d, f=FIXED):
    active = f["eligible_users"] * d["adoption_wau_share"]
    questions = active * d["questions_per_active_week"] * f["working_weeks"]
    resolved = questions * d["resolution_rate"]
    asker_h = resolved * d["asker_min_saved"] / 60
    expert_contacts = resolved * d["expert_share"]
    expert_h = expert_contacts * d["expert_min_per_contact"] / 60
    hours = asker_h + expert_h
    capacity_value = hours * d["loaded_cost_eur_h"]
    costs = {
        "usage": questions * d["usage_cost_eur_per_q"],
        "platform": d["platform_eur"],
        "kb_upkeep": d["kb_upkeep_fte"] * f["kb_fte_cost_eur"],
        "quality_grading": f["grading_answers_per_month"] * 12 * f["grading_min_per_answer"] / 60 * f["sme_cost_eur_h"],
        "training_y1": active * f["training_hours_per_new_active_user"] * d["loaded_cost_eur_h"],
    }
    run_cost = sum(costs.values())
    return {
        "active_users": active, "questions": questions, "resolved": resolved,
        "asker_hours": asker_h, "expert_contacts_avoided": expert_contacts, "expert_hours": expert_h,
        "capacity_hours": hours, "capacity_fte": hours / HOURS_PER_FTE,
        "capacity_value_eur": capacity_value, "costs": costs, "running_cost_eur": run_cost,
        "net_capacity_value_eur": capacity_value - run_cost,
        "net_y2_eur": capacity_value - (run_cost - costs["training_y1"]),
        "cash_base_eur": 0.0,
        "cash_conditional_eur": f["cash_backfills_avoided"] * f["backfill_cost_eur"],
        "breakeven_resolved_per_active_week": run_cost / (
            active * f["working_weeks"] * (d["asker_min_saved"] + d["expert_share"] * d["expert_min_per_contact"]) / 60
            * d["loaded_cost_eur_h"]),
    }


def pctl(xs, p):                     # nearest rank on a sorted list
    return xs[max(0, math.ceil(p / 100 * len(xs)) - 1)]


def simulate():
    rng = random.Random(SEED)
    nets, caps = [], []
    for _ in range(N_SIMS):
        d = {k: rng.triangular(lo, hi, mode) for k, (lo, mode, hi) in DRIVERS.items()}
        r = evaluate(d)
        nets.append(r["net_capacity_value_eur"])
        caps.append(r["capacity_hours"])
    nets.sort(); caps.sort()
    return {
        "n": N_SIMS, "seed": SEED,
        "net_p10": pctl(nets, 10), "net_p50": pctl(nets, 50), "net_p90": pctl(nets, 90),
        "hours_p10": pctl(caps, 10), "hours_p50": pctl(caps, 50), "hours_p90": pctl(caps, 90),
        "prob_net_negative": sum(x < 0 for x in nets) / N_SIMS,
    }


def tornado(base):
    out = []
    for k, (lo, mode, hi) in DRIVERS.items():
        vals = []
        for v in (lo, hi):
            d = dict(base); d[k] = v
            vals.append(evaluate(d)["net_capacity_value_eur"])
        out.append({"driver": k, "low": min(vals), "high": max(vals), "swing": max(vals) - min(vals)})
    return sorted(out, key=lambda r: -r["swing"])


def power(base):
    """Cluster-randomised stepped rollout: wave 1 teams get workshops + launch push now, wave 2 in 12 weeks.
    Outcome: expert how-to contacts per planner-week (intention to treat, all eligible planners)."""
    z = NormalDist().inv_cdf
    p = {"clusters_per_arm": 12, "planners_per_cluster": 40, "icc": 0.05,
         "baseline_contacts_per_planner_week": 1.4, "sd": 1.2, "alpha": 0.05, "power": 0.80}
    de = 1 + (p["planners_per_cluster"] - 1) * p["icc"]
    se = math.sqrt(2 * p["sd"] ** 2 / (p["clusters_per_arm"] * p["planners_per_cluster"]) * de)
    mde = (z(1 - p["alpha"] / 2) + z(p["power"])) * se
    # expected intention-to-treat effect: contacts avoided per eligible planner-week
    expected = base["adoption_wau_share"] * base["questions_per_active_week"] * base["resolution_rate"] * base["expert_share"]
    pw = lambda eff: NormalDist().cdf(eff / se - z(1 - p["alpha"] / 2))
    # clusters per arm needed to keep 80% power if the true effect is half the hypothesis
    k_half = math.ceil(((z(1 - p["alpha"] / 2) + z(p["power"])) / (expected / 2)) ** 2
                       * 2 * p["sd"] ** 2 * de / p["planners_per_cluster"])
    return {**p, "design_effect": de, "se": se, "mde_abs": mde, "mde_pct": mde / p["baseline_contacts_per_planner_week"],
            "expected_abs": expected, "expected_pct": expected / p["baseline_contacts_per_planner_week"],
            "achieved_power": pw(expected), "power_at_half_effect": pw(expected / 2), "clusters_needed_half_effect": k_half}


def stress():
    """Correlated misses: every benefit driver at its low end and every cost driver at its high end, and the reverse."""
    cost_keys = {"usage_cost_eur_per_q", "platform_eur", "kb_upkeep_fte"}
    worst = {k: (v[2] if k in cost_keys else v[0]) for k, v in DRIVERS.items()}
    best = {k: (v[0] if k in cost_keys else v[2]) for k, v in DRIVERS.items()}
    return {"all_low": evaluate(worst)["net_capacity_value_eur"], "all_high": evaluate(best)["net_capacity_value_eur"]}


def main():
    base_d = {k: v[1] for k, v in DRIVERS.items()}
    base = evaluate(base_d)
    out = {"drivers": DRIVERS, "fixed": FIXED, "base": base, "sim": simulate(),
           "tornado": tornado(base_d), "power": power(base_d), "stress": stress()}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "results", "model.json"), "w"), indent=1)
    b = base
    print(f"hours {b['capacity_hours']:,.0f} ({b['capacity_fte']:.1f} FTE)  value €{b['capacity_value_eur']:,.0f}  "
          f"run €{b['running_cost_eur']:,.0f}  net €{b['net_capacity_value_eur']:,.0f}  net y2 €{b['net_y2_eur']:,.0f}")
    print({k: round(v) for k, v in b["costs"].items()}, "breakeven", round(b["breakeven_resolved_per_active_week"], 2))
    print({k: (round(v) if abs(v) > 1 else round(v, 3)) for k, v in out["sim"].items()})
    print([(t["driver"], round(t["swing"])) for t in out["tornado"][:4]])
    print({k: round(v, 3) for k, v in out["power"].items()})
    print({k: round(v) for k, v in out["stress"].items()})


if __name__ == "__main__":
    main()
