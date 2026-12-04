import unittest
import math
from backend.tactical_engine import (
    VALORANT_ROSTER,
    LOL_ROSTER,
    evaluate_draft,
    recommend_next_picks,
    simulate_economy_round,
    cluster_opponent_tendencies,
    generate_counter_strat,
)


class TestStratForgeTacticalEngine(unittest.TestCase):
    def test_01_valorant_roster_and_balanced_draft_evaluation(self):
        res = evaluate_draft(
            "valorant",
            blue_picks=["Jett", "Omen", "Sova", "Cypher", "Kayo"],
            red_picks=["Neon", "Viper", "Fade", "Killjoy", "Raze"],
            bans=["Breach"],
        )
        self.assertEqual(res["game"], "valorant")
        self.assertAlmostEqual(res["blue_win_pct"] + res["red_win_pct"], 100.0, places=2)
        self.assertEqual(res["blue_warnings"], [])
        self.assertGreater(res["breakdown"]["blue_synergy"], 8.0)

    def test_02_valorant_role_integrity_penalizes_all_duelist_troll_comp(self):
        balanced = evaluate_draft(
            "valorant",
            ["Jett", "Omen", "Sova", "Cypher", "Kayo"],
            ["Raze", "Viper", "Fade", "Killjoy", "Omen"[0:0] or "Breach"],
        )
        troll = evaluate_draft(
            "valorant",
            ["Jett", "Raze", "Neon", "Cypher", "Killjoy"],
            ["Viper", "Fade", "Omen", "Sova", "Breach"],
        )
        self.assertLess(troll["breakdown"]["blue_role_integrity"], -10.0)
        self.assertTrue(any("Controller" in w for w in troll["blue_warnings"]))
        self.assertGreater(balanced["blue_win_pct"], troll["blue_win_pct"] + 15.0)

    def test_03_lol_5v5_draft_evaluation_and_synergy_counter(self):
        res = evaluate_draft(
            "lol",
            blue_picks=["Ksante", "Vi", "Ahri", "Kaisa", "Nautilus"],
            red_picks=["Rumble", "Sejuani", "Orianna", "Jinx", "Rell"],
            bans=["Renata", "Azir"],
        )
        self.assertEqual(res["game"], "lol")
        self.assertEqual(res["blue_warnings"], [])
        self.assertGreater(res["breakdown"]["blue_synergy"], 10.0)
        self.assertGreater(res["blue_win_pct"], 50.0)

    def test_04_lol_duplicate_role_detection_penalizes_invalid_comp(self):
        res = evaluate_draft(
            "lol",
            blue_picks=["Vi", "Sejuani", "Maokai", "Kaisa", "Nautilus"],
            red_picks=["Ksante", "Azir", "Jinx", "Rell", "Rumble"],
        )
        self.assertLess(res["breakdown"]["blue_role_integrity"], -12.0)
        self.assertTrue(any("Duplicate Jungle" in w for w in res["blue_warnings"]))

    def test_05_draft_symmetry_swapping_teams_inverts_win_probability(self):
        a = evaluate_draft("valorant", ["Jett", "Omen", "Sova"], ["Neon", "Viper", "Killjoy"])
        b = evaluate_draft("valorant", ["Neon", "Viper", "Killjoy"], ["Jett", "Omen", "Sova"])
        self.assertAlmostEqual(a["blue_win_pct"], b["red_win_pct"], places=1)
        self.assertAlmostEqual(a["net_advantage_pts"], -b["net_advantage_pts"], places=2)

    def test_06_validation_blocks_duplicate_cross_team_or_banned_picks(self):
        with self.assertRaises(ValueError):
            evaluate_draft("valorant", ["Jett", "Omen"], ["Jett", "Viper"])
        with self.assertRaises(ValueError):
            evaluate_draft("valorant", ["Jett"], ["Viper"], bans=["Jett"])
        with self.assertRaises(ValueError):
            evaluate_draft("chess", ["Pawn"], ["King"])

    def test_07_valorant_counter_pick_recommender_suggests_controller_when_missing(self):
        recs = recommend_next_picks(
            "valorant",
            blue_picks=["Jett", "Sova", "Cypher", "Kayo"],
            red_picks=["Neon", "Viper", "Fade", "Killjoy"],
            bans=["Raze"],
            top_k=3,
        )
        self.assertEqual(len(recs), 3)
        self.assertEqual(recs[0]["role"], "Controller")
        self.assertGreater(recs[0]["win_prob_delta"], 5.0)

    def test_08_lol_counter_pick_recommender_suggests_disengage_into_dive(self):
        recs = recommend_next_picks(
            "lol",
            blue_picks=["Ksante", "Maokai", "Azir", "Varus"],
            red_picks=["Rumble", "Vi", "Ahri", "Kaisa", "Nautilus"],
            top_k=3,
        )
        self.assertEqual(len(recs), 3)
        self.assertEqual(recs[0]["unit"], "Renata")
        self.assertIn("Counters", recs[0]["rationale"])

    def test_09_recommender_returns_empty_when_draft_complete(self):
        recs = recommend_next_picks(
            "valorant",
            ["Jett", "Omen", "Sova", "Cypher", "Kayo"],
            ["Raze", "Viper", "Fade", "Killjoy", "Breach"],
        )
        self.assertEqual(recs, [])

    def test_10_monte_carlo_valorant_deterministic_seed_reproducibility(self):
        r1 = simulate_economy_round("valorant", our_credits=3100, enemy_credits=4600, loss_streak=1, trials=2000, seed=42)
        r2 = simulate_economy_round("valorant", our_credits=3100, enemy_credits=4600, loss_streak=1, trials=2000, seed=42)
        self.assertEqual(r1["options"], r2["options"])
        self.assertEqual(r1["recommended_strategy"], r2["recommended_strategy"])

    def test_11_monte_carlo_confidence_interval_shrinks_under_2000_trials(self):
        low_n = simulate_economy_round("valorant", our_credits=4200, enemy_credits=4200, trials=100, seed=7)
        high_n = simulate_economy_round("valorant", our_credits=4200, enemy_credits=4200, trials=2000, seed=7)
        self.assertLess(high_n["options"][0]["ci95_half_width_pct"], 2.3)
        self.assertGreater(low_n["options"][0]["ci95_half_width_pct"], high_n["options"][0]["ci95_half_width_pct"] * 3.0)

    def test_12_valorant_rich_full_buy_beats_eco_save_on_win_probability(self):
        res = simulate_economy_round("valorant", our_credits=4600, enemy_credits=4400, loss_streak=0, draft_win_pct=55.0, trials=2000, seed=2026)
        by_name = {o["strategy"]: o for o in res["options"]}
        self.assertGreater(by_name["FULL_BUY"]["round_win_pct"], by_name["ECO_SAVE"]["round_win_pct"] + 25.0)
        self.assertEqual(res["recommended_strategy"], "FULL_BUY")

    def test_13_valorant_broke_team_eco_save_guarantees_next_round_full_buy(self):
        res = simulate_economy_round("valorant", our_credits=2400, enemy_credits=4800, loss_streak=2, trials=2000, seed=2026)
        by_name = {o["strategy"]: o for o in res["options"]}
        self.assertTrue(by_name["ECO_SAVE"]["guarantees_next_full_buy"])
        self.assertFalse(by_name["FORCE_BUY"]["guarantees_next_full_buy"])

    def test_14_lol_objective_monte_carlo_responds_to_gold_lead(self):
        ahead = simulate_economy_round("lol", our_credits=48500, enemy_credits=42000, objective_state="SOUL_POINT", trials=2000, seed=99)
        behind = simulate_economy_round("lol", our_credits=41000, enemy_credits=47500, objective_state="NEUTRAL", trials=2000, seed=99)
        ahead_5v5 = next(o for o in ahead["options"] if o["strategy"] == "CONTEST_OBJECTIVE_5V5")
        behind_5v5 = next(o for o in behind["options"] if o["strategy"] == "CONTEST_OBJECTIVE_5V5")
        self.assertGreater(ahead_5v5["round_win_pct"], behind_5v5["round_win_pct"] + 30.0)

    def test_15_monte_carlo_rejects_out_of_bounds_trial_count(self):
        with self.assertRaises(ValueError):
            simulate_economy_round("valorant", trials=10)
        with self.assertRaises(ValueError):
            simulate_economy_round("valorant", trials=100000)

    def test_16_kmeans_opponent_clustering_separates_three_tactical_archetypes(self):
        samples = [
            {"team_name": "PRX-Style-1", "early_aggression": 0.91, "eco_force_rate": 0.84, "macro_rotation": 0.28, "site_stack_bias": 0.25},
            {"team_name": "PRX-Style-2", "early_aggression": 0.86, "eco_force_rate": 0.78, "macro_rotation": 0.32, "site_stack_bias": 0.30},
            {"team_name": "FNC-Macro-1", "early_aggression": 0.22, "eco_force_rate": 0.18, "macro_rotation": 0.90, "site_stack_bias": 0.82},
            {"team_name": "FNC-Macro-2", "early_aggression": 0.28, "eco_force_rate": 0.24, "macro_rotation": 0.85, "site_stack_bias": 0.79},
            {"team_name": "Hybrid-1", "early_aggression": 0.54, "eco_force_rate": 0.45, "macro_rotation": 0.55, "site_stack_bias": 0.48},
            {"team_name": "Hybrid-2", "early_aggression": 0.50, "eco_force_rate": 0.42, "macro_rotation": 0.58, "site_stack_bias": 0.52},
        ]
        res = cluster_opponent_tendencies(samples, k=3, seed=2026)
        archetypes = {c["archetype"] for c in res["clusters"]}
        self.assertEqual(archetypes, {"AGGRO_FORCE_EXECUTION", "DEFAULT_MACRO_CONTROL", "ADAPTIVE_TEMPO_HYBRID"})
        self.assertEqual(sum(c["size"] for c in res["clusters"]), 6)

    def test_17_counter_strat_playbook_returns_actionable_picks_for_both_games(self):
        val_plan = generate_counter_strat("AGGRO_FORCE_EXECUTION", "valorant")
        lol_plan = generate_counter_strat("AGGRO_FORCE_EXECUTION", "lol")
        self.assertIn("Cypher", val_plan["priority_picks"])
        self.assertIn("Renata", lol_plan["priority_picks"])
        self.assertGreaterEqual(len(val_plan["tactical_calls"]), 3)

    def test_18_roster_integrity_all_agents_and_champions_have_valid_metrics(self):
        for name, meta in VALORANT_ROSTER.items():
            self.assertIn(meta["role"], ["Duelist", "Controller", "Initiator", "Sentinel"], msg=name)
            self.assertTrue(45.0 <= meta["base_rating"] <= 60.0)
        for name, meta in LOL_ROSTER.items():
            self.assertIn(meta["role"], ["Top", "Jungle", "Mid", "ADC", "Support"], msg=name)
            self.assertTrue(45.0 <= meta["base_rating"] <= 60.0)

    def test_19_valorant_economy_never_recommends_unaffordable_full_buy(self):
        res = simulate_economy_round("valorant", our_credits=2900, enemy_credits=4500, loss_streak=1, trials=2000, seed=2026)
        chosen = next(o for o in res["options"] if o["strategy"] == res["recommended_strategy"])
        self.assertTrue(chosen["affordable"], "Recommended strategy must always be affordable!")
        self.assertEqual(res["recommended_strategy"], "ECO_SAVE")


if __name__ == "__main__":
    unittest.main()
