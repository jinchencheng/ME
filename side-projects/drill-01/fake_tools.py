# -*- coding: utf-8 -*-
# 本文件：三个「假工具」函数，假装是 agent 调到的真实 API。
# 为什么单独成文件：真实项目里工具实现会越来越多；
# 一开始就分文件，后面加 lookup_xxx 时不用把 ask.py 撑爆。
#
# 不变量（Invariants）——见 tests/；改这里必须先改测试：
#   I1: 每个工具返回 dict，且含 tool / ok / source / ts_utc
#   I2: ok 为 True 时，source 恒为 "local-fake"（本 drill 无外网）
#   I3: TOOL_IMPLS 的键集合 == tools.json 里全部 name（由测试对账）

from datetime import datetime, timezone
from typing import Any


def _utc_now_iso() -> str:
    # 单一时间戳实现：删掉三处重复，避免格式漂移。
    return datetime.now(timezone.utc).isoformat()


def _envelope(tool: str, **payload: Any) -> dict[str, Any]:
    # 共享结果外壳：保证 I1/I2；工具特有字段走 **payload。
    return {
        "tool": tool,
        "ok": True,
        "source": "local-fake",
        "ts_utc": _utc_now_iso(),
        **payload,
    }


def lookup_city_weather(city: str = "北京") -> dict[str, Any]:
    # 名字与 tools.json 的 name 对齐；默认城市保证演示可跑。
    fake_table = {
        "北京": {"condition": "晴间多云", "celsius": 6},
        "上海": {"condition": "小雨", "celsius": 12},
        "深圳": {"condition": "多云", "celsius": 22},
    }
    weather = fake_table.get(
        city,
        {"condition": "未知（本地假数据未收录该城市）", "celsius": None},
    )
    return _envelope("lookup_city_weather", city=city, weather=weather)


def lookup_office_tip(topic: str = "通勤") -> dict[str, Any]:
    tips = {
        "通勤": "早高峰尽量错开 8:00–9:00；地铁 13 号线西二旗段尤其挤。",
        "地铁": "换乘预留 8–12 分钟；高峰别卡末班心理预期。",
        "办公室": "第一次上门先确认访客码与前台登记材料。",
        "海淀": "中关村 / 上地一带午饭窗口短，11:30 前出门更稳。",
        "中关村": "访客车位紧张，优先地铁或网约到楼下。",
    }
    tip = tips.get(topic, "先把问题拆成：地点 / 时间 / 约束，再查本地工具。")
    return _envelope("lookup_office_tip", topic=topic, tip=tip)


def echo_intent(text: str) -> dict[str, Any]:
    # 兜底：没命中专用工具时仍走完整流水线（真实 agent 也需要 fallback）。
    return _envelope(
        "echo_intent",
        heard=text,
        note="未匹配到专用工具，已走兜底回显（教学用）。",
    )


# 名字 → 可调用对象。新增工具：函数 + 本表一行 + tools.json 一条。
TOOL_IMPLS = {
    "lookup_city_weather": lookup_city_weather,
    "lookup_office_tip": lookup_office_tip,
    "echo_intent": echo_intent,
}
