import json
import unittest
from pathlib import Path
from unittest.mock import patch

from check_english_policy import main, review


class RegressionTests(unittest.TestCase):
    def test_audited_examples_and_adjacent_violations(self):
        fixture = Path(__file__).with_name("audit_examples.json")
        cases = json.loads(fixture.read_text(encoding="utf-8"))
        self.assertEqual(len(cases), 23)
        for path, line in cases:
            with self.subTest(path=path, line=line):
                prefix = "/*\n" if path.endswith(".php") else ""
                suffix = "\n*/" if prefix else ""
                n = 2 if prefix else 1
                self.assertEqual(review(path, prefix + line + suffix, None), ([], []))
                bad = prefix + line + " تعليق تقني" + suffix
                self.assertEqual(review(path, bad, None), ([n], []))

    def test_no_blanket_exceptions(self):
        for line in ['Example "تعليق"', 'Label `مرحبا`', 'Masroof · مصروف', 'Σφάλμα']:
            self.assertEqual(review("guide.md", line, None), ([1], []))

    def test_ascii_languages(self):
        for language, text in [
            ("French", "Cette fonction retourne les donnees de utilisateur."),
            ("Spanish", "Esta funcion devuelve los datos del usuario."),
            ("German", "Diese Funktion gibt die Daten zuruck."),
            ("Portuguese", "Esta funcao retorna os dados do usuario."),
            ("Italian", "Questa funzione restituisce i dati utente."),
        ]:
            with self.subTest(language=language):
                for path, source in [
                    ("docs/api.md", text), ("lib.ts", "// " + text),
                    ("config.yml", "# " + text), ("app.py", '"""' + text + '"""'),
                ]:
                    self.assertEqual(review(path, source, None), ([], [(1, language)]))

    def test_scope_and_changed_lines(self):
        text = "Esta funcion devuelve los datos del usuario."
        self.assertEqual(review("README.md", text + "\nEnglish", {2}), ([], []))
        self.assertEqual(review("README.md", "~~~\n" + text + "\n~~~", None), ([], []))
        self.assertEqual(review("fixtures/sample.txt", text, None), ([], []))
        self.assertEqual(review("ui.ts", f'const label = "{text}"', None), ([], []))
        self.assertEqual(review("README.md", "Use the file for the MIT license.", None), ([], []))

    @patch("builtins.print")
    def test_cli_advisory_does_not_fail(self, output):
        for text, status in [("Esta funcion devuelve los datos del usuario.", 0), ("تعليق", 1)]:
            with patch("sys.argv", ["check"]), patch("check_english_policy.git",
                    side_effect=["guide.md\0", text]):
                self.assertEqual(main(), status)
        output.assert_any_call("Advisory: guide.md:1: possible Spanish prose. Review manually.")
