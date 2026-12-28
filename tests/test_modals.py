"""Exercise the strict CLI on two generated screens sharing a modal mode."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "skills/powerapps-builder/core/powerapps-yaml"
sys.path.insert(0, str(CORE))
import kit_paths  # noqa: E402,F401
import app_kit as kit
import pa_build as pb
import shadcn


class ModalTests(unittest.TestCase):
    def validate(self, visible=None, close=None, broken=None):
        gate, reset = kit.modal_mode("varTxMode", "Transferir", "Solicitar")
        screens = []
        for name, mode in (("Resumen", "Transferir"), ("Actividad", "Solicitar")):
            launch, layer = shadcn.component("Dialog", name)
            launch["props"]["OnSelect"] = f'=Set(varTxMode, "{mode}")'
            if "varId" in (close or ""):  # a variable needs a value somewhere, or Studio cannot tell its type
                launch["props"]["OnSelect"] += "; Set(varId, 1)"
            layer["name"] = "con" + name + "TxLayer"
            layer["props"]["Visible"] = "=" + (visible or gate)
            outside, panel = layer["children"]
            panel["children"][-2]["props"]["OnSelect"] = "=" + (close or reset)
            cancel = panel["children"][-1]
            cross = shadcn.component("Button", name + "Close", layout=True)[0]
            cross["props"]["Text"] = '="X"'
            panel["children"].append(cross)
            for role, button in (("outside", outside), ("cancel", cancel), ("cross", cross)):
                action = close or reset
                if broken and role == broken[0] and name == "Actividad":
                    action = broken[1]
                button["props"]["OnSelect"] = "=" + action
            screens.append(pb.screen("scr" + name, [launch, layer]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Demo.pa.yaml"
            pb.write_screens(screens, path)
            result = subprocess.run([sys.executable, CORE / "validate/validate.py", "--strict", path],
                                    capture_output=True, text=True)
            return result.returncode, result.stdout + result.stderr

    def test_reported_pattern(self):
        code, output = self.validate('Coalesce(varTxMode, "") <> ""')
        self.assertEqual(code, 1, output)
        for screen in ("Resumen", "Actividad"):
            self.assertIn(f"con{screen}TxLayer': modal Visible", output)

    def test_permanent_layer(self):
        code, output = self.validate("true")
        self.assertEqual(code, 1, output)
        self.assertEqual(output.count("modal layer always visible"), 2)

    def test_valid_gates(self):
        for args in [(), ("varOpen", "Set(varOpen, false); Set(varTried, false)"),
                     ("!IsBlank(varId)", "Set(varId, Blank())")]:
            code, output = self.validate(*args)
            self.assertEqual(code, 0, output)

    def test_each_dismissal(self):
        for broken in [("outside", "false"), ("cross", 'Set(varOther, "")'),
                       ("cancel", 'Set(varTxMode, ""); Set(varTxMode, "Solicitar")'),
                       ("cancel", 'Notify("Set(varTxMode, """")")')]:
            code, output = self.validate(broken=broken)
            self.assertEqual(code, 1, output)
            self.assertIn("conActividadTxLayer.", output)
            self.assertNotIn("conResumenTxLayer.", output)

    def test_kit_contract(self):
        self.assertEqual(kit.modal_mode("varTxMode", "Transferir", "Solicitar"),
                         ('varTxMode = "Transferir" || varTxMode = "Solicitar"', 'Set(varTxMode, "")'))
        with self.assertRaises(ValueError):
            kit.layer("Tx", "varOpen", [])
        with self.assertRaises(ValueError):
            kit.modal_mode("varTxMode", "")
