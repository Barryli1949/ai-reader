from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class AISettings:
    base_url: str
    api_key: str
    model: str
    reasoning_effort: str = ""
    enable_thinking: bool = False
    custom_prompt: str = ""


class AIClient:
    def __init__(self, settings: AISettings) -> None:
        self.settings = settings

    @property
    def chat_url(self) -> str:
        base = self.settings.base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return f"{base}/chat/completions"

    def should_enable_thinking(self) -> bool:
        marker = f"{self.settings.base_url} {self.settings.model}".lower()
        return self.settings.enable_thinking or "deepseek" in marker

    async def chat(self, system: str, user: str, temperature: float = 0.2) -> str:
        headers = {
            "Authorization": f"Bearer {self.settings.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self.settings.model,
            "temperature": temperature,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        effort = self.settings.reasoning_effort.strip()
        if self.should_enable_thinking():
            payload["thinking"] = {"type": "enabled"}
            payload["reasoning_effort"] = effort or "high"
        elif effort:
            payload["reasoning_effort"] = effort
        timeout = httpx.Timeout(120.0, connect=20.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(self.chat_url, headers=headers, json=payload)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                body = exc.response.text[:1000]
                raise RuntimeError(f"AI API 请求失败：HTTP {exc.response.status_code} {body}") from exc
            data = response.json()
        message = data["choices"][0]["message"]
        content = message.get("content") or message.get("reasoning_content") or ""
        return str(content).strip()


def parse_json_object(text: str) -> dict[str, Any]:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in model response.")
    return json.loads(text[start : end + 1])


SYSTEM_ZH = """你是严谨的中文读书助手。你只根据用户提供的文本总结，不编造书中没有的事实、案例、数据或页码。输出要结构清晰、适合快速读懂一本书。"""


def append_custom_prompt(prompt: str, custom_prompt: str = "") -> str:
    custom = custom_prompt.strip()
    if not custom:
        return prompt
    return f"""{prompt.rstrip()}

用户追加要求：
{custom}
"""


def chapter_prompt(title: str, text: str, custom_prompt: str = "") -> str:
    prompt = f"""请基于下面这一段书籍内容，写一份中文深度章节笔记。

章节标题：{title}

要求：
- 一句话主旨
- 核心思想
- 关键概念
- 书中案例或例子，如文本中没有就写“本段未提供明确案例”
- 现实应用方法
- 常见误解
- 与全书主题的关系
- 不要大段复制原文

文本：
{text[:18000]}
"""
    return append_custom_prompt(prompt, custom_prompt)


def part_prompt(title: str, notes: str, custom_prompt: str = "") -> str:
    prompt = f"""请把下面章节笔记合并成一个模块总结。

模块：{title}

要求：
- 这个模块解决什么问题
- 各章节如何递进
- 关键概念关系
- 最值得实践的动作
- 读者容易误解的地方

章节笔记：
{notes[:22000]}
"""
    return append_custom_prompt(prompt, custom_prompt)


def digest_prompt(book_title: str, notes: str, custom_prompt: str = "") -> str:
    prompt = f"""请写一份《{book_title}》高效率速读稿，目标是让读者快速读懂并能实践。

结构：
# 高效率读懂《{book_title}》
## 5 分钟读懂
## 30 分钟速读
## 核心概念卡片
## 章节路线
## 实践清单

要求：
- 不要写成几百字浅摘要
- 要综合全书结构
- 语言清楚，适合浏览器阅读
- 不要编造未提供的事实

材料：
{notes[:30000]}
"""
    return append_custom_prompt(prompt, custom_prompt)


def mindmap_prompt(book_title: str, notes: str, custom_prompt: str = "") -> str:
    prompt = f"""请为《{book_title}》生成一个详细思维导图 JSON。

只输出 JSON，不要 Markdown。
格式：
{{
  "title": "书名",
  "subtitle": "一句核心主题",
  "branches": [
    {{
      "side": "left",
      "title": "一、一级分支",
      "summary": "一句概括",
      "items": [
        {{"title": "二级节点", "description": "一句解释"}}
      ]
    }}
  ]
}}

要求：
- 4 个一级分支，左右各 2 个
- 每个一级分支 4-6 个二级节点
- 内容来自材料，不编造
- 节点短而有信息量

材料：
{notes[:26000]}
"""
    return append_custom_prompt(prompt, custom_prompt)
