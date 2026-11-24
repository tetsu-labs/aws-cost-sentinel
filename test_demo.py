import unittest
from streamlit.testing.v1 import AppTest
class DemoTests(unittest.TestCase):
    def test_demo(self):
        app=AppTest.from_file("demo.py").run(timeout=30)
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(len(app.metric),3)
        self.assertEqual(len(app.file_uploader) if hasattr(app,"file_uploader") else len(app.get("file_uploader")),0)
