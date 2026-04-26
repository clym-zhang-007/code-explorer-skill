#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
code-explorer HTML 渲染脚本

职责：将 codeData JSON 注入 template.html 模板，输出最终 HTML 文件。
用法：
    python render.py --target <目标代码文件路径> --data '<codeData JSON>'
    python render.py --target <目标代码文件路径> --data-file <codeData JSON 文件路径>
"""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="将 codeData JSON 渲染为交互式代码学习 HTML 页面")
    parser.add_argument("--target", required=True, help="目标代码文件路径（用于确定输出路径）")
    data_group = parser.add_mutually_exclusive_group(required=True)
    data_group.add_argument("--data", help="codeData JSON 字符串")
    data_group.add_argument("--data-file", help="codeData JSON 文件路径")
    args = parser.parse_args()

    # 解析 codeData
    if args.data:
        code_data = json.loads(args.data)
    else:
        with open(args.data_file, "r", encoding="utf-8") as f:
            code_data = json.load(f)

    # 确定输出路径：与目标文件同目录，同名但扩展名为 .html
    target = Path(args.target).resolve()
    output = target.with_suffix(".html")

    # 读取模板（脚本在 scripts/，模板在 ../templates/）
    skill_dir = Path(__file__).resolve().parent.parent
    template_path = skill_dir / "templates" / "template.html"
    if not template_path.exists():
        print(f"[ERROR] 模板文件不存在: {template_path}", file=sys.stderr)
        sys.exit(1)

    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()

    # 替换占位符
    page_title = code_data.get("file", {}).get("title", code_data.get("file", {}).get("name", "Code Explorer"))
    code_data_json_str = json.dumps(code_data, ensure_ascii=False)

    html = html.replace("__PAGE_TITLE__", page_title)
    html = html.replace("__CODE_DATA_JSON__", code_data_json_str)

    # 写入输出
    with open(output, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"[OK] 已生成: {output}")


if __name__ == "__main__":
    main()
