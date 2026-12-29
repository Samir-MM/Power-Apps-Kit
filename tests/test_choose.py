"""The guide of each component: when to use it, when not, and what to use then."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from spec_app import CORE  # noqa: E402
import app_kit  # noqa: E402,F401
import choose  # noqa: E402
import shadcn  # noqa: E402

USAGE = choose.read()


class Guide(unittest.TestCase):
    def test_every_component_has_its_entry_and_nothing_else_does(self):
        self.assertEqual(set(USAGE), set(shadcn.library))

    def test_an_entry_is_short_and_sends_to_another_component(self):
        for one in USAGE.values():
            with self.subTest(one.name):
                self.assertIn(one.job, choose.JOBS)
                self.assertTrue(one.use and one.avoid and one.words)
                self.assertLessEqual(len(one.use) + len(one.avoid), 170)
                self.assertTrue(set(one.instead) <= set(shadcn.library) - {one.name})

    def test_the_words_of_a_person_find_the_component(self):
        for need, name in {"aprobar solicitudes": "ApprovalCard", "ver ventas por mes": "TrendChart", "reservar sala": "SlotPicker",
                           "historial de cambios": "Timeline", "comparar proveedores por gasto": "RankedBars", "tareas por estado": "KanbanBoard",
                           "inicio con indicadores": "KpiGrid", "firma de entrega": "SignaturePad", "elegir un proveedor": "Combobox",
                           "menú con muchas secciones": "Sidebar"}.items():
            with self.subTest(need):
                self.assertEqual(choose.best(need)[0].name, name)

    def test_the_reference_only_names_components_that_exist(self):
        import re
        text = (CORE / "references/complex-ui.md").read_text(encoding="utf-8")
        names = set(re.findall(r"`([A-Z][a-z]+(?:[A-Z][a-z]+)+)`", text))
        self.assertGreater(len(names), 20)
        self.assertEqual(names - set(shadcn.library), set())


if __name__ == "__main__":
    unittest.main()
