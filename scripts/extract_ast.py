#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
提取 Python 文件的 AST 结构信息，输出 JSON。
用法：python extract_ast.py <文件路径>
"""

import ast
import json
import sys
from pathlib import Path


def extract(filepath: str) -> dict:
    with open(filepath, encoding="utf-8") as f:
        source = f.read()
    tree = ast.parse(source)
    lines = source.splitlines()

    info = {
        "functions": [],
        "classes": [],
        "imports": [],
        "constants": [],
        "line_count": len(lines),
    }

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            args = [a.arg for a in node.args.args]
            decorators = []
            for d in node.decorator_list:
                if hasattr(d, "attr"):
                    decorators.append(d.attr)
                elif hasattr(d, "id"):
                    decorators.append(d.id)
            info["functions"].append({
                "name": node.name,
                "line_start": node.lineno,
                "line_end": getattr(node, "end_lineno", node.lineno),
                "args": args,
                "decorators": decorators,
            })
        elif isinstance(node, ast.ClassDef):
            bases = []
            for b in node.bases:
                if hasattr(b, "attr"):
                    bases.append(b.attr)
                elif hasattr(b, "id"):
                    bases.append(b.id)
            info["classes"].append({
                "name": node.name,
                "line_start": node.lineno,
                "line_end": getattr(node, "end_lineno", node.lineno),
                "bases": bases,
            })
        elif isinstance(node, ast.Import):
            for alias in node.names:
                info["imports"].append({"module": alias.name, "alias": alias.asname})
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for alias in node.names:
                info["imports"].append({"module": mod + "." + alias.name, "alias": alias.asname})
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.isupper():
                    info["constants"].append({"name": target.id, "line": node.lineno})

    return info


def main():
    if len(sys.argv) < 2:
        print("用法: python extract_ast.py <文件路径>", file=sys.stderr)
        sys.exit(1)
    result = extract(sys.argv[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
