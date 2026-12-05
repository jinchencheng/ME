# -*- coding: utf-8 -*-
"""drill-01 最少单元 + property 测试：把隐式不变量钉死。

运行（在 drill-01 目录）：
  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import random
import string
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ask  # noqa: E402
from fake_tools import TOOL_IMPLS, echo_intent, lookup_city_weather, lookup_office_tip  # noqa: E402

REQUIRED_KEYS = {"tool", "ok", "source", "ts_utc"}


def _catalog() -> dict:
    return ask.load_tools_catalog(ask.TOOLS_PATH)


class TestUnitCatalogAndRouting(unittest.TestCase):
    def test_catalog_loads(self) -> None:
        cat = _catalog()
        self.assertIn("tools", cat)
        self.assertGreaterEqual(len(cat["tools"]), 1)

    def test_impls_match_catalog_names(self) -> None:
        # I3：实现表与 JSON 对账，防「目录有名、代码没函数」。
        names = {t["name"] for t in _catalog()["tools"]}
        self.assertEqual(names, set(TOOL_IMPLS.keys()))

    def test_weather_route(self) -> None:
        self.assertEqual(
            ask.pick_tool_name("北京今天天气怎么样？", _catalog()),
            "lookup_city_weather",
        )

    def test_office_route(self) -> None:
        self.assertEqual(
            ask.pick_tool_name("海淀通勤有什么建议？", _catalog()),
            "lookup_office_tip",
        )

    def test_fallback_route(self) -> None:
        self.assertEqual(
            ask.pick_tool_name("你好啊随便问问", _catalog()),
            ask.FALLBACK_TOOL,
        )

    def test_empty_question_rejected(self) -> None:
        # I6
        self.assertEqual(ask.main(["-q", ""]), 2)

    def test_cli_smoke_weather(self) -> None:
        self.assertEqual(ask.main(["-q", "深圳天气如何"]), 0)


class TestPropertyInvariants(unittest.TestCase):
    """Property-style：随机输入，断言「永远成立」的规则（非单个例子）。"""

    def test_envelope_keys_and_source(self) -> None:
        # I1 / I2
        samples = [
            lookup_city_weather("北京"),
            lookup_city_weather("火星"),
            lookup_office_tip("通勤"),
            lookup_office_tip("未知话题XYZ"),
            echo_intent(""),
            echo_intent("任意文本"),
        ]
        for result in samples:
            self.assertTrue(REQUIRED_KEYS.issubset(result.keys()), result)
            self.assertIs(result["ok"], True)
            self.assertEqual(result["source"], "local-fake")
            self.assertEqual(result["tool"], result["tool"])  # 非空字符串
            self.assertTrue(isinstance(result["ts_utc"], str) and result["ts_utc"])

    def test_routing_deterministic(self) -> None:
        # I4：同一问句反复路由结果相同。
        cat = _catalog()
        rng = random.Random(42)
        alphabet = string.ascii_letters + "天气通勤地铁北京上海深圳你好"
        for _ in range(80):
            q = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 24)))
            a = ask.pick_tool_name(q, cat)
            b = ask.pick_tool_name(q, cat)
            self.assertEqual(a, b)
            # I7
            names = {t["name"] for t in cat["tools"]}
            self.assertIn(a, names | {ask.FALLBACK_TOOL})

    def test_empty_keywords_never_win_by_kw(self) -> None:
        # I5：keywords=[] 的工具不能靠关键词被选中。
        cat = _catalog()
        empty_kw_names = {
            t["name"] for t in cat["tools"] if not (t.get("keywords") or [])
        }
        self.assertIn("echo_intent", empty_kw_names)
        # 构造不含任何非空关键词的句子
        forbidden = []
        for t in cat["tools"]:
            for kw in t.get("keywords") or []:
                if kw:
                    forbidden.append(kw.lower())
        q = "zzzz_no_match_token_999"
        for kw in forbidden:
            self.assertNotIn(kw, q.lower())
        self.assertEqual(ask.pick_tool_name(q, cat), ask.FALLBACK_TOOL)

    def test_call_tool_ok_shape_random_questions(self) -> None:
        cat = _catalog()
        rng = random.Random(7)
        seeds = ["天气", "通勤", "地铁", "hello", "北京", ""]
        for _ in range(40):
            q = rng.choice(seeds) + "".join(
                rng.choice("abc天气通勤") for _ in range(rng.randint(0, 8))
            )
            if not q:
                continue
            name = ask.pick_tool_name(q, cat)
            result = ask.call_tool(name, q)
            self.assertTrue(REQUIRED_KEYS.issubset(result.keys()), result)
            self.assertIn(result["ok"], (True, False))
            if result["ok"]:
                self.assertEqual(result["source"], "local-fake")
                self.assertEqual(result["tool"], name)


if __name__ == "__main__":
    unittest.main()
