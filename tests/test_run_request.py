"""One build request = one kind and one fiscal year, from a fresh download or a preserved snapshot."""
import unittest

from pipeline.run_request import validate


class RunRequestTests(unittest.TestCase):
    def test_refresh_and_rebuild_requests(self):
        self.assertEqual(validate({"kind": "assistance", "year": 2025, "source": "refresh"})["source"], "refresh")
        r = validate({"kind": "contracts", "year": 2021, "source": "rebuild",
                      "snapshot_tag": "build-fy2021-contracts-2026-11-06",
                      "source_name": "FY2021_All_Contracts_Full_20261106.zip"})
        self.assertEqual(r["snapshot_tag"], "build-fy2021-contracts-2026-11-06")

    def test_bad_requests_are_refused(self):
        bad = [
            {"kind": "loans", "year": 2025, "source": "refresh"},
            {"kind": "assistance", "year": 2019, "source": "refresh"},
            {"kind": "assistance", "year": "2025", "source": "refresh"},
            {"kind": "assistance", "year": 2025, "source": "latest"},
            {"kind": "assistance", "year": 2025, "source": "rebuild"},
            {"kind": "assistance", "year": 2025, "source": "rebuild", "snapshot_tag": "t",
             "source_name": "FY2025_All_Contracts_Full_20261106.zip"},  # wrong kind for the file
            {"kind": "assistance", "year": 2025, "source": "rebuild", "snapshot_tag": "t; rm -rf /",
             "source_name": "FY2025_All_Assistance_Full_20261106.zip"},
            {"kind": "assistance", "year": 2025, "source": "refresh", "snapshot_tag": "t"},
            {"kind": "assistance", "year": 2025, "source": "refresh", "deleted_keys_tag": "d"},
            {"kind": "assistance", "year": 2025, "source": "refresh", "years": [2024]},
        ]
        for request in bad:
            with self.subTest(request=request), self.assertRaises(ValueError):
                validate(request)

    def test_malformed_requests_are_refused_with_a_clear_error(self):
        # Wrong JSON shapes and non-string tags must fail validation, not crash with a TypeError.
        bad = [
            ["kind", "contracts"],
            "contracts",
            {"kind": "contracts", "year": 2025, "source": "rebuild", "snapshot_tag": 7,
             "source_name": "FY2025_All_Contracts_Full_20261106.zip"},
            {"kind": "contracts", "year": 2025, "source": "rebuild", "snapshot_tag": "t",
             "source_name": ["FY2025_All_Contracts_Full_20261106.zip"]},
            {"kind": "contracts", "year": 2025, "source": "refresh", "deleted_keys_tag": 5},
        ]
        for request in bad:
            with self.subTest(request=request), self.assertRaises(ValueError):
                validate(request)

    def test_contracts_may_carry_deleted_keys_tag(self):
        r = validate({"kind": "contracts", "year": 2025, "source": "rebuild",
                      "snapshot_tag": "build-fy2025-contracts-2026-11-06-47b4a4d",
                      "source_name": "FY2025_All_Contracts_Full_20261106.zip",
                      "deleted_keys_tag": "build-delta-contracts-2026-11-06-47b4a4d"})
        self.assertEqual(r["deleted_keys_tag"], "build-delta-contracts-2026-11-06-47b4a4d")
        self.assertEqual(validate({"kind": "contracts", "year": 2025, "source": "refresh"})["deleted_keys_tag"], "")


if __name__ == "__main__":
    unittest.main()
