#!/usr/bin/env python3
"""Regression tests for the generated skills catalog."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))

import generate_catalog  # noqa: E402


class CatalogGeneratorTests(unittest.TestCase):
    """Validate deterministic rendering and the committed catalog artifact."""

    def test_rendered_catalog_has_exactly_one_final_newline(self) -> None:
        rendered = generate_catalog.render_catalog(generate_catalog.collect_records())

        self.assertTrue(rendered.endswith("\n"))
        self.assertFalse(rendered.endswith("\n\n"))

    def test_committed_catalog_matches_canonical_renderer(self) -> None:
        expected = generate_catalog.render_catalog(generate_catalog.collect_records())
        actual = (REPO / "SKILLS_INDEX.md").read_text(encoding="utf-8")

        self.assertEqual(actual, expected)


FIXTURE = "---\nname: fixture\ndescription: Synthetic metadata only.\n---\n"


class CatalogPathTests(unittest.TestCase):
    def setUp(self):
        scope = tempfile.TemporaryDirectory()
        self.addCleanup(scope.cleanup)
        home = Path(scope.name)
        self.repo = home / "repo"
        self.root = self.repo / "skills"
        self.root.mkdir(parents=True)
        self.outside = home / "outside"
        self.outside.mkdir()
        (self.outside / "SKILL.md").write_text(FIXTURE, encoding="utf-8")
        repo_patch = patch.object(generate_catalog, "REPO", self.repo)
        repo_patch.start()
        self.addCleanup(repo_patch.stop)

    def test_outside_root_is_rejected_before_opening_any_definition(self):
        skill = self.outside / "fixture"
        skill.mkdir()
        (skill / "SKILL.md").write_text(FIXTURE, encoding="utf-8")
        with patch.object(Path, "read_text", side_effect=AssertionError("unexpected file read")):
            with self.assertRaises(ValueError):
                generate_catalog.collect_records(self.outside)

    def test_symlink_definition_is_rejected_before_read(self):
        skill = self.root / "fixture"
        skill.mkdir()
        (skill / "SKILL.md").symlink_to(self.outside / "SKILL.md")
        with patch.object(Path, "read_text", side_effect=AssertionError("unexpected file read")):
            with self.assertRaises(ValueError):
                generate_catalog.collect_records(self.root)

    def test_symlink_directory_is_rejected_before_read(self):
        (self.root / "fixture").symlink_to(self.outside, target_is_directory=True)
        with patch.object(Path, "read_text", side_effect=AssertionError("unexpected file read")):
            with self.assertRaises(ValueError):
                generate_catalog.collect_records(self.root)

    def test_valid_synthetic_record_retains_relative_path_and_metadata(self):
        skill = self.root / "fixture"
        skill.mkdir()
        (skill / "SKILL.md").write_text(FIXTURE, encoding="utf-8")
        records = generate_catalog.collect_records(self.root)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["name"], "fixture")
        self.assertEqual(records[0]["path"], Path("skills/fixture/SKILL.md"))
        self.assertIn("Synthetic metadata only.", generate_catalog.render_catalog(records))


if __name__ == "__main__":
    unittest.main()
