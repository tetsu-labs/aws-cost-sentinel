import unittest
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

@unittest.skipIf(AppTest is None, "Streamlit not installed")
class DashboardTests(unittest.TestCase):
    def test_initial_render(self):
        app = AppTest.from_file("dashboard.py").run(timeout=30)
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(len(app.tabs), 7)
        self.assertEqual(app.tabs[6].label, "最適化履歴")
        self.assertEqual(len(app.metric), 3)

    def test_budget_boundary(self):
        app = AppTest.from_file("dashboard.py").run(timeout=30)
        app.number_input(key="elapsed_days").set_value(31)
        app.number_input(key="month_days").set_value(28)
        app.run(timeout=30)
        self.assertFalse(app.exception)
        self.assertTrue(any("Invalid elapsed days" in x.value for x in app.error))
