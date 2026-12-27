import json
from datetime import UTC, datetime
from unittest import TestCase, main

from quote_check import PLAN, check


class TestBudget(TestCase):
    def setUp(self):
        self.budget = json.loads((PLAN / "budget.json").read_text())
        self.now = datetime(2026, 12, 23, 8, 43, tzinfo=UTC)
        self.quote = {
            "parameters": dict(self.budget["generation"], source_image_index=0),
            "available_points": 765,
            "can_submit": True,
            "expires_at": "2026-12-23T08:48:28.122Z",
            "estimated_points": 45,
        }

    def verify(self, credits=None, **changes):
        return check(
            "Owens",
            "Owens",
            self.budget,
            credits or {},
            dict(self.quote, **changes),
            self.now,
        )

    def test_original_ceiling(self):
        self.budget["limit"] = 765
        self.assertEqual(self.verify(), 720)
        self.assertEqual(self.verify({i: 45 for i in range(16)}), 0)
        with self.assertRaises(ValueError):
            self.verify({i: 45 for i in range(17)})

    def test_one_final_model_after_top_up(self):
        self.assertEqual(self.budget["limit"], 810)
        prior = {i: 45 for i in range(17)}
        self.assertEqual(self.verify(prior, available_points=60), 0)
        with self.assertRaises(ValueError):
            self.verify(prior, available_points=10)
        with self.assertRaises(ValueError):
            self.verify({i: 45 for i in range(18)}, available_points=60)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.verify({"Owens": 45})
        with self.assertRaises(ValueError):
            check("Hackman", "Owens", self.budget, {}, self.quote, self.now)

    def test_terms(self):
        for changes in [
            {"available_points": 44},
            {"estimated_points": 46},
            {"can_submit": False},
            {"expires_at": "2026-12-23T08:40:28.527Z"},
            {"parameters": dict(self.quote["parameters"], license="public")},
            {"parameters": dict(self.quote["parameters"], pbr=False)},
        ]:
            with self.subTest(keys=list(changes)), self.assertRaises(ValueError):
                self.verify(**changes)


if __name__ == "__main__":
    main()
