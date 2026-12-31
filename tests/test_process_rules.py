import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch


os.environ["RESIZE_FILE_DIALOGS_SKIP_VENV_BOOTSTRAP"] = "1"


def load_app_module():
    module_path = Path(__file__).resolve().parents[1] / "Resize_File_Dialogs.pyw"
    spec = importlib.util.spec_from_file_location("resize_file_dialogs", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ProcessRuleScriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app_module = load_app_module()

    def _generate_script(self, rules: list[dict]) -> str:
        window = self.app_module.AhkResizerGenerator.__new__(
            self.app_module.AhkResizerGenerator
        )
        window.rules = rules
        window.exclude_titles = []
        window.paused = False
        return window._generate_ahk_script_text()

    def test_process_rule_with_manual_position_generates_expected_ahk(self):
        script = self._generate_script(
            [
                {
                    "name": "Chrome save",
                    "match_type": "process",
                    "class": "#32770",
                    "process": "Chrome.EXE",
                    "width": 1200,
                    "height": 800,
                    "position": "manual",
                    "x": -1920,
                    "y": 40,
                    "titles": [{"text": "Сохранить", "enabled": True}],
                    "enabled": True,
                }
            ]
        )

        self.assertIn('matchType: "process"', script)
        self.assertIn('process: "Chrome.EXE"', script)
        self.assertIn('position: "manual", x: -1920, y: 40', script)
        self.assertIn('WinGetProcessName("ahk_id " . hwnd)', script)
        self.assertIn(
            "StrLower(processName) != StrLower(settings.process)", script
        )
        self.assertIn("titles: []", script)
        self.assertNotIn("settings.titles.Length > 0", script)
        self.assertIn(
            "if (windowClass != settings.class || !IsTargetTitle(title, settings.titles))",
            script,
        )
        self.assertIn(
            'case "manual": newX := manualX, newY := manualY', script
        )
        self.assertIn(
            "ResizeWindow(hwnd, settings.width, settings.height, "
            "settings.position, settings.x, settings.y)",
            script,
        )

    def test_legacy_class_rule_keeps_class_matching_and_defaults(self):
        script = self._generate_script(
            [
                {
                    "name": "Legacy",
                    "class": "#32770",
                    "width": 800,
                    "height": 600,
                    "position": "center",
                    "titles": ["Открыть"],
                }
            ]
        )

        self.assertIn('matchType: "class"', script)
        self.assertIn('process: ""', script)
        self.assertIn('position: "center", x: 0, y: 0', script)
        self.assertIn(
            "if (windowClass != settings.class || !IsTargetTitle(title, settings.titles))",
            script,
        )

    def test_process_rule_without_enabled_titles_matches_any_title(self):
        script = self._generate_script(
            [
                {
                    "name": "Any BB window",
                    "match_type": "process",
                    "process": "bb.exe",
                    "width": 1688,
                    "height": 1400,
                    "position": "bottom-center",
                    "titles": [],
                    "enabled": True,
                },
                {
                    "name": "Disabled titles",
                    "match_type": "process",
                    "process": "bb.exe",
                    "width": 1688,
                    "height": 1400,
                    "position": "bottom-center",
                    "titles": [{"text": "Открытие", "enabled": False}],
                    "enabled": True,
                },
            ]
        )

        self.assertEqual(script.count("titles: []"), 2)
        self.assertNotIn("settings.titles.Length > 0", script)
        self.assertIn(
            "if (windowClass != settings.class || !IsTargetTitle(title, settings.titles))",
            script,
        )

    def test_process_path_and_coordinates_are_normalized_in_script(self):
        script = self._generate_script(
            [
                {
                    "name": "Normalized",
                    "match_type": "process",
                    "process": r"C:\Program Files\App\app.exe",
                    "width": 800,
                    "height": 600,
                    "position": "unknown",
                    "x": -999999,
                    "y": 999999,
                    "titles": ["Открыть"],
                    "enabled": True,
                }
            ]
        )

        self.assertIn('process: "app.exe"', script)
        self.assertIn('position: "center", x: -32000, y: 32000', script)
        self.assertIn("titles: []", script)

    def test_process_name_normalization(self):
        normalize = self.app_module.normalize_process_name
        self.assertEqual(normalize("chrome.exe"), "chrome.exe")
        self.assertEqual(
            normalize(r'"C:\Program Files\Google\Chrome\Application\chrome.exe"'),
            "chrome.exe",
        )
        self.assertEqual(normalize("C:/Tools/app.exe"), "app.exe")
        self.assertEqual(normalize("   "), "")

    def test_legacy_loaded_rule_gets_new_fields(self):
        legacy_rule = {
            "name": "Old",
            "class": "#32770",
            "position": "center",
            "titles": [],
        }
        result = self.app_module.normalize_rule_fields(legacy_rule)

        self.assertIs(result, legacy_rule)
        self.assertEqual(legacy_rule["match_type"], "class")
        self.assertEqual(legacy_rule["process"], "")
        self.assertEqual(legacy_rule["x"], 0)
        self.assertEqual(legacy_rule["y"], 0)

    def test_invalid_loaded_rule_fields_fall_back_to_defaults(self):
        rule = self.app_module.normalize_rule_fields(
            {
                "match_type": "bogus",
                "process": r"C:\Tools\helper.exe",
                "position": "bogus",
                "x": "not-a-number",
                "y": -40000,
            }
        )

        self.assertEqual(rule["match_type"], "class")
        self.assertEqual(rule["process"], "helper.exe")
        self.assertEqual(rule["position"], "center")
        self.assertEqual(rule["x"], 0)
        self.assertEqual(rule["y"], -32000)

    def test_import_accepts_legacy_and_process_rules(self):
        window = self.app_module.AhkResizerGenerator.__new__(
            self.app_module.AhkResizerGenerator
        )
        payload = {
            "rules": [
                {
                    "name": "Old",
                    "class": "#32770",
                    "width": 900,
                    "height": 700,
                    "position": "left",
                    "titles": ["A"],
                },
                {
                    "name": "Proc",
                    "match_type": "process",
                    "class": "",
                    "process": (
                        r"C:\Program Files\Google\Chrome\Application\chrome.exe"
                    ),
                    "width": 1000,
                    "height": 500,
                    "position": "manual",
                    "x": -1280,
                    "y": 64,
                    "titles": ["Сохранить"],
                },
                {
                    "name": "Bad",
                    "match_type": "bogus",
                    "position": "bogus",
                    "x": 999999,
                    "y": "oops",
                    "titles": [],
                },
            ]
        }

        rules, exclusions = window._parse_rules_import_payload(payload)

        self.assertEqual(exclusions, [])
        self.assertEqual(rules[0]["match_type"], "class")
        self.assertEqual(rules[0]["process"], "")
        self.assertEqual((rules[0]["x"], rules[0]["y"]), (0, 0))
        self.assertEqual(rules[1]["match_type"], "process")
        self.assertEqual(rules[1]["process"], "chrome.exe")
        self.assertEqual(rules[1]["position"], "manual")
        self.assertEqual((rules[1]["x"], rules[1]["y"]), (-1280, 64))
        self.assertEqual(rules[1]["titles"], [])
        self.assertEqual(rules[2]["match_type"], "class")
        self.assertEqual(rules[2]["position"], "center")
        self.assertEqual((rules[2]["x"], rules[2]["y"]), (32000, 0))


class FakeLineEdit:
    def __init__(self, text=""):
        self._text = text

    def text(self):
        return self._text

    def setText(self, text):
        self._text = text


class FakeSpinBox:
    def __init__(self, value):
        self._value = value
        self.set_calls = []

    def value(self):
        return self._value

    def setValue(self, value):
        self.set_calls.append(value)
        self._value = value


class FakeCombo:
    def __init__(self, data):
        self._data = data

    def currentData(self):
        return self._data


class FakeTitleItem:
    def __init__(self, text):
        self._text = text
        self._flags = 0
        self.check_state = None

    def text(self):
        return self._text

    def flags(self):
        return self._flags

    def setFlags(self, flags):
        self._flags = flags

    def setCheckState(self, state):
        self.check_state = state

    def checkState(self):
        return self.check_state


class FakeListWidget:
    def __init__(self, texts=()):
        self.items = [FakeTitleItem(text) for text in texts]

    def count(self):
        return len(self.items)

    def item(self, index):
        return self.items[index]

    def addItem(self, item):
        self.items.append(item)


class FakeCheckBox:
    def __init__(self, checked):
        self._checked = checked

    def isChecked(self):
        return self._checked


class FakeFormLayout:
    def __init__(self):
        self.rows = {}

    def setRowVisible(self, widget, visible):
        self.rows[widget] = visible


class FakeRuleItem:
    def __init__(self):
        self._text = "Old"

    def setText(self, text):
        self._text = text


class FakeRulesList:
    def __init__(self):
        self._item = FakeRuleItem()

    def currentItem(self):
        return self._item

    def row(self, item):
        return 0


class RuleFormBehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app_module = load_app_module()

    def _new_window(self):
        window = self.app_module.AhkResizerGenerator.__new__(
            self.app_module.AhkResizerGenerator
        )
        window.class_name_edit = FakeLineEdit()
        window.process_name_edit = FakeLineEdit()
        window.rule_match_type_combo = FakeCombo("class")
        window.position_combo = FakeCombo("center")
        window.titles_label = object()
        window.titles_list = FakeListWidget()
        window.title_buttons_widget = object()
        window.x_spinbox = FakeSpinBox(10)
        window.y_spinbox = FakeSpinBox(20)
        window.width_spinbox = FakeSpinBox(800)
        window.height_spinbox = FakeSpinBox(600)
        window.rule_form_layout = FakeFormLayout()
        window.messages = []
        window.log_message = lambda *args, **kwargs: window.messages.append(args)
        return window

    def test_process_rule_hides_title_rows(self):
        window = self._new_window()
        window.rule_match_type_combo = FakeCombo("process")

        window._update_rule_form_visibility()

        self.assertFalse(window.rule_form_layout.rows[window.class_name_edit])
        self.assertTrue(window.rule_form_layout.rows[window.process_name_edit])
        self.assertFalse(window.rule_form_layout.rows[window.titles_label])
        self.assertFalse(window.rule_form_layout.rows[window.titles_list])
        self.assertFalse(window.rule_form_layout.rows[window.title_buttons_widget])
        self.assertFalse(window.rule_form_layout.rows[window.x_spinbox])
        self.assertFalse(window.rule_form_layout.rows[window.y_spinbox])

    def test_class_rule_shows_title_rows_and_manual_coordinates(self):
        window = self._new_window()
        window.position_combo = FakeCombo("manual")

        window._update_rule_form_visibility()

        self.assertTrue(window.rule_form_layout.rows[window.class_name_edit])
        self.assertFalse(window.rule_form_layout.rows[window.process_name_edit])
        self.assertTrue(window.rule_form_layout.rows[window.titles_label])
        self.assertTrue(window.rule_form_layout.rows[window.titles_list])
        self.assertTrue(window.rule_form_layout.rows[window.title_buttons_widget])
        self.assertTrue(window.rule_form_layout.rows[window.x_spinbox])
        self.assertTrue(window.rule_form_layout.rows[window.y_spinbox])

    def test_inspector_does_not_capture_geometry_or_position(self):
        window = self._new_window()
        window.rule_match_type_combo = FakeCombo("class")

        with patch.object(
            self.app_module, "get_window_process_name", return_value="chrome.exe"
        ):
            window._apply_inspected_window(123, "Save As", "#32770")

        self.assertEqual(window.class_name_edit.text(), "#32770")
        self.assertEqual(window.process_name_edit.text(), "chrome.exe")
        self.assertEqual([item.text() for item in window.titles_list.items], ["Save As"])
        self.assertEqual(window.width_spinbox.set_calls, [])
        self.assertEqual(window.height_spinbox.set_calls, [])
        self.assertEqual(window.x_spinbox.set_calls, [])
        self.assertEqual(window.y_spinbox.set_calls, [])
        self.assertEqual(window.position_combo.currentData(), "center")

    def test_inspector_does_not_add_title_for_process_rule(self):
        window = self._new_window()
        window.rule_match_type_combo = FakeCombo("process")

        with patch.object(
            self.app_module, "get_window_process_name", return_value="chrome.exe"
        ):
            window._apply_inspected_window(123, "Save As", "#32770")

        self.assertEqual(window.process_name_edit.text(), "chrome.exe")
        self.assertEqual(window.titles_list.items, [])
        self.assertEqual(window.width_spinbox.set_calls, [])
        self.assertEqual(window.x_spinbox.set_calls, [])
        self.assertEqual(window.position_combo.currentData(), "center")

    def test_saving_process_rule_drops_titles(self):
        window = self._new_window()
        window.rules_list = FakeRulesList()
        window.rules = [
            {
                "name": "Rule",
                "match_type": "process",
                "class": "",
                "process": "chrome.exe",
                "width": 800,
                "height": 600,
                "position": "center",
                "x": 0,
                "y": 0,
                "titles": [],
                "enabled": True,
            }
        ]
        window.rule_name_edit = FakeLineEdit("Rule")
        window.rule_match_type_combo = FakeCombo("process")
        window.titles_list = FakeListWidget(["Save As"])
        window.titles_list.items[0].check_state = (
            self.app_module.Qt.CheckState.Checked
        )
        window.rule_enabled_checkbox = FakeCheckBox(True)

        saved = window._update_rules_from_ui(show_warnings=False)

        self.assertTrue(saved)
        self.assertEqual(window.rules[0]["titles"], [])

        window.rule_match_type_combo = FakeCombo("class")
        saved = window._update_rules_from_ui(show_warnings=False)

        self.assertTrue(saved)
        self.assertEqual(
            window.rules[0]["titles"],
            [{"text": "Save As", "enabled": True}],
        )


if __name__ == "__main__":
    unittest.main()
