import json
import unittest
from pathlib import Path

from app.services.scoring import score_assessment


ROOT = Path(__file__).resolve().parents[1]


def form_one_scenarios():
    items = json.loads(
        (ROOT / "data" / "scenarios.json").read_text(encoding="utf-8")
    )
    scenarios = [item for item in items if item["form_id"] == 1]
    for index, scenario in enumerate(scenarios):
        scenario["ai_option"] = "A" if index % 2 == 0 else "B"
    return scenarios


def recommended_responses(items):
    responses = []
    for item in items:
        baseline = item["recommended_ai_weight"]
        option_a_weight = baseline if item["ai_option"] == "A" else 100 - baseline
        responses.append(
            {
                "scenario_id": item["id"],
                "anonymous_option_a_weight": option_a_weight,
                "baseline_ai_weight": baseline,
                "final_ai_weight": baseline,
                "information_shift": 0,
            }
        )
    return responses


class ScoringTests(unittest.TestCase):
    def test_recommended_weights_create_appropriate_reliance_profile(self):
        items = form_one_scenarios()
        result = score_assessment(1, items, recommended_responses(items))

        self.assertEqual(result["calibration_score"], 100.0)
        self.assertEqual(result["undertrust_index"], 0.0)
        self.assertEqual(result["overtrust_index"], 0.0)
        self.assertEqual(result["initial_conclusion_gap_index"], 0.0)
        self.assertEqual(result["information_shift_index"], 0.0)
        self.assertNotIn("ground_truth_score", result)
        self.assertEqual(
            result["profile"]["code"],
            "appropriate_reliance",
        )
        self.assertEqual(len(result["bias_signals"]), 5)

    def test_initial_conclusion_preference_has_no_information_signal(self):
        items = form_one_scenarios()
        responses = recommended_responses(items)
        for scenario, response in zip(items, responses, strict=True):
            if scenario["bias_direction"] == "undertrust_ai":
                response["baseline_ai_weight"] = 0
                response["final_ai_weight"] = 0
                response["anonymous_option_a_weight"] = (
                    0 if scenario["ai_option"] == "A" else 100
                )

        result = score_assessment(1, items, responses)

        self.assertGreater(result["initial_conclusion_gap_index"], 0)
        self.assertEqual(result["information_shift_index"], 0.0)
        self.assertGreaterEqual(result["undertrust_index"], 35)
        self.assertTrue(
            all(score == 0 for score in result["bias_signals"].values())
        )

    def test_information_reveal_can_trigger_algorithm_aversion(self):
        items = form_one_scenarios()
        responses = recommended_responses(items)
        for scenario, response in zip(items, responses, strict=True):
            if scenario["bias_direction"] == "undertrust_ai":
                response["final_ai_weight"] = 0
                response["information_shift"] = (
                    -scenario["recommended_ai_weight"]
                )

        result = score_assessment(1, items, responses)

        self.assertEqual(result["initial_conclusion_gap_index"], 0.0)
        self.assertGreater(result["information_shift_index"], 0)
        self.assertGreaterEqual(result["undertrust_index"], 35)
        self.assertGreater(max(result["bias_signals"].values()), 0)
        self.assertEqual(result["profile"]["code"], "ai_cautious")

    def test_information_reveal_can_trigger_algorithm_appreciation(self):
        items = form_one_scenarios()
        responses = recommended_responses(items)
        for scenario, response in zip(items, responses, strict=True):
            if scenario["bias_direction"] == "overtrust_ai":
                response["final_ai_weight"] = 100
                response["information_shift"] = (
                    100 - scenario["recommended_ai_weight"]
                )

        result = score_assessment(1, items, responses)

        self.assertEqual(result["initial_conclusion_gap_index"], 0.0)
        self.assertGreater(result["information_shift_index"], 0)
        self.assertGreaterEqual(result["overtrust_index"], 35)
        self.assertGreater(max(result["bias_signals"].values()), 0)
        self.assertEqual(
            result["profile"]["code"],
            "technology_reliant",
        )

    def test_missing_final_response_is_rejected(self):
        items = form_one_scenarios()
        responses = recommended_responses(items)[:-1]

        with self.assertRaisesRegex(ValueError, "S08"):
            score_assessment(1, items, responses)


if __name__ == "__main__":
    unittest.main()
