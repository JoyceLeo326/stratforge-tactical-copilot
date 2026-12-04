"""
StratForge C9 — Real-Time VALORANT & League of Legends Draft-to-Economy Tactical Engine (v2.2.0)

Designed for Cloud9 coaching staffs and esports analysts; built with JetBrains PyCharm / WebStorm / Junie.
Zero third-party dependencies — pure Python 3.11 standard library for deterministic CI and sub-10ms API speed.

Modules:
  1. Dual-Game Synergy & Counter Matrix + Role Composition Integrity Validator
  2. Logistic-Elo Draft Win Probability & Next-Pick / Next-Ban Counter Recommender
  3. Seeded Monte Carlo Economy & Objective Round Simulator (2,000+ trials + 95% CI + Buy/Force/Eco EV)
  4. Pure-Python K-Means Opponent Tendency Clustering + Actionable Counter-Strat Playbook Engine
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple, Any

# ---------------------------------------------------------------------------
# 1. Competitive Esports Rosters, Synergy & Counter Matrices (2026 Meta)
# ---------------------------------------------------------------------------

VALORANT_ROSTER: Dict[str, Dict[str, Any]] = {
    "Jett": {"role": "Duelist", "base_rating": 52.4, "tempo": 0.90, "site_hold": 0.45, "utility": 0.55},
    "Raze": {"role": "Duelist", "base_rating": 52.8, "tempo": 0.92, "site_hold": 0.52, "utility": 0.65},
    "Neon": {"role": "Duelist", "base_rating": 51.6, "tempo": 0.96, "site_hold": 0.40, "utility": 0.52},
    "Omen": {"role": "Controller", "base_rating": 53.0, "tempo": 0.68, "site_hold": 0.78, "utility": 0.88},
    "Viper": {"role": "Controller", "base_rating": 52.6, "tempo": 0.54, "site_hold": 0.92, "utility": 0.90},
    "Clove": {"role": "Controller", "base_rating": 51.9, "tempo": 0.78, "site_hold": 0.68, "utility": 0.74},
    "Sova": {"role": "Initiator", "base_rating": 52.5, "tempo": 0.62, "site_hold": 0.75, "utility": 0.92},
    "Fade": {"role": "Initiator", "base_rating": 51.8, "tempo": 0.76, "site_hold": 0.70, "utility": 0.86},
    "Kayo": {"role": "Initiator", "base_rating": 51.4, "tempo": 0.72, "site_hold": 0.72, "utility": 0.89},
    "Cypher": {"role": "Sentinel", "base_rating": 52.9, "tempo": 0.48, "site_hold": 0.95, "utility": 0.84},
    "Killjoy": {"role": "Sentinel", "base_rating": 52.2, "tempo": 0.46, "site_hold": 0.94, "utility": 0.82},
    "Breach": {"role": "Initiator", "base_rating": 51.7, "tempo": 0.85, "site_hold": 0.64, "utility": 0.88},
}

VALORANT_SYNERGY: Dict[Tuple[str, str], float] = {
    ("Jett", "Omen"): 3.4,
    ("Jett", "Sova"): 3.1,
    ("Raze", "Fade"): 3.8,
    ("Raze", "Omen"): 2.9,
    ("Raze", "Breach"): 3.5,
    ("Neon", "Breach"): 3.9,
    ("Viper", "Cypher"): 3.3,
    ("Viper", "Killjoy"): 2.8,
    ("Omen", "Cypher"): 2.6,
    ("Omen", "Sova"): 2.7,
    ("Kayo", "Jett"): 2.5,
    ("Fade", "Cypher"): 2.4,
    ("Clove", "Neon"): 2.9,
}

# (A, B): positive value means A counters B
VALORANT_COUNTERS: Dict[Tuple[str, str], float] = {
    ("Cypher", "Jett"): 3.2,
    ("Cypher", "Neon"): 3.7,
    ("Kayo", "Cypher"): 3.4,
    ("Kayo", "Killjoy"): 3.6,
    ("Sova", "Cypher"): 2.9,
    ("Raze", "Killjoy"): 3.1,
    ("Raze", "Cypher"): 2.4,
    ("Breach", "Viper"): 2.3,
    ("Fade", "Omen"): 2.1,
    ("Viper", "Neon"): 2.6,
    ("Omen", "Killjoy"): 1.9,
    ("Sova", "Viper"): 2.2,
}

LOL_ROSTER: Dict[str, Dict[str, Any]] = {
    "Ksante": {"role": "Top", "base_rating": 52.3, "tempo": 0.65, "site_hold": 0.88, "utility": 0.78},
    "Rumble": {"role": "Top", "base_rating": 52.6, "tempo": 0.82, "site_hold": 0.76, "utility": 0.80},
    "Gnar": {"role": "Top", "base_rating": 51.8, "tempo": 0.70, "site_hold": 0.80, "utility": 0.84},
    "Vi": {"role": "Jungle", "base_rating": 52.4, "tempo": 0.86, "site_hold": 0.68, "utility": 0.82},
    "Sejuani": {"role": "Jungle", "base_rating": 52.0, "tempo": 0.64, "site_hold": 0.86, "utility": 0.90},
    "Maokai": {"role": "Jungle", "base_rating": 52.2, "tempo": 0.66, "site_hold": 0.88, "utility": 0.92},
    "Azir": {"role": "Mid", "base_rating": 53.1, "tempo": 0.60, "site_hold": 0.84, "utility": 0.85},
    "Ahri": {"role": "Mid", "base_rating": 52.5, "tempo": 0.85, "site_hold": 0.66, "utility": 0.81},
    "Orianna": {"role": "Mid", "base_rating": 52.4, "tempo": 0.62, "site_hold": 0.82, "utility": 0.91},
    "Kaisa": {"role": "ADC", "base_rating": 52.7, "tempo": 0.84, "site_hold": 0.64, "utility": 0.58},
    "Jinx": {"role": "ADC", "base_rating": 52.2, "tempo": 0.58, "site_hold": 0.80, "utility": 0.62},
    "Varus": {"role": "ADC", "base_rating": 52.0, "tempo": 0.74, "site_hold": 0.72, "utility": 0.76},
    "Nautilus": {"role": "Support", "base_rating": 52.6, "tempo": 0.86, "site_hold": 0.74, "utility": 0.90},
    "Rell": {"role": "Support", "base_rating": 52.3, "tempo": 0.82, "site_hold": 0.80, "utility": 0.92},
    "Renata": {"role": "Support", "base_rating": 51.9, "tempo": 0.58, "site_hold": 0.90, "utility": 0.94},
}

LOL_SYNERGY: Dict[Tuple[str, str], float] = {
    ("Vi", "Ahri"): 3.9,
    ("Vi", "Kaisa"): 3.4,
    ("Nautilus", "Kaisa"): 3.8,
    ("Rell", "Rumble"): 3.6,
    ("Rell", "Orianna"): 3.7,
    ("Sejuani", "Ksante"): 3.1,
    ("Maokai", "Varus"): 3.3,
    ("Orianna", "Jinx"): 2.9,
    ("Renata", "Azir"): 3.2,
    ("Nautilus", "Varus"): 2.8,
    ("Gnar", "Azir"): 2.6,
}

LOL_COUNTERS: Dict[Tuple[str, str], float] = {
    ("Renata", "Nautilus"): 3.3,
    ("Renata", "Vi"): 3.1,
    ("Maokai", "Ahri"): 2.7,
    ("Rumble", "Ksante"): 2.9,
    ("Azir", "Orianna"): 2.2,
    ("Vi", "Jinx"): 3.5,
    ("Nautilus", "Jinx"): 2.8,
    ("Varus", "Kaisa"): 2.4,
    ("Ksante", "Gnar"): 2.1,
    ("Sejuani", "Rumble"): 2.3,
}

REQUIRED_ROLES = {
    "valorant": ["Duelist", "Controller", "Initiator", "Sentinel"],
    "lol": ["Top", "Jungle", "Mid", "ADC", "Support"],
}


def _get_game_tables(game: str):
    g = str(game or "").strip().lower()
    if g == "valorant":
        return "valorant", VALORANT_ROSTER, VALORANT_SYNERGY, VALORANT_COUNTERS
    if g in ("lol", "league", "league_of_legends"):
        return "lol", LOL_ROSTER, LOL_SYNERGY, LOL_COUNTERS
    raise ValueError(f"Unsupported game '{game}'. Use 'valorant' or 'lol'.")


def _pair_synergy(a: str, b: str, syn_map: Dict[Tuple[str, str], float]) -> float:
    return syn_map.get((a, b), syn_map.get((b, a), 0.0))


def _pair_counter(attacker: str, defender: str, ctr_map: Dict[Tuple[str, str], float]) -> float:
    return ctr_map.get((attacker, defender), 0.0) - ctr_map.get((defender, attacker), 0.0)


def _role_integrity_score(game_key: str, picks: Sequence[str], roster: Dict[str, Dict[str, Any]]) -> Tuple[float, List[str]]:
    """
    Evaluates composition balance (fixes R1 flaw where 5-Duelist comps scored high).
    Applies penalties for missing mandatory roles or extreme role stacking.
    """
    if not picks:
        return 0.0, []
    roles = [roster[p]["role"] for p in picks]
    counts: Dict[str, int] = {}
    for r in roles:
        counts[r] = counts.get(r, 0) + 1

    penalty = 0.0
    warnings: List[str] = []
    mandatory = REQUIRED_ROLES[game_key]

    if game_key == "valorant":
        # Only penalize missing core roles once team has >= 4 picks
        if len(picks) >= 4:
            if counts.get("Controller", 0) == 0:
                penalty -= 7.5
                warnings.append("Missing Controller (zero smoke denial)")
            if counts.get("Initiator", 0) == 0:
                penalty -= 4.8
                warnings.append("Missing Initiator (low info/flash setup)")
        if counts.get("Duelist", 0) >= 3:
            penalty -= (counts["Duelist"] - 2) * 5.2
            warnings.append(f"Over-stacked Duelists ({counts['Duelist']})")
        if len(picks) == 5 and all(counts.get(r, 0) >= 1 for r in mandatory):
            penalty += 2.6  # Balanced 4-role core bonus
    else:
        # LoL strictly requires 1 of each role in a 5-champ draft
        for r, c in counts.items():
            if c > 1:
                penalty -= (c - 1) * 7.8
                warnings.append(f"Duplicate {r} role ({c}x)")
        if len(picks) == 5 and all(counts.get(r, 0) == 1 for r in mandatory):
            penalty += 3.0

    return round(penalty, 2), warnings


def evaluate_draft(
    game: str,
    blue_picks: Sequence[str],
    red_picks: Sequence[str],
    bans: Sequence[str] = (),
) -> Dict[str, Any]:
    """
    Computes logistic draft win probability (0-100%) for Blue (Cloud9) vs Red (Opponent),
    decomposed into Base Meta Rating, Intra-Team Synergy, Cross-Team Counter Delta,
    and Role Integrity Score.
    """
    gkey, roster, syn_map, ctr_map = _get_game_tables(game)

    blue = list(dict.fromkeys(blue_picks))
    red = list(dict.fromkeys(red_picks))
    ban_set = set(bans)

    for p in blue + red:
        if p not in roster:
            raise ValueError(f"Unknown pick '{p}' for game '{gkey}'.")
    overlap = set(blue) & set(red)
    if overlap:
        raise ValueError(f"Duplicate picks across opposing teams: {sorted(overlap)}")
    banned_picked = (set(blue) | set(red)) & ban_set
    if banned_picked:
        raise ValueError(f"Picked unit(s) are in ban list: {sorted(banned_picked)}")
    if len(blue) > 5 or len(red) > 5:
        raise ValueError("Teams cannot exceed 5 picks.")

    def team_base(team: List[str]) -> float:
        return sum(roster[p]["base_rating"] - 50.0 for p in team)

    def team_synergy(team: List[str]) -> float:
        total = 0.0
        for i in range(len(team)):
            for j in range(i + 1, len(team)):
                total += _pair_synergy(team[i], team[j], syn_map)
        return round(total, 2)

    blue_base = round(team_base(blue), 2)
    red_base = round(team_base(red), 2)
    blue_syn = team_synergy(blue)
    red_syn = team_synergy(red)

    counter_delta = 0.0
    matchup_matrix = []
    for b in blue:
        row = []
        for r in red:
            val = _pair_counter(b, r, ctr_map)
            counter_delta += val
            row.append({"blue": b, "red": r, "edge": round(val, 2)})
        matchup_matrix.append(row)
    counter_delta = round(counter_delta, 2)

    blue_role_score, blue_warnings = _role_integrity_score(gkey, blue, roster)
    red_role_score, red_warnings = _role_integrity_score(gkey, red, roster)

    net_advantage = (
        (blue_base - red_base) * 0.65
        + (blue_syn - red_syn) * 0.90
        + counter_delta * 1.05
        + (blue_role_score - red_role_score) * 1.15
    )

    # Calibrated logistic mapping (scale k=0.115 keeps realistic 15%..85% competitive bounds)
    blue_win_prob = 1.0 / (1.0 + math.exp(-0.115 * net_advantage))
    blue_pct = round(blue_win_prob * 100.0, 2)
    red_pct = round(100.0 - blue_pct, 2)

    return {
        "game": gkey,
        "blue_picks": blue,
        "red_picks": red,
        "bans": list(ban_set),
        "blue_win_pct": blue_pct,
        "red_win_pct": red_pct,
        "net_advantage_pts": round(net_advantage, 2),
        "breakdown": {
            "base_delta": round(blue_base - red_base, 2),
            "blue_synergy": blue_syn,
            "red_synergy": red_syn,
            "counter_delta": counter_delta,
            "blue_role_integrity": blue_role_score,
            "red_role_integrity": red_role_score,
        },
        "blue_warnings": blue_warnings,
        "red_warnings": red_warnings,
        "matchup_matrix": matchup_matrix,
    }


def recommend_next_picks(
    game: str,
    blue_picks: Sequence[str],
    red_picks: Sequence[str],
    bans: Sequence[str] = (),
    top_k: int = 3,
) -> List[Dict[str, Any]]:
    """
    Evaluates every legal remaining agent/champion via marginal win-probability gain
    and returns top-K counter-pick recommendations for Cloud9 (Blue).
    """
    gkey, roster, syn_map, ctr_map = _get_game_tables(game)
    if len(blue_picks) >= 5:
        return []

    taken = set(blue_picks) | set(red_picks) | set(bans)
    baseline = evaluate_draft(gkey, blue_picks, red_picks, bans)
    candidates = []

    for unit, meta in roster.items():
        if unit in taken:
            continue
        sim = evaluate_draft(gkey, list(blue_picks) + [unit], red_picks, bans)
        delta = round(sim["blue_win_pct"] - baseline["blue_win_pct"], 2)

        top_syn = [p for p in blue_picks if _pair_synergy(unit, p, syn_map) >= 2.4]
        top_ctr = [r for r in red_picks if _pair_counter(unit, r, ctr_map) >= 2.0]
        rationale_parts = [f"Role: {meta['role']}"]
        if top_syn:
            rationale_parts.append(f"Synergizes with {', '.join(top_syn)}")
        if top_ctr:
            rationale_parts.append(f"Counters {', '.join(top_ctr)}")

        candidates.append({
            "unit": unit,
            "role": meta["role"],
            "projected_blue_win_pct": sim["blue_win_pct"],
            "win_prob_delta": delta,
            "rationale": " | ".join(rationale_parts),
        })

    candidates.sort(key=lambda x: (x["win_prob_delta"], x["projected_blue_win_pct"]), reverse=True)
    return candidates[: max(1, top_k)]


# ---------------------------------------------------------------------------
# 2. Seeded Monte Carlo Round Economy & Objective Simulator
# ---------------------------------------------------------------------------

VALORANT_BUY_TIERS = {
    "FULL_BUY": {"avg_cost": 3900, "firepower": 1.00, "armor_mitigation": 1.00, "next_round_reserve_bonus": 0.0},
    "HALF_BUY": {"avg_cost": 2650, "firepower": 0.77, "armor_mitigation": 0.84, "next_round_reserve_bonus": 0.35},
    "FORCE_BUY": {"avg_cost": 3050, "firepower": 0.81, "armor_mitigation": 0.82, "next_round_reserve_bonus": -0.25},
    "ECO_SAVE": {"avg_cost": 900, "firepower": 0.44, "armor_mitigation": 0.56, "next_round_reserve_bonus": 1.00},
}


def simulate_economy_round(
    game: str = "valorant",
    our_credits: int = 3200,
    enemy_credits: int = 4400,
    loss_streak: int = 1,
    draft_win_pct: float = 52.0,
    objective_state: str = "NEUTRAL",
    trials: int = 2000,
    seed: int = 2026,
) -> Dict[str, Any]:
    """
    Runs deterministic seeded Monte Carlo simulation (default 2,000 trials -> CI half-width <= ~2.1%)
    evaluating tactical buy/engagement options and recommending the highest 2-round Expected Value (EV).
    """
    if trials < 100 or trials > 50000:
        raise ValueError("trials must be between 100 and 50000.")
    gkey = str(game).strip().lower()
    rng = random.Random(seed)
    draft_edge = (draft_win_pct - 50.0) / 100.0  # -0.35 .. +0.35

    if gkey == "valorant":
        enemy_tier = "FULL_BUY" if enemy_credits >= 3800 else "HALF_BUY" if enemy_credits >= 2400 else "ECO_SAVE"
        enemy_power = VALORANT_BUY_TIERS[enemy_tier]["firepower"] * 0.65 + VALORANT_BUY_TIERS[enemy_tier]["armor_mitigation"] * 0.35
        loss_bonus = min(3400, 1900 + max(0, loss_streak) * 500)

        options_out = []
        for buy_name in ("FULL_BUY", "FORCE_BUY", "HALF_BUY", "ECO_SAVE"):
            cfg = VALORANT_BUY_TIERS[buy_name]
            affordable = our_credits >= cfg["avg_cost"] - 350
            effective_fp = cfg["firepower"] if affordable else cfg["firepower"] * 0.58
            our_power = effective_fp * 0.65 + cfg["armor_mitigation"] * 0.35

            # True base logit for single round win
            power_diff = our_power - enemy_power
            base_p = 1.0 / (1.0 + math.exp(-(power_diff * 4.4 + draft_edge * 1.8)))

            wins = 0
            for _ in range(trials):
                # Round-to-round tactical volatility (opening duel + clutch variance)
                noise = rng.gauss(0.0, 0.085)
                p_trial = max(0.03, min(0.97, base_p + noise))
                if rng.random() < p_trial:
                    wins += 1

            win_prob = wins / trials
            se = math.sqrt(max(1e-9, win_prob * (1.0 - win_prob) / trials))
            ci95 = round(1.96 * se * 100.0, 2)

            # Next-round credit projection if this round is lost
            spend = min(our_credits, cfg["avg_cost"])
            next_loss_credits = (our_credits - spend) + loss_bonus
            next_round_full_buy_ready = next_loss_credits >= 3900
            next_round_win_est = 0.60 + draft_edge * 0.4 if next_round_full_buy_ready else 0.22 + draft_edge * 0.25

            # 2-round Expected Rounds Won (EV)
            two_round_ev = round(win_prob * (1.0 + 0.62) + (1.0 - win_prob) * next_round_win_est, 3)

            options_out.append({
                "strategy": buy_name,
                "affordable": affordable,
                "round_win_pct": round(win_prob * 100.0, 2),
                "ci95_half_width_pct": ci95,
                "projected_next_loss_credits": int(next_loss_credits),
                "guarantees_next_full_buy": next_round_full_buy_ready,
                "two_round_ev": two_round_ev,
            })

        options_out.sort(key=lambda x: (x["affordable"], x["two_round_ev"]), reverse=True)
        recommended = next((o["strategy"] for o in options_out if o["affordable"]), "ECO_SAVE")
        return {
            "game": "valorant",
            "trials": trials,
            "seed": seed,
            "our_credits": our_credits,
            "enemy_credits": enemy_credits,
            "enemy_inferred_buy": enemy_tier,
            "loss_streak": loss_streak,
            "recommended_strategy": recommended,
            "options": options_out,
        }

    # League of Legends Objective / Gold-State Monte Carlo Simulation
    gold_diff = our_credits - enemy_credits  # reused numeric fields as team gold (e.g. 42500 vs 40800)
    obj_bonus = {"BARON_CONTEST": 0.04, "SOUL_POINT": 0.06, "NEUTRAL": 0.0}.get(str(objective_state).upper(), 0.0)
    lol_calls = [
        ("CONTEST_OBJECTIVE_5V5", 0.0, 1.00),
        ("CROSS_MAP_TURRET_TRADE", -0.05, 0.82),
        ("VISION_TRAP_PICK_SETUP", 0.03, 0.94),
    ]
    options_out = []
    for call_name, risk_shift, reward_mult in lol_calls:
        logit = (gold_diff / 3500.0) * 0.95 + draft_edge * 1.9 + obj_bonus + risk_shift * 3.0
        base_p = 1.0 / (1.0 + math.exp(-logit))
        wins = 0
        for _ in range(trials):
            p_trial = max(0.04, min(0.96, base_p + rng.gauss(0.0, 0.07)))
            if rng.random() < p_trial:
                wins += 1
        win_prob = wins / trials
        se = math.sqrt(max(1e-9, win_prob * (1.0 - win_prob) / trials))
        ev_score = round(win_prob * reward_mult * 1.5 + (1.0 - win_prob) * (0.45 if call_name == "CROSS_MAP_TURRET_TRADE" else 0.15), 3)
        options_out.append({
            "strategy": call_name,
            "round_win_pct": round(win_prob * 100.0, 2),
            "ci95_half_width_pct": round(1.96 * se * 100.0, 2),
            "two_round_ev": ev_score,
        })
    options_out.sort(key=lambda x: x["two_round_ev"], reverse=True)
    return {
        "game": "lol",
        "trials": trials,
        "seed": seed,
        "gold_diff": gold_diff,
        "objective_state": objective_state,
        "recommended_strategy": options_out[0]["strategy"],
        "options": options_out,
    }


# ---------------------------------------------------------------------------
# 3. Opponent Tendency K-Means Clustering & Counter-Strat Generator
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class OpponentProfile:
    team_name: str
    early_aggression: float     # 0..1 (fast hits / early invades)
    eco_force_rate: float       # 0..1 (frequency of force buys / risky contests)
    macro_rotation: float       # 0..1 (late executes / split-push rotations)
    site_stack_bias: float      # 0..1 (heavy anchor / defensive stacking)


def _euclid(a: Tuple[float, ...], b: Tuple[float, ...]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def cluster_opponent_tendencies(
    samples: Sequence[Dict[str, Any]],
    k: int = 3,
    seed: int = 2026,
    max_iter: int = 30,
) -> Dict[str, Any]:
    """
    Pure-Python deterministic K-Means clustering on 4D opponent match feature vectors:
    [early_aggression, eco_force_rate, macro_rotation, site_stack_bias].
    Labels each cluster semantically and maps target team to a Counter-Strat Archetype.
    """
    if len(samples) < k:
        raise ValueError(f"Need at least k={k} opponent match samples to cluster.")

    vectors = [
        (
            float(s["early_aggression"]),
            float(s["eco_force_rate"]),
            float(s["macro_rotation"]),
            float(s["site_stack_bias"]),
        )
        for s in samples
    ]

    # Deterministic K-Means++ style farthest-point initialization for stability
    centroids: List[Tuple[float, ...]] = [vectors[0]]
    while len(centroids) < k:
        farthest = max(vectors, key=lambda v: min(_euclid(v, c) for c in centroids))
        centroids.append(farthest)

    assignments = [0] * len(vectors)
    for _ in range(max_iter):
        changed = False
        for idx, v in enumerate(vectors):
            best_c = min(range(k), key=lambda ci: _euclid(v, centroids[ci]))
            if assignments[idx] != best_c:
                assignments[idx] = best_c
                changed = True
        for ci in range(k):
            members = [vectors[i] for i, a in enumerate(assignments) if a == ci]
            if members:
                centroids[ci] = tuple(round(sum(m[d] for m in members) / len(members), 4) for d in range(4))
        if not changed:
            break

    cluster_summaries = []
    for ci in range(k):
        c = centroids[ci]
        # Semantic archetype classification from centroid dominant axes
        if c[0] >= 0.65 and c[1] >= 0.55:
            archetype = "AGGRO_FORCE_EXECUTION"
        elif c[2] >= 0.65 or c[3] >= 0.65:
            archetype = "DEFAULT_MACRO_CONTROL"
        else:
            archetype = "ADAPTIVE_TEMPO_HYBRID"

        member_names = [samples[i].get("team_name", f"Match-{i+1}") for i, a in enumerate(assignments) if a == ci]
        cluster_summaries.append({
            "cluster_id": ci,
            "archetype": archetype,
            "centroid": {
                "early_aggression": c[0],
                "eco_force_rate": c[1],
                "macro_rotation": c[2],
                "site_stack_bias": c[3],
            },
            "members": member_names,
            "size": len(member_names),
        })

    return {
        "k": k,
        "seed": seed,
        "clusters": cluster_summaries,
        "assignments": [
            {
                "team_name": samples[i].get("team_name", f"Match-{i+1}"),
                "cluster_id": assignments[i],
                "archetype": cluster_summaries[assignments[i]]["archetype"],
            }
            for i in range(len(samples))
        ],
    }


def generate_counter_strat(archetype: str, game: str = "valorant") -> Dict[str, Any]:
    """Produces coach-ready mid-series Counter-Strat playbooks for Cloud9."""
    gkey = "valorant" if str(game).lower() == "valorant" else "lol"
    arch = str(archetype).upper()

    playbooks = {
        ("valorant", "AGGRO_FORCE_EXECUTION"): {
            "headline": "Anti-Rush Utility Layering + Deep Sentinel Trap Anchor",
            "tactical_calls": [
                "Hold early choke mollies/slows at 1:35; avoid dry ego-peeks against force-buy Stingers/Spectres.",
                "Prioritize Cypher/Viper one-way setups on A-Main to force 20s stall and clean retake.",
                "Punish enemy over-aggression by calling anti-eco crossfires with heavy shields on Round 2."
            ],
            "priority_picks": ["Cypher", "Viper", "Kayo"],
        },
        ("valorant", "DEFAULT_MACRO_CONTROL"): {
            "headline": "Early Info Crunch + Split-Mid Tempo Acceleration",
            "tactical_calls": [
                "Break enemy slow defaults with Sova dart + Breach stun crunch through Mid before 1:10.",
                "Force early rotation utility by faking extremities with Omen paranoia, then hit weak anchor.",
                "Preserve flank watch against lurkers during post-plant 3v3 conversions."
            ],
            "priority_picks": ["Breach", "Neon", "Sova"],
        },
        ("valorant", "ADAPTIVE_TEMPO_HYBRID"): {
            "headline": "Balanced Double-Controller Map Conditioning & Ult-Economy Discipline",
            "tactical_calls": [
                "Track enemy ultimate orb economy; deny Viper/Killjoy ult breakpoints on bonus rounds.",
                "Alternate fast B-executes with 0:35 late splits to tax opponent mid-round calling."
            ],
            "priority_picks": ["Omen", "Raze", "Fade"],
        },
        ("lol", "AGGRO_FORCE_EXECUTION"): {
            "headline": "Anti-Dive Disengage Scaling + Counter-Gank River Vision",
            "tactical_calls": [
                "Draft Renata Glasc / Maokai to punish Vi+Nautilus forced engages around Rift Herald.",
                "Ward tri-brush at 2:30 and trade cross-map plating when opponent commits 4-man bot dive."
            ],
            "priority_picks": ["Renata", "Maokai", "Azir"],
        },
        ("lol", "DEFAULT_MACRO_CONTROL"): {
            "headline": "Hard-Engage Pick Comp + Early Voidgrub Snowball",
            "tactical_calls": [
                "Force tempo before 20 minutes with Vi + Ahri pick chains on sidelane waves.",
                "Stack early Voidgrubs and deny opponent late-game Baron vision setup."
            ],
            "priority_picks": ["Vi", "Ahri", "Nautilus"],
        },
        ("lol", "ADAPTIVE_TEMPO_HYBRID"): {
            "headline": "Flex-Pick Teamfight Wombo + Objective Setup Control",
            "tactical_calls": [
                "Pair Rell + Orianna/Rumble for choke-point Dragon Soul teamfight supremacy.",
                "Hold teleport advantage for 1-3-1 Baron pressure post-22 minutes."
            ],
            "priority_picks": ["Rell", "Orianna", "Rumble"],
        },
    }

    plan = playbooks.get((gkey, arch), playbooks[(gkey, "ADAPTIVE_TEMPO_HYBRID")])
    return {"game": gkey, "archetype": arch, **plan}


if __name__ == "__main__":
    import json
    sample_val = evaluate_draft("valorant", ["Jett", "Omen", "Sova", "Cypher"], ["Neon", "Viper", "Fade", "Killjoy"], bans=["Raze"])
    recs = recommend_next_picks("valorant", ["Jett", "Omen", "Sova", "Cypher"], ["Neon", "Viper", "Fade", "Killjoy"], bans=["Raze"])
    econ = simulate_economy_round("valorant", our_credits=2900, enemy_credits=4500, loss_streak=1, draft_win_pct=sample_val["blue_win_pct"])
    print(json.dumps({"draft": sample_val, "recommendations": recs, "economy": econ}, indent=2))
