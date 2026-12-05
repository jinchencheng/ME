# -*- coding: utf-8 -*-
# 入口脚本：问一句 → 读本地 JSON 工具目录 → 假路由选工具 → 结构化打印。
# 对应手册：D1 环境可跑 + D2 函数/控制流；形状上预演 D7「问一句→调工具→打印」。

# argparse：解析命令行参数（例如 --question），避免演示时卡在交互输入。
import argparse

# json：把 tools.json 读成 Python 字典/列表；agent 世界到处都是 JSON。
import json

# sys：出错时用非零退出码，方便以后接脚本/CI 判断成败。
import sys

# Path：用面向对象方式拼路径，比字符串拼接少踩「斜杠写错」坑。
from pathlib import Path

# 从同目录导入假工具实现与名字映射表。
# 为什么相对导入写 from fake_tools：本 drill 当作脚本目录直接跑，不先做成包装包。
from fake_tools import TOOL_IMPLS


# 本文件所在目录的绝对路径。
# 为什么用 Path(__file__).resolve().parent：无论你从哪 cd 进来，数据文件定位都稳。
HERE = Path(__file__).resolve().parent

# 工具目录 JSON 的固定相对位置：data/tools.json。
# 为什么写死相对 HERE：教学 demo 要「打开就能指到文件」，别依赖当前工作目录。
TOOLS_PATH = HERE / "data" / "tools.json"


def load_tools_catalog(path: Path) -> dict:
    # 读本地 JSON：练习文件 I/O + 异常（提前摸 D3 肌肉，但仍保持 Day1–2 体量）。

    # 先检查文件是否存在；不存在就给出人话错误，而不是难读的堆栈第一眼。
    if not path.exists():
        # 主动 raise：把「缺文件」变成明确异常，外层可以统一捕获。
        raise FileNotFoundError(f"找不到工具目录文件：{path}")

    # with open(...) as f：用完自动关文件，避免句柄泄漏（好习惯从第一天养成）。
    # encoding="utf-8"：中文 JSON 必须声明编码，否则在部分环境会乱码或报错。
    with path.open("r", encoding="utf-8") as f:
        # json.load：从文件对象解析；相对 json.loads（吃字符串）更贴「读文件」场景。
        data = json.load(f)

    # 粗校验：顶层必须有 tools 列表，否则后面 for 循环会很难懂地失败。
    if "tools" not in data or not isinstance(data["tools"], list):
        raise ValueError("tools.json 格式不对：需要顶层键 tools，且值为列表")

    # 校验通过就返回整份字典，调用方还能读 version / description。
    return data


def pick_tool_name(question: str, catalog: dict) -> str:
    # 极简「路由」：用关键词匹配假装 LLM 选工具。
    # 为什么不用真模型：Day1–2 先看清流水线形状；真 LLM 放到 D6。

    # 统一小写，降低「天气」vs「Weather」漏匹配概率（中文不受影响，英文更稳）。
    q = question.lower()

    # 遍历工具列表：每项是一个 dict（name / keywords / ...）。
    for tool in catalog["tools"]:
        # 取出关键词列表；.get 防止某条工具漏写 keywords 时 KeyError。
        keywords = tool.get("keywords") or []

        # 任一关键词出现在问题里，就选这个工具。
        for kw in keywords:
            # 空关键词跳过：echo_intent 的 keywords 是 []，不应误伤。
            if not kw:
                continue
            # 子串匹配：足够做教学 demo；生产里会用向量检索或模型 function calling。
            if kw.lower() in q:
                # 命中立刻返回工具名；先到先得，保持规则可预测。
                return tool["name"]

    # 谁都没命中 → 走兜底工具名。
    return "echo_intent"


def call_tool(tool_name: str, question: str) -> dict:
    # 根据工具名找到函数并调用；模拟 agent 的「tool call」。

    # 从映射表取实现；找不到就返回结构化失败，而不是让程序裸崩。
    impl = TOOL_IMPLS.get(tool_name)
    if impl is None:
        return {
            "tool": tool_name,
            "ok": False,
            "error": "本地没有该工具的实现函数",
        }

    # 按工具名准备不同入参：这里用最朴素的 if/elif，方便 0 基础跟读。
    if tool_name == "lookup_city_weather":
        # 非堂教学：从问句里抠一个已知城市；抠不到就用默认「北京」。
        city = "北京"
        for cand in ("北京", "上海", "深圳"):
            if cand in question:
                city = cand
                break
        # **不**把整句塞进 weather API：真实工具也要结构化参数，而不是散文。
        return impl(city=city)

    if tool_name == "lookup_office_tip":
        # 同样：从问句猜 topic；猜不到用默认「通勤」。
        topic = "通勤"
        for cand in ("通勤", "地铁", "办公室", "海淀", "中关村"):
            if cand in question:
                topic = cand
                break
        return impl(topic=topic)

    # echo_intent 或其他：把原问题当 text。
    return impl(text=question)


def print_structured(result: dict) -> None:
    # 把结果漂亮打印到终端：ensure_ascii=False 让中文直接可读。
    # indent=2：多层字典缩进，方便人眼扫「结构化」长什么样。
    text = json.dumps(result, ensure_ascii=False, indent=2)
    # 前面加标签，演示时一眼看到「这是工具结果区」。
    print("=== 工具结构化结果 ===")
    print(text)


def build_parser() -> argparse.ArgumentParser:
    # 组装命令行解析器：支持 --question，也支持位置参数。
    parser = argparse.ArgumentParser(
        description="drill-01：问一句 → 读本地工具 JSON → 假 agent 调工具 → 打印结构化结果",
    )
    # -q/--question：非交互场景（脚本、CI、agent 跑通）必用。
    parser.add_argument(
        "-q",
        "--question",
        help="直接传入问题；若不传则进入交互输入",
    )
    # --show-catalog：可选把工具目录也打出来，帮助理解「agent 看见什么」。
    parser.add_argument(
        "--show-catalog",
        action="store_true",
        help="先打印 tools.json 摘要再答题",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    # 主流程：解析参数 → 读目录 → 选工具 → 调用 → 打印。
    # 返回 int 退出码：0 成功，非 0 失败（Unix 惯例）。

    # 解析命令行；argv=None 时 argparse 自动读 sys.argv。
    args = build_parser().parse_args(argv)

    # 尝试加载工具目录；失败就打印人话并返回 1。
    try:
        catalog = load_tools_catalog(TOOLS_PATH)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        # 捕获「文件/格式」类错误：Day2 重点就是能读懂异常类型。
        print(f"[错误] 读取工具目录失败：{exc}", file=sys.stderr)
        return 1

    # 可选：展示目录，强化「工具是数据，不是写死在模型脑子里」。
    if args.show_catalog:
        print("=== 本地工具目录（摘要） ===")
        print(f"version: {catalog.get('version')}")
        print(f"description: {catalog.get('description')}")
        for tool in catalog["tools"]:
            # 每行一个工具：名字 + 简介，控制输出噪音。
            print(f"- {tool['name']}: {tool.get('summary', '')}")
        print()

    # 取得用户问题：优先命令行，否则 input() 交互。
    question = args.question
    if not question:
        # strip()：去掉首尾空白，避免用户多按空格导致匹配失败。
        question = input("请输入你的问题：").strip()

    # 空问题直接拒绝：确定性闸（手册里的 System 0 直觉：硬规则先拦）。
    if not question:
        print("[错误] 问题不能为空", file=sys.stderr)
        return 2

    # 回显问题：演示录屏时观众知道输入是什么。
    print(f"用户问题：{question}")

    # 假路由选工具名。
    tool_name = pick_tool_name(question, catalog)
    print(f"路由到工具：{tool_name}")

    # 真正「调用」假工具。
    result = call_tool(tool_name, question)

    # 结构化打印。
    print_structured(result)

    # 一切顺利。
    return 0


# Python 入口惯例：只有「直接运行本文件」时才执行 main。
# 为什么：以后若被 pytest / 其他模块 import，不会在 import 时就跑 CLI。
if __name__ == "__main__":
    # sys.exit(...)：把 main 的返回值变成进程退出码。
    sys.exit(main())
