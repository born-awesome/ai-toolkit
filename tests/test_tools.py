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


class TestNewTools(unittest.TestCase):
    def test_context_pack(self):
        import tempfile
        from context_pack import pack
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "a.py"), "w").write("print(1)")
            open(os.path.join(d, "b.png"), "wb").write(b"\x89PNG")
            md, inc, skip = pack(d, budget_chars=10000)
            self.assertEqual(inc, ["a.py"])
            self.assertIn("print(1)", md)

    def test_agent_memory(self):
        import tempfile
        from agent_memory import add, search
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.jsonl")
            add("用户喜欢短句", ["偏好"], p)
            add("仓库名 ai-toolkit", ["项目"], p)
            self.assertEqual(len(search("短句", p)), 1)
            self.assertEqual(len(search("偏好", p)), 1)

    def test_skill_scaffold(self):
        import tempfile
        from skill_scaffold import scaffold, slugify
        self.assertEqual(slugify("My Skill!"), "my-skill")
        with tempfile.TemporaryDirectory() as d:
            path = scaffold("demo-skill", "演示", d)
            self.assertTrue(os.path.exists(path))


class TestPromptRegress(unittest.TestCase):
    def test_check_case(self):
        from prompt_regress import check_case
        case = {"expect_contains": ["你好"], "expect_not_contains": ["抱歉"],
                "expect_regex": "^.{1,50}$"}
        self.assertEqual(check_case(case, "你好，今天怎么样？"), [])
        self.assertEqual(len(check_case(case, "抱歉，我不知道")), 2)
        self.assertEqual(check_case(case, None), ["没有拿到输出"])

    def test_json_keys(self):
        from prompt_regress import check_case
        case = {"expect_json_keys": ["title", "body"]}
        self.assertEqual(check_case(case, '{"title": "t", "body": "b"}'), [])
        self.assertIn("JSON 缺少字段: body",
                      check_case(case, '{"title": "t"}'))
        self.assertIn("输出不是合法 JSON", check_case(case, "不是 JSON"))

    def test_run_offline(self):
        from prompt_regress import run
        cases = [{"name": "a", "prompt": "p", "expect_contains": ["x"]},
                 {"name": "b", "prompt": "p", "expect_contains": ["y"]}]
        outputs = {"a": "x!", "b": "z"}
        results = run(cases, lambda c: outputs[c["name"]])
        self.assertEqual([r["passed"] for r in results], [True, False])


class TestSecretScan(unittest.TestCase):
    def test_finds_and_masks(self):
        from secret_scan import scan_text
        fake_bot = "123456789" + ":" + "A" * 35
        fake_key = "sk-" + "b" * 32
        text = f"日志一行\ntoken 是 {fake_bot}\nkey={fake_key}\n"
        found = scan_text(text)
        self.assertEqual([k for _, k, _ in found],
                         ["Telegram bot token", "OpenAI 风格密钥"])
        for _, _, masked in found:
            self.assertIn("***", masked)
            self.assertNotIn(fake_bot, masked)
            self.assertNotIn(fake_key, masked)

    def test_placeholder_and_allow_line_skipped(self):
        from secret_scan import scan_text
        fake_key = "sk-" + "c" * 32
        text = ('api_key = "your-api-key-here"\n'
                 f"示例 {fake_key}  # secret-scan: allow\n"
                 "password = os.environ.get('PW')\n")
        self.assertEqual(scan_text(text), [])

    def test_hardcoded_assignment(self):
        from secret_scan import scan_text
        found = scan_text('api_key = "' + "abcd1234" + 'efgh5678"\n')
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][1], "写死的密钥赋值")

    def test_pii_only_when_asked(self):
        from secret_scan import scan_text
        text = "电话 138" + "12345678，邮箱 someone@example.com\n"
        self.assertEqual(scan_text(text), [])
        kinds = [k for _, k, _ in scan_text(text, pii=True)]
        self.assertEqual(kinds, ["手机号", "邮箱"])

    def test_redact(self):
        from secret_scan import redact_text, scan_text
        fake_key = "sk-" + "d" * 32
        out = redact_text(f"key 是 {fake_key}，别外传\n")
        self.assertNotIn(fake_key, out)
        self.assertIn("[已脱敏:OpenAI 风格密钥]", out)
        self.assertEqual(scan_text(out), [])
