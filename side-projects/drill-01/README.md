# drill-01 — Day1–2 实战：问一句 → 本地工具 JSON → 结构化打印

面向 0 基础。不接真实 LLM：用关键词路由 + 假工具函数，先摸清企业 AI agent 的「调工具」形状。

对应学习手册：`docs/learning-handbook-app-sop.md` 第 2.4 节 D1–D2（形状预演 D7）。

## 目录

```text
drill-01/
  ask.py            # CLI 入口（几乎每行有中文注释）
  fake_tools.py     # 假工具实现
  data/tools.json   # 本地工具目录
  requirements.txt  # Day1–2 无第三方依赖
  README.md         # 本说明
```

## 怎么跑

在仓库根或本目录均可；推荐在本目录操作：

```bash
cd side-projects/drill-01
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python ask.py -q "北京今天天气怎么样？" --show-catalog
```

交互模式（不传 `-q`）：

```bash
python ask.py
```

## 你会看见什么

1. （可选）工具目录摘要  
2. 用户问题回显  
3. 路由到的工具名  
4. JSON 结构化结果（含 `ok` / `source` / `ts_utc`）

## 下一刀

见 Project 讲解文档 `docs/coding-drill-01.md`（Agent Store）。
