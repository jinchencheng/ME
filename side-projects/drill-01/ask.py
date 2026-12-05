# -*- coding: utf-8 -*-
# 入口：问一句 → 读本地 JSON 工具目录 → 假路由选工具 → 结构化打印。
# 对应手册：D1 环境可跑 + D2 函数/控制流；形状预演 D7。
#
# 不变量（Invariants）——见 tests/：
#   I4: pick_tool_name 对同一 (question, catalog) 确定性（幂等）
#   I5: 空 keywords 的工具永不被关键词路径选中（只能作兜底名）
#   I6: 空问题被 main 拒绝，退出码非 0
#   I7: 路由名要么在 catalog.tools[*].name，要么是显式兜底 "echo_intent"

import argparse
import json
import sys
from pathlib import Path

from fake_tools import TOOL_IMPLS

HERE = Path(__file__).resolve().parent
TOOLS_PATH = HERE / "data" / "tools.json"

# 从问句抠结构化参数的候选表（教学用；生产里应由 schema / 模型填槽）。
CITY_CANDIDATES = ("北京", "上海", "深圳")
TOPIC_CANDIDATES = ("通勤", "地铁", "办公室", "海淀", "中关村")
FALLBACK_TOOL = "echo_intent"


def load_tools_catalog(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"找不到工具目录文件：{path}")
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if "tools" not in data or not isinstance(data["tools"], list):
        raise ValueError("tools.json 格式不对：需要顶层键 tools，且值为列表")
    return data


def pick_tool_name(question: str, catalog: dict) -> str:
    # 关键词路由假装 LLM 选工具；先到先得，保持可预测（I4）。
    q = question.lower()
    for tool in catalog["tools"]:
        for kw in tool.get("keywords") or []:
            if not kw:
                continue
            if kw.lower() in q:
                return tool["name"]
    return FALLBACK_TOOL


def _first_match(question: str, candidates: tuple[str, ...], default: str) -> str:
    for cand in candidates:
        if cand in question:
            return cand
    return default


def call_tool(tool_name: str, question: str) -> dict:
    impl = TOOL_IMPLS.get(tool_name)
    if impl is None:
        return {
            "tool": tool_name,
            "ok": False,
            "error": "本地没有该工具的实现函数",
        }

    if tool_name == "lookup_city_weather":
        return impl(city=_first_match(question, CITY_CANDIDATES, "北京"))
    if tool_name == "lookup_office_tip":
        return impl(topic=_first_match(question, TOPIC_CANDIDATES, "通勤"))
    return impl(text=question)


def print_structured(result: dict) -> None:
    print("=== 工具结构化结果 ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="drill-01：问一句 → 读本地工具 JSON → 假 agent 调工具 → 打印结构化结果",
    )
    parser.add_argument("-q", "--question", help="直接传入问题；若不传则进入交互输入")
    parser.add_argument(
        "--show-catalog",
        action="store_true",
        help="先打印 tools.json 摘要再答题",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        catalog = load_tools_catalog(TOOLS_PATH)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"[错误] 读取工具目录失败：{exc}", file=sys.stderr)
        return 1

    if args.show_catalog:
        print("=== 本地工具目录（摘要） ===")
        print(f"version: {catalog.get('version')}")
        print(f"description: {catalog.get('description')}")
        for tool in catalog["tools"]:
            print(f"- {tool['name']}: {tool.get('summary', '')}")
        print()

    # None = 未传 -q（进交互）；"" = 显式空串（应直接拒绝，见 I6）。
    if args.question is None:
        question = input("请输入你的问题：").strip()
    else:
        question = args.question.strip()

    if not question:
        print("[错误] 问题不能为空", file=sys.stderr)
        return 2

    print(f"用户问题：{question}")
    tool_name = pick_tool_name(question, catalog)
    print(f"路由到工具：{tool_name}")
    print_structured(call_tool(tool_name, question))
    return 0


if __name__ == "__main__":
    sys.exit(main())
