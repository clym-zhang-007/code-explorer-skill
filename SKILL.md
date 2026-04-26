---
name: code-explorer
description: >-
  生成交互式代码学习 HTML 页面。适用于任意语言/框架的单文件，
  通过 LLM 理解分析 + 模板渲染，输出可点击、可导航的代码学习页面。
---

# code-explorer

将单代码文件生成为交互式学习页面：顶层流程图 + 可点击节点 + 真实代码 + 解读。

## 触发条件

用户希望用高层视角学习代码、overview代码、分析理解代码、点击流程图节点查看代码细节、或将代码文件生成为可导航的 HTML 页面时，执行此 skill。

## 工作流程

### 阶段 1：LLM 分析

读取目标代码文件全文，理解结构、控制流、数据模型和调用关系，生成 codeData JSON。

规则：
- 根据 import 列表识别技术栈，写入 `frameworks`
- 3-5 个核心节点生成完整 `explanation`、`learning`、`paradigm`
- 非核心节点标记 `ignore`
- `mentalModel` 用比喻解释系统运作
- `readingPath` 给出从数据模型/架构开始的阅读顺序，不从第一行开始

<!-- 可选辅助：对 Python 文件可用 `python ~/.claude/skills/code-explorer/scripts/extract_ast.py <文件路径>` 快速获取结构索引（函数名、行号），辅助定位关键代码。 -->

### 阶段 2：渲染输出

执行 `python ~/.claude/skills/code-explorer/scripts/render.py --target <文件路径> --data '<codeData JSON>'`，输出同目录同名 `.html`。

**注意：只需一次 Bash 调用即可完成渲染。将 codeData JSON 字符串直接作为 `--data` 参数传入，无需写入中间文件。在分析阶段（阶段 1）完成后，直接在同一个响应中调用 render.py 即可。**

## codeData 结构

```
{
  file: { name, path, title, role, frameworks[], line_count, function_count, class_count },
  defaultNode: "默认选中节点ID",
  nodes: { id: { id, name, type, paradigm, role, input, output, position, code, explanation, learning, short, prompt?, ignore?, sourceLine?, sourceEnd?, sourceFile? } },
  flow: [ "nodeId" | {type:"arrow"} | {type:"branch", paths:[{label, nodes[]}]} ],
  overview: { what, function, type, entry, advice },
  mentalModel: { metaphor, concepts:[{title,text}], dataFlow },
  readingPath: [{ node, label, why }],
  tasks: [{ node, title, desc }],
  stateData: { summary, items:[{ name, stores, importance, depends:[] }] }
}
```

## 节点分类

| Type | 判定依据 |
|---|---|
| Entry | 入口函数、main、`__main__` 下调用、顶层导出 |
| Core | 核心业务逻辑、工作流节点、路由判断 |
| Utility | 工具函数、查询函数、模拟数据 |
| External | 外部框架调用点（compile、invoke 等） |
| Prompt | LLM 提示词模板、配置常量 |
| State | TypedDict、BaseModel、Class、Interface、struct |
| Glue | env 加载、兼容补丁、warnings 过滤、动态导入 |

## 代码片段提取规则

每个节点的 `code` 字段必须是**精简后的核心逻辑**，从输入到输出保持完整实现链路，不是完整函数复制粘贴。

**必须保留（从输入到输出的完整逻辑链）**：
- 函数签名（含参数和返回类型）
- 输入数据的读取/解析
- 核心控制流（if/else 分支、循环、条件判断）
- 关键数据转换和框架调用链
- 路由决策逻辑
- 最终 return / yield 输出
- 数据模型定义的核心字段

**必须剥离（不影响逻辑理解的代码）**：
- debug print / console.log
- 异常包装的 try/except 外壳（保留内部核心逻辑即可）
- env 加载 / 路径计算
- CLI 交互（input/argparse）
- 兼容补丁（hasattr 检查、版本判断）
<!-- - 重复的状态更新样板代码（保留一次即可） -->

**必须加注释**：
每个代码片段中，关键行用行内注释标注其作用，格式为 `# 注释内容`：

```python
def assess_query(state: WealthAdvisorState) -> WealthAdvisorState:  # 节点函数定义
    prompt = ChatPromptTemplate.from_template(ASSESSMENT_PROMPT)    # 加载分类提示词
    chain = prompt | llm | JsonOutputParser()                       # 构建 LLM 链
    result = chain.invoke({"user_query": state["user_query"]})      # 执行，获取分类结果
    processing_mode = result.get("processing_mode", "reactive")     # 提取处理模式，默认 reactive
    query_type = result.get("query_type", "emergency")              # 提取查询类型，默认 emergency
    return {**state, "query_type": query_type, "processing_mode": processing_mode}  # 更新 state 并返回
```

注释要求：
- 一行代码一行注释，对齐排列
- 只解释"这行在做什么"，不解释"这行是怎么工作的"
- 用中文，简洁，不超过 25 个字

## Prompt 节点额外规则

对于 `type === "Prompt"` 的节点，除了通用规则外，还需：

- `prompt` 字段：填写**完整的提示词原文**（字符串），不要截断或摘要
- `sourceLine` 字段：提示词在源代码中的起始行号（整数）
- `sourceEnd` 字段：提示词在源代码中的结束行号（整数，可选）
- `sourceFile` 字段：源文件名（可选，默认同当前文件）

这些信息会显示在左侧列表中（如 `📍 xxx.py:146-164`），方便用户快速定位到代码中查看。

## 常用任务（tasks）

至少 5 个，覆盖以下典型学习目标，根据文件实际情况挑选和扩展：

| 任务类型 | 示例标题 | 适用场景 |
|---|---|---|
| 入口定位 | "我想看入口在哪里" | 所有文件 |
| 架构装配 | "我想看工作流怎么装配的" | 有图/状态机/框架装配 |
| 路由决策 | "我想看路由怎么决定的" | 有条件分支/路由判断 |
| 工具调用 | "我想看工具调用怎么写" | 有外部工具/MCP/函数调用 |
| LLM 调用链 | "我想看 LLM 调用链怎么写" | 有 prompt/chain/invoke |
| 状态流转 | "我想看状态怎么流转的" | 有 state/上下文传递 |
| 数据模型 | "我想看数据结构定义" | 有 TypedDict/BaseModel/Class |
| 集成接入 | "我想看 LangSmith/Tracing 怎么接入" | 有追踪/评估集成 |
| 最终输出 | "我想看最终回答在哪里生成" | 有响应生成/输出组装 |
| 错误处理 | "我想看异常怎么处理" | 有 try/except/fallback |
| 配置加载 | "我想看配置从哪里加载" | 有 env/config/settings |
| 数据转换 | "我想看数据怎么被转换" | 有 map/filter/reduce/pipeline |

每个任务必须绑定一个节点（`node`），点击后跳转到该节点的代码详情。

## 压缩规则

收录：入口、装配、路由、核心处理、关键数据模型、关键 prompt、tracing/评估接入。
忽略：普通 import、异常包装、CLI 交互、debug print、兼容补丁。

## 生成后回复

输出文件路径 + 包含视图 + 建议从哪个 tab 开始。保持一行。
