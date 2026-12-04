"""StratForge C9 Tactical Analytics Package (MIT License)."""
from .tactical_engine import (
    VALORANT_ROSTER,
    LOL_ROSTER,
    evaluate_draft,
    recommend_next_picks,
    simulate_economy_round,
    cluster_opponent_tendencies,
    generate_counter_strat,
)

__all__ = [
    "VALORANT_ROSTER",
    "LOL_ROSTER",
    "evaluate_draft",
    "recommend_next_picks",
    "simulate_economy_round",
    "cluster_opponent_tendencies",
    "generate_counter_strat",
]
