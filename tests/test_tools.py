import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

from token_estimate import estimate_tokens
from text_chunker import chunk_text
from json_repair import extract_json
from prompt_template import list_vars, render


class TestTools(unittest.TestCase):
    def test_estimate(self):
        self.assertGreater(estimate_tokens("你好世界 hello world"), 0)
        self.assertEqual(estimate_tokens(""), 0)

    def test_chunk(self):
        text = "第一句。第二句！\n\n第三段来了。第四句？"
        chunks = chunk_text(text, size=10, overlap=2)
        self.assertGreaterEqual(len(chunks), 2)
        self.assertIn("第一句", chunks[0])

    def test_json_repair(self):
        raw = '好的，结果如下：\n```json\n{"a": 1, "b": [1, 2,],}\n```\n希望有帮助'
        self.assertEqual(extract_json(raw), {"a": 1, "b": [1, 2]})

    def test_template(self):
        tpl = "主题是{{主题}}，风格{{ 风格 }}"
        self.assertEqual(list_vars(tpl), ["主题", "风格"])
        self.assertEqual(render(tpl, {"主题": "减肥", "风格": "幽默"}),
                         "主题是减肥，风格幽默")
        with self.assertRaises(KeyError):
            render(tpl, {"主题": "减肥"})


if __name__ == "__main__":
    unittest.main()
