"""The layout of the generated Power Fx: it must be easy to read and never change what a formula does."""
import re
import sys
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
from format_fx import WIDTH, format_fx  # noqa: E402

SAVE = ('If(IsBlank(txtName.Text), Set(varTried, true), GuardarUsuario(varUser.ID, Trim(txtName.Text), Lower(Trim(txtMail.Text)), "Lector"), '
        'MostrarAviso("success", "Usuario; agregado, sí", ""); Set(varOpen, false), MostrarAviso("error", "No se pudo guardar.", varErrorDatos))')


def tokens(code):
    return re.sub(r"\s+", "", re.sub(r"//[^\n]*", "", code))


class Format(unittest.TestCase):
    def test_a_short_formula_stays_on_its_line(self):
        self.assertEqual(format_fx("Set(varOpen, true)"), "Set(varOpen, true)")

    def test_one_step_per_line(self):
        self.assertEqual(format_fx("Set(varA, 1); Set(varB, 2)"), "Set(varA, 1);\nSet(varB, 2)")

    def test_a_long_formula_is_split_and_keeps_its_code(self):
        made = format_fx(SAVE)
        self.assertEqual(tokens(made), tokens(SAVE))
        self.assertLessEqual(max(map(len, made.splitlines())), WIDTH)
        self.assertIn('"Usuario; agregado, sí"', made)       # the separators inside a text are text
        self.assertEqual(format_fx(made), made)

    def test_the_cases_of_a_switch_stay_together(self):
        made = format_fx("Switch(" + "LookUp(colPantallas, Pantalla = varScreenName, RolMinimo)" + ', "Admin", 3, "Editor", 2, "Lector", 1, 0) + CountRows(colX)')
        self.assertRegex(made, r'\n +"Admin", 3,\n +"Editor", 2,\n')

    def test_what_it_cannot_read_is_left_alone(self):
        for odd in ('$"Hola {varName}, tienes {CountRows(colX)} avisos"', "If(a, b", '"sin cerrar'):
            self.assertEqual(format_fx(odd), odd)


if __name__ == "__main__":
    unittest.main()
