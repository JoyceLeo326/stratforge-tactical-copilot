# StratForge C9 — Real-Time VALORANT & LoL Draft-to-Economy Tactical Copilot

> **Cloud9 × JetBrains: Sky's The Limit Hackathon 2026–2027**  
> **License**: MIT License  
> **Builder**: Jiarui Liu (`jrleo326@gmail.com`) | Kunming University of Science and Technology

StratForge C9 is an open-source, dual-title esports tactical analytics engine and command dashboard built for **Cloud9 coaching staffs and esports analysts** across **VALORANT** and **League of Legends**. It bridges live Ban/Pick synergy-and-counter game theory, 2,000-trial seeded Monte Carlo round economy & objective EV simulation, and pure-Python K-Means opponent tendency clustering into one sub-50ms workflow.

## Key Capabilities

1. **Draft-to-Win Probability & Counter Recommender (`backend/tactical_engine.py`)**:
   - Pairwise synergy & counter matrices for both **VALORANT** (12 pro-meta agents) and **League of Legends** (15 pro-meta champions).
   - **Role Composition Integrity Guard**: Automatically penalizes broken drafts (e.g., missing Controller/smoke denial or triple-Duelist over-stacking in VALORANT; duplicate lanes in LoL).
   - Marginal Win-Probability Gain (`+Δ Win%`) next-pick recommendation with 1-click lock-in.
2. **2,000-Trial Seeded Monte Carlo Economy & Objective Sandbox**:
   - Models VALORANT `FULL_BUY`, `HALF_BUY`, `FORCE_BUY`, and `ECO_SAVE` firepower, armor mitigation, loss-streak credit projections, 95% confidence intervals (`±1.34%–2.05%`), affordability guardrails, and 2-round Expected Value (`EV`).
   - Models LoL `CONTEST_OBJECTIVE_5V5`, `VISION_TRAP_PICK_SETUP`, and `CROSS_MAP_TURRET_TRADE` conditioned on live gold lead and Soul/Baron stakes.
3. **K-Means Opponent Tendency Clustering & Mid-Series Counter-Strat**:
   - Clusters match histories across 4 tactical dimensions (`early_aggression`, `eco_force_rate`, `macro_rotation`, `site_stack_bias`) into `AGGRO_FORCE_EXECUTION`, `DEFAULT_MACRO_CONTROL`, or `ADAPTIVE_TEMPO_HYBRID` and produces coach-ready Counter-Strat playbooks.
4. **Zero-CDN Dark Esports Command Dashboard (`web/index.html`)**:
   - Instant VALORANT / LoL switching, interactive 5v5 draft board, live pairwise SVG Counter Heatmap, 2,000-trial Monte Carlo simulator, and 4-axis Opponent Radar.

## JetBrains IDE + Junie AI Workflow (`.idea/` Included)

This repository ships pre-configured for **JetBrains PyCharm / WebStorm + JetBrains Junie**:
- `.idea/runConfigurations/Run_Tactical_Tests.xml` — One-click PyCharm test runner executing all **19 Python `unittest` cases** (`0.048s`).
- `.idea/runConfigurations/Launch_Command_Dashboard.xml` — Launches the local static server (`python -m http.server 8099 --directory web`) directly inside JetBrains Run Tool Window.
- `.idea/inspectionProfiles/Project_Default.xml` — Strict Python type-checker & unresolved-reference QA profile.
- **How JetBrains + Junie Accelerated Development**:
  - Used PyCharm's Test Runner & Debugger to isolate the **R2b VALORANT Affordability Edge Case** (where unaffordable `FULL_BUY` at 2900 credits initially outranked `ECO_SAVE`), refactoring sorting keys with Junie-assisted boundary test generation (`test_19_valorant_economy_never_recommends_unaffordable_full_buy`).
  - Used WebStorm's SVG/JS inspection to build the zero-CDN browser Mulberry32 PRNG + pairwise counter heatmap with 0 console/page errors.

## Quickstart & Verification

```bash
# 1. Run all 19 Python unit tests (zero external pip dependencies!)
python -m unittest discover -s tests -v

# 2. Run CLI tactical engine demo
python -m backend.tactical_engine

# 3. Launch Command Dashboard
python -m http.server 8099 --directory web
# Open http://localhost:8099/
```
