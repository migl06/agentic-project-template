"""Tests for scripts/template_age.py."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import template_age

META = {"last_checked": "2026-12-09", "check_interval_days": 90}


class EvaluateTests(unittest.TestCase):
    def test_same_day_is_fresh(self) -> None:
        verdict = template_age.evaluate(META, date(2026, 12, 9))
        self.assertEqual(verdict["age_days"], 0)
        self.assertFalse(verdict["stale"])

    def test_exactly_90_days_is_still_fresh(self) -> None:
        verdict = template_age.evaluate(META, date(2027, 3, 9))
        self.assertEqual(verdict["age_days"], 90)
        self.assertFalse(verdict["stale"])

    def test_91_days_is_stale(self) -> None:
        verdict = template_age.evaluate(META, date(2027, 3, 10))
        self.assertEqual(verdict["age_days"], 91)
        self.assertTrue(verdict["stale"])

    def test_default_interval_is_90_days(self) -> None:
        verdict = template_age.evaluate({"last_checked": "2026-01-01"}, date(2026, 4, 2))
        self.assertEqual(verdict["limit_days"], 90)
        self.assertTrue(verdict["stale"])

    def test_future_date_is_invalid(self) -> None:
        with self.assertRaises(template_age.MetaError):
            template_age.evaluate(META, date(2026, 12, 1))

    def test_bad_date_is_invalid(self) -> None:
        with self.assertRaises(template_age.MetaError):
            template_age.evaluate({"last_checked": "09.12.2026"}, date(2026, 12, 9))

    def test_missing_date_is_invalid(self) -> None:
        with self.assertRaises(template_age.MetaError):
            template_age.evaluate({}, date(2026, 12, 9))

    def test_bool_interval_is_invalid(self) -> None:
        with self.assertRaises(template_age.MetaError):
            template_age.evaluate({"last_checked": "2026-12-09", "check_interval_days": True}, date(2026, 12, 9))


class MainTests(unittest.TestCase):
    def run_main(self, meta: object | None, today: str) -> int:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "meta.json"
            if meta is not None:
                path.write_text(json.dumps(meta), encoding="utf-8")
            return template_age.main(["--meta", str(path), "--today", today, "--json"])

    def test_exit_codes(self) -> None:
        meta = {"last_checked": "2026-12-09", "check_interval_days": 90}
        self.assertEqual(self.run_main(meta, "2026-12-10"), template_age.EXIT_FRESH)
        self.assertEqual(self.run_main(meta, "2027-06-01"), template_age.EXIT_STALE)
        self.assertEqual(self.run_main(None, "2026-12-10"), template_age.EXIT_INVALID)
        self.assertEqual(self.run_main([], "2026-12-10"), template_age.EXIT_INVALID)


if __name__ == "__main__":
    unittest.main()
