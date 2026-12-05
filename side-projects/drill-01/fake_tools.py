# -*- coding: utf-8 -*-
# 本文件：三个「假工具」函数，假装是 agent 调到的真实 API。
# 为什么单独成文件：真实项目里工具实现会越来越多；
# 一开始就分文件，后面加 lookup_xxx 时不用把 ask.py 撑爆。

# datetime 用来给结果打时间戳，方便对照「这次调用发生在何时」。
from datetime import datetime, timezone

# 返回类型注解：dict[str, object] 表示「键是字符串、值类型混杂的字典」。
# 为什么写注解：Day1–2 先混个眼熟；以后读 LangChain / SDK 文档时不会陌生。
from typing import Any


def lookup_city_weather(city: str = "北京") -> dict[str, Any]:
    # 函数定义：名字与 tools.json 里的 name 对齐，方便路由。
    # 为什么用默认参数 city="北京"：用户没说城市时仍能给出可演示结果。

    # 教学用假天气表：键是城市，值是另一份字典（状态 + 摄氏度）。
    # 为什么不用真实天气 API：Day1–2 目标是跑通「调用工具」形状，不是接外网。
    fake_table = {
        "北京": {"condition": "晴间多云", "celsius": 6},
        "上海": {"condition": "小雨", "celsius": 12},
        "深圳": {"condition": "多云", "celsius": 22},
    }

    # .get(键, 默认值)：找不到城市时给一条「未知城市」提示，避免 KeyError 炸掉程序。
    # 为什么要防炸掉：CLI 演示时崩溃会吓到 0 基础；先返回结构化错误更友好。
    weather = fake_table.get(
        city,
        {"condition": "未知（本地假数据未收录该城市）", "celsius": None},
    )

    # 组装结构化结果：以后接真 LLM 时，模型也是吃这种 JSON 形状。
    return {
        "tool": "lookup_city_weather",  # 标明是谁产出的，方便日志与调试
        "ok": True,  # 布尔成功标志：企业 agent 常靠它决定是否重试
        "city": city,  # 回显入参，避免「调了但不知道调了啥」
        "weather": weather,  # 嵌套字典：练习读多层结构
        "source": "local-fake",  # 标明数据来源，防止误当成真天气
        "ts_utc": datetime.now(timezone.utc).isoformat(),  # UTC 时间戳，统一时区习惯
    }


def lookup_office_tip(topic: str = "通勤") -> dict[str, Any]:
    # 第二个工具：返回海淀办公小贴士，对应手册里「北京海淀 / GTM」生活语境。

    # 假贴士库：topic 关键词 → 一句短建议。
    tips = {
        "通勤": "早高峰尽量错开 8:00–9:00；地铁 13 号线西二旗段尤其挤。",
        "地铁": "换乘预留 8–12 分钟；高峰别卡末班心理预期。",
        "办公室": "第一次上门先确认访客码与前台登记材料。",
        "海淀": "中关村 / 上地一带午饭窗口短，11:30 前出门更稳。",
        "中关村": "访客车位紧张，优先地铁或网约到楼下。",
    }

    # 若 topic 不在表里，用「通用」兜底句，而不是抛异常。
    tip = tips.get(topic, "先把问题拆成：地点 / 时间 / 约束，再查本地工具。")

    return {
        "tool": "lookup_office_tip",
        "ok": True,
        "topic": topic,
        "tip": tip,
        "source": "local-fake",
        "ts_utc": datetime.now(timezone.utc).isoformat(),
    }


def echo_intent(text: str) -> dict[str, Any]:
    # 兜底工具：什么关键词都没命中时，至少把「听懂了什么」打印出来。
    # 为什么需要兜底：真实 agent 也会有 fallback；没有它，流水线会在「选不到工具」处沉默。

    return {
        "tool": "echo_intent",
        "ok": True,
        "heard": text,  # 原样回显用户问题
        "note": "未匹配到专用工具，已走兜底回显（教学用）。",
        "source": "local-fake",
        "ts_utc": datetime.now(timezone.utc).isoformat(),
    }


# 名字 → 可调用对象 的映射表。
# 为什么用字典而不是一长串 if/elif：新增工具时只加一行，符合「园丁」可扩展习惯。
TOOL_IMPLS = {
    "lookup_city_weather": lookup_city_weather,
    "lookup_office_tip": lookup_office_tip,
    "echo_intent": echo_intent,
}
