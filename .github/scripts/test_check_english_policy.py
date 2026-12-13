import unittest
from check_english_policy import non_ascii_letters, exempt_path, parse_diff, scan

class EnglishPolicyTests(unittest.TestCase):
    def test_non_ascii_letters(self):
        self.assertTrue(non_ascii_letters("مرحبا"))
        self.assertTrue(non_ascii_letters("café"))
        self.assertTrue(non_ascii_letters("Привет"))
        self.assertFalse(non_ascii_letters("English 123 !"))

    def test_diff_added_line_numbers(self):
        diff = """diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -4,0 +5,2 @@
+First new line
+Second new line
"""
        self.assertEqual(parse_diff(diff), {"README.md": {5, 6}})

    def test_documentation_prose_and_code_fences(self):
        self.assertEqual(scan("README.md", "# Guide\nمرحبا\n", {2}), [2])
        fenced = "# Guide\n" + chr(96) * 3 + "json\n{\"message\": \"مرحبا\"}\n" + chr(96) * 3 + "\n"
        self.assertEqual(scan("README.md", fenced, {3}), [])

    def test_explicit_example_allow_block(self):
        source = "<!-- english-policy: allow-non-english -->\nمرحبا\n<!-- english-policy: end-allow-non-english -->\n"
        self.assertEqual(scan("docs/example.md", source, {2}), [])

    def test_localization_and_fixture_paths(self):
        self.assertTrue(exempt_path("apps/mobile/lib/l10n/app_ar.arb"))
        self.assertTrue(exempt_path("tests/fixtures/arabic.json"))
        self.assertEqual(scan("tests/fixtures/sample.txt", "مرحبا\n", {1}), [])

    def test_source_comments_and_string_literals(self):
        source = 'const greeting = "مرحبا";\n// مرحبا\nconst count = 1; // تعليق\n'
        self.assertEqual(scan("src/example.ts", source, {1, 2, 3}), [2, 3])

    def test_python_comments_docstrings_and_literals(self):
        source = '''value = "مرحبا"\n# تعليق\n\ndef public_api():\n    """مرحبا"""\n    return value\n'''
        self.assertEqual(scan("src/example.py", source, {1, 2, 5}), [2, 5])

    def test_multilingual_test_strings_are_preserved(self):
        source = 'def test_output():\n    assert decode(b"مرحبا") == "مرحبا"\n'
        self.assertEqual(scan("tests/test_output.py", source, {2}), [])

if __name__ == "__main__":
    unittest.main()
