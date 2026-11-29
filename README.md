# EDGE MAiA value hypothesis (work sample, synthetic assumptions)

**Live page: https://jaiw1.github.io/maia-value-hypothesis/**

This is a one-page value hypothesis for an internal AI knowledge assistant. It uses METRO's public article on EDGE MAiA ([METRO Stories, May 2025](https://stories.metroag.de/en/metrocareers/edge-maia-ai-made-by-metro)) as the example. The page covers:

- the hypothesis
- KPIs with exact numerators and denominators
- the baseline data and measurement period
- a randomised stepped-rollout comparison design with a power calculation
- guardrails, the assumptions, and rules against double counting
- the path from metric to euros, keeping capacity released, capacity value and cash separate
- incremental running costs and the uncertainty around the result

**All figures are synthetic assumptions.** None of them is METRO data or a measured result. The author is not affiliated with METRO.

```bash
python3 scripts/model.py    # base case, 20,000-draw simulation (seed 7), stress cases, swings, power -> results/model.json
python3 scripts/build.py    # renders docs/index.html from results/model.json
python3 scripts/verify.py   # recomputes every figure without the model code; exits 1 on any mismatch
```

Standard-library Python 3.8+ only.

Jai Wadhwa · jai.w8a@gmail.com
