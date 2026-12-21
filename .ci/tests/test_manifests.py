import tempfile
import unittest
from pathlib import Path

from check_manifests import check_extension


MANIFEST = '''id = "example"
type = "theme"
name = "Example"
author = "Example Stupid Author"
schemaVersion = 1

[theme]
'''


class ManifestTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.directory = Path(scratch.name) / "example"
        self.directory.mkdir()
        self.manifest = self.directory / "manifest.toml"

    def check(self, manifest):
        self.manifest.write_text(manifest)
        check_extension(self.directory)

    def test_description_and_theme_lists_are_optional(self):
        self.check(MANIFEST)
        self.check(MANIFEST.replace("[theme]", 'description = "A theme"\n[theme]'))

    def test_author_is_required(self):
        for author in ('', 'author = ""', 'author = 42'):
            with self.subTest(author=author):
                with self.assertRaisesRegex(ValueError, "author"):
                    self.check(MANIFEST.replace('author = "Example Stupid Author"', author))

    def test_description_is_text(self):
        with self.assertRaisesRegex(ValueError, "description"):
            self.check(MANIFEST.replace("[theme]", "description = 42\n[theme]"))

    def test_identifier_matches_directory(self):
        with self.assertRaisesRegex(ValueError, "id"):
            self.check(MANIFEST.replace('id = "example"', 'id = "other"'))

    def test_schema_version_is_supported(self):
        for version in ("2", "1.0", "true"):
            with self.subTest(version=version):
                with self.assertRaisesRegex(ValueError, "schemaVersion"):
                    self.check(MANIFEST.replace("schemaVersion = 1", f"schemaVersion = {version}"))

    def test_declared_files_exist_and_stay_inside_extension(self):
        (self.directory / "example.tpl").write_text("{{ background }}")
        (self.directory / "apply.sh").write_text("#!/usr/bin/env bash\n")
        self.check(MANIFEST + 'templates = ["example.tpl"]\nscripts = ["apply.sh"]\n')
        for paths in ('templates = ["missing.tpl"]', 'scripts = ["../external.sh"]', 'templates = [".tpl"]'):
            with self.subTest(paths=paths):
                with self.assertRaises(ValueError):
                    self.check(MANIFEST + paths)

    def test_colors_must_be_valid_toml_when_present(self):
        (self.directory / "colors.toml").write_text("[colors\n")
        with self.assertRaises(ValueError):
            self.check(MANIFEST)

    def test_future_extension_categories_only_need_common_fields(self):
        self.check(MANIFEST.replace('type = "theme"', 'type = "command-palette"').split("[theme]")[0])


if __name__ == "__main__":
    unittest.main()
