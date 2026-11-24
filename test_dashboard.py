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
        self.assertEqual(len(app.tabs), 6)
        self.assertEqual(len(app.metric), 3)

    def test_budget_boundary(self):
        app = AppTest.from_file("dashboard.py").run(timeout=30)
        next(x for x in app.number_input if x.label == "Elapsed days").set_value(31)
        next(x for x in app.number_input if x.label == "Days in month").set_value(28)
        app.run(timeout=30)
        self.assertFalse(app.exception)
        self.assertTrue(any("Invalid elapsed days" in x.value for x in app.error))
