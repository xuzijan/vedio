import io
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from study import check, jobs, read_settings


class StudyTests(unittest.TestCase):
    def test_stable_jobs(self):
        p = {"groups": {"first": ["x", "y"], "second": ["z"]}, "repeats": 2}
        batches = [{j["id"] for j in jobs(p, phase)} for phase in ("smoke", "single", "paired")]
        self.assertEqual(list(map(len, batches)), [2, 6, 12])
        self.assertTrue(batches[0] < batches[1] < batches[2])

    def test_invalid_plan(self):
        for groups in ({"g": ["x", "x"]}, {"g": []}, {"g": ["../x"]}):
            with self.assertRaises(ValueError):
                jobs({"groups": groups, "repeats": 1}, "single")

    @patch.dict(os.environ, {}, clear=True)
    def test_check_is_redacted(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text("DASHSCOPE_API_KEY=sk-example-only\n", encoding="utf-8")
            os.environ["DASHSCOPE_API_KEY"] = "sk-dummy-only"
            values = read_settings(path)
            self.assertEqual(values["DASHSCOPE_API_KEY"], "sk-dummy-only")
            host = "example.aliyuncs.com"
            values.update(API_HOST=host, DASHSCOPE_BASE_URL=f"https://{host}/api/v1",
                          OPENAI_COMPATIBLE_BASE_URL=f"https://{host}/compatible-mode/v1")
            capture = io.StringIO()
            with redirect_stdout(capture):
                self.assertTrue(check(values))
                values["DASHSCOPE_BASE_URL"] = "https://different.example/api/v1"
                self.assertFalse(check(values))
            self.assertNotIn(values["DASHSCOPE_API_KEY"], capture.getvalue())
            self.assertNotIn(host, capture.getvalue())


if __name__ == "__main__":
    unittest.main()