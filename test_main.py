"""Small offline tests using synthetic observations for known answers."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import pandas as pd
import requests

from main import (
    LAST_YEAR, START_YEAR, correlations, coverage, divide, fetch_pages, growth,
    load_data, prepare_panel, select_end_year,
)


class AnalysisTests(unittest.TestCase):
    """Verify data boundaries, sample rules and cache fallback."""

    def setUp(self):
        """Create two reporting economies, one aggregate and one missing value."""
        self.countries = [
            {"id": code, "name": name, "region": {"id": region, "value": region}}
            for code, name, region in [("AAA", "Alpha", "R"), ("BBB", "Beta", "R"), ("WLD", "World", "NA")]
        ]
        self.rows = {
            column: [
                {"countryiso3code": code, "date": str(year), "value": value}
                for code, year, value in records
            ]
            for column, records in {
                "internet": [("AAA", START_YEAR, 20), ("AAA", START_YEAR, 20), ("AAA", LAST_YEAR, 60),
                             ("BBB", START_YEAR, 40), ("WLD", LAST_YEAR, 90)],
                "gdp": [("AAA", START_YEAR, 1000), ("AAA", LAST_YEAR, 1200),
                        ("BBB", START_YEAR, 2000), ("BBB", LAST_YEAR, 1000)],
            }.items()
        }
        self.panel = prepare_panel(self.countries, self.rows)

    def test_grid_removes_aggregates_and_preserves_missing_values(self):
        """Aggregate and identical duplicate rows do not inflate coverage."""
        self.assertEqual(set(self.panel["code"]), {"AAA", "BBB"})
        self.assertEqual(len(self.panel), 2 * (LAST_YEAR - START_YEAR + 1))
        counts = coverage(self.panel)
        self.assertEqual(counts.loc[LAST_YEAR, "paired"], 1)
        self.assertEqual(counts.loc[LAST_YEAR, "internet_missing"], 1)

    def test_conflicting_duplicates_are_rejected(self):
        """Two different values for one observation require source review."""
        self.rows["internet"].append({"countryiso3code": "AAA", "date": str(START_YEAR), "value": 21})
        with self.assertRaisesRegex(ValueError, "Conflicting duplicate"):
            prepare_panel(self.countries, self.rows)

    def test_end_year_uses_joint_coverage(self):
        """Choose the latest date above the threshold and report insufficient coverage."""
        counts = pd.DataFrame({"paired_share": [0.83, 0.81, 0.75]}, index=[2022, 2023, 2024])
        self.assertEqual(select_end_year(counts), 2023)
        with self.assertRaisesRegex(ValueError, "No year"):
            select_end_year(counts, minimum=0.90)

    def test_growth_uses_correct_units_and_common_endpoints(self):
        """Alpha qualifies for growth. Missing data exclude Beta from the matched sample."""
        sample, stats = growth(self.panel, START_YEAR, LAST_YEAR)
        self.assertEqual(list(sample["code"]), ["AAA"])
        self.assertAlmostEqual(sample["internet_gain"].iloc[0], 40)
        self.assertAlmostEqual(sample["gdp_growth"].iloc[0], 20)
        self.assertTrue(pd.isna(stats["adjusted_pearson"]))

    def test_correlations_and_fixed_cohort(self):
        """Pearson, ranks and percentiles match hand-calculable values."""
        values = pd.Series([1, 2, 3])
        for value in correlations(values, -values).values():
            self.assertAlmostEqual(value, -1.0)
        self.assertTrue(pd.isna(correlations(values, pd.Series([1, 1, 1]))["pearson"]))

        # Beta is missing in the second year and must be excluded in both years.
        data = pd.DataFrame([
            ("AAA", 2010, 0), ("AAA", 2011, 25), ("BBB", 2010, 20),
            ("CCC", 2010, 100), ("CCC", 2011, 75),
        ], columns=["code", "year", "internet"])
        summary, cohort = divide(data, 2010, 2011)
        self.assertEqual(list(cohort), ["AAA", "CCC"])
        self.assertAlmostEqual(summary.loc[2010, "p90_p10"], 80)
        self.assertAlmostEqual(summary.loc[2011, "p90_p10"], 40)
        self.assertAlmostEqual(summary.loc[2011, "median"], 50)

    def test_growth_adjustment_removes_linear_baseline_pattern(self):
        """Opposing baseline trends can hide identical residual patterns."""
        rows = []
        for code, baseline, residual in [("AAA", 10, 1), ("BBB", 20, -1), ("CCC", 30, -1), ("DDD", 40, 1)]:
            rows.append((code, code, "Region", START_YEAR, baseline, 1000))
            rows.append((code, code, "Region", LAST_YEAR, 2 * baseline + residual, 1000 * (1 + (-baseline + residual) / 100)))
        panel = pd.DataFrame(rows, columns=["code", "economy", "region", "year", "internet", "gdp"])
        _, stats = growth(panel, START_YEAR, LAST_YEAR)
        self.assertLess(stats["pearson"], -0.9)
        self.assertAlmostEqual(stats["adjusted_pearson"], 1.0)

    def test_paginated_requests_retry_transient_errors(self):
        """A timeout retries the first page before fetching the second page."""
        session = Mock()
        replies = [
            Mock(**{"json.return_value": [{"page": page, "pages": 2, "total": 2}, [{"id": page}]]})
            for page in (1, 2)
        ]
        session.get.side_effect = [requests.Timeout("temporary timeout"), *replies]
        with patch("main.sleep") as pause:
            self.assertEqual(fetch_pages(session, "country"), [{"id": 1}, {"id": 2}])
        pause.assert_called_once_with(1)
        self.assertEqual([call.kwargs["params"]["page"] for call in session.get.call_args_list], [1, 1, 2])

    def test_invalid_json_and_http_error(self):
        """Malformed JSON and permanent HTTP errors surface in readable messages."""
        session = Mock()
        session.get.return_value.json.side_effect = ValueError("invalid JSON")
        with self.assertRaisesRegex(ValueError, "Invalid World Bank JSON"):
            fetch_pages(session, "country")
        response = requests.Response()
        response.status_code = 404
        response.url = "https://api.worldbank.org/v2/country"
        session.get = Mock(return_value=response)
        with self.assertRaisesRegex(ValueError, "404"):
            fetch_pages(session, "country")
        session.get.assert_called_once()

    def test_snapshot_fallback_and_missing_snapshot(self):
        """An offline refresh preserves valid data and fails clearly without a cache."""
        with TemporaryDirectory() as folder, patch("main.fetch_pages", side_effect=ValueError("API offline")) as fetch:
            snapshot = Path(folder) / "snapshot.csv"
            with self.assertRaisesRegex(ValueError, "no local snapshot"):
                load_data(refresh=True, cache_path=snapshot)
            self.panel.to_csv(snapshot, index=False)
            fetch.reset_mock()
            cached, source = load_data(cache_path=snapshot)
            fetch.assert_not_called()
            self.assertEqual(source, "Local snapshot")
            with self.assertWarnsRegex(UserWarning, "Using the local snapshot"):
                fallback, source = load_data(refresh=True, cache_path=snapshot)
            self.assertIn("refresh failed", source)
            pd.testing.assert_frame_equal(cached, fallback)


if __name__ == "__main__":
    unittest.main()
