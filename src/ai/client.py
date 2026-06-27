"""LLM API 封装 —— 统一的 AI 调用接口。

支持多提供商切换（Anthropic Claude / OpenAI），
内置重试机制、Token 计数和结构化输出。
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Optional

import tiktoken


@dataclass
class AIConfig:
    """AI 调用配置"""
    provider: str = "anthropic"          # anthropic | openai | deepseek
    model: str = "claude-sonnet-4-6"
    max_tokens: int = 8192  # DeepSeek 实际上限 ~8K
    temperature: float = 0.3            # 结构化输出建议低温
    max_retries: int = 3
    retry_delay: float = 2.0
    api_key: Optional[str] = None       # 从环境变量读取
    api_base: Optional[str] = None      # 自定义 API 地址（DeepSeek 等）


@dataclass
class AIResponse:
    """AI 调用响应"""
    content: str
    model: str
    usage: dict[str, int]              # {"input": ..., "output": ..., "total": ...}
    latency_ms: float
    parsed_json: Optional[Any] = None  # 如果 content 是 JSON，自动解析


def count_tokens(text: str, model: str = "claude-sonnet-4-6") -> int:
    """估算文本的 token 数。

    使用 tiktoken 的 cl100k_base 编码（Claude/GPT 通用）。
    注意：这是近似值，实际 token 数以 API 返回为准。
    """
    try:
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        # 降级：按字符数估算（中文约 1.5 字符 = 1 token）
        chinese_chars = sum(1 for c in text if '一' <= c <= '鿿')
        other_chars = len(text) - chinese_chars
        return int(chinese_chars / 1.5 + other_chars / 4)


def split_text_by_tokens(
    text: str,
    max_tokens: int,
    overlap_tokens: int = 500,
) -> list[str]:
    """将超长文本按 token 上限分段，保留上下文重叠。

    Args:
        text: 待分段文本
        max_tokens: 每段最大 token 数
        overlap_tokens: 段间重叠 token 数
    """
    paragraphs = text.split('\n\n')
    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for para in paragraphs:
        para_tokens = count_tokens(para)

        if current_tokens + para_tokens > max_tokens and current:
            chunks.append('\n\n'.join(current))
            # 保留最后 N 个段落作为重叠
            overlap = []
            overlap_tok = 0
            for p in reversed(current):
                pt = count_tokens(p)
                if overlap_tok + pt > overlap_tokens:
                    break
                overlap.insert(0, p)
                overlap_tok += pt
            current = overlap
            current_tokens = overlap_tok

        current.append(para)
        current_tokens += para_tokens

    if current:
        chunks.append('\n\n'.join(current))

    return chunks


class AIClient:
    """AI 调用客户端。

    封装 Anthropic / OpenAI API，提供统一接口。
    """

    def __init__(self, config: AIConfig):
        self.config = config
        self._client = None

    # ============================================================
    # 核心调用方法
    # ============================================================

    async def chat(
        self,
        system_prompt: str,
        user_message: str,
        *,
        json_mode: bool = False,
    ) -> AIResponse:
        """发送对话请求。

        Args:
            system_prompt: 系统提示词
            user_message: 用户消息
            json_mode: 是否要求 JSON 输出（自动解析）
        """
        if json_mode:
            system_prompt += '\n\n请严格输出 JSON 格式，不要包含 markdown 代码块标记。'

        t0 = time.perf_counter()

        for attempt in range(self.config.max_retries):
            try:
                if self.config.provider == "anthropic":
                    result = await self._call_anthropic(system_prompt, user_message)
                elif self.config.provider == "openai":
                    result = await self._call_openai(system_prompt, user_message)
                elif self.config.provider == "deepseek":
                    result = await self._call_deepseek(system_prompt, user_message)
                else:
                    raise ValueError(f"Unsupported provider: {self.config.provider}")

                latency = (time.perf_counter() - t0) * 1000
                response = AIResponse(
                    content=result["content"],
                    model=result["model"],
                    usage=result["usage"],
                    latency_ms=latency,
                )

                # JSON 自动解析
                if json_mode:
                    cleaned = _strip_json_markdown(response.content)
                    try:
                        response.parsed_json = json.loads(cleaned)
                    except json.JSONDecodeError as e:
                        logger = __import__('logging').getLogger(__name__)
                        logger.warning(f"JSON 解析失败 (尝试 {attempt+1}): {e}")

                        # 保存原始输出到调试文件
                        _save_debug_response(response.content)

                        # 尝试修复被截断的 JSON
                        repaired = _repair_truncated_json(response.content)
                        if repaired:
                            try:
                                response.parsed_json = json.loads(repaired)
                                logger.info("JSON 修复成功")
                                return response
                            except json.JSONDecodeError:
                                pass

                        # 最后尝试：提取已有的 beats 数据
                        partial = _extract_partial_json(cleaned)
                        if partial:
                            response.parsed_json = partial
                            logger.warning("部分 JSON 提取成功，丢失的数据将被跳过")
                            return response

                        if attempt == self.config.max_retries - 1:
                            raise
                        continue  # 重试

                return response

            except Exception as e:
                if attempt == self.config.max_retries - 1:
                    raise
                time.sleep(self.config.retry_delay * (2 ** attempt))

        raise RuntimeError("AI call failed after all retries")

    async def _call_anthropic(self, system_prompt: str, user_message: str) -> dict:
        """调用 Anthropic Claude API。"""
        import anthropic

        if not self._client:
            self._client = anthropic.AsyncAnthropic(api_key=self.config.api_key)

        msg = await self._client.messages.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )

        return {
            "content": msg.content[0].text,
            "model": msg.model,
            "usage": {
                "input": msg.usage.input_tokens,
                "output": msg.usage.output_tokens,
                "total": msg.usage.input_tokens + msg.usage.output_tokens,
            },
        }

    async def _call_openai(self, system_prompt: str, user_message: str) -> dict:
        """调用 OpenAI API。"""
        from openai import AsyncOpenAI

        if not self._client:
            self._client = AsyncOpenAI(api_key=self.config.api_key)

        response = await self._client.chat.completions.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )

        return {
            "content": response.choices[0].message.content or "",
            "model": response.model,
            "usage": {
                "input": response.usage.prompt_tokens,
                "output": response.usage.completion_tokens,
                "total": response.usage.total_tokens,
            },
        }

    async def _call_deepseek(self, system_prompt: str, user_message: str) -> dict:
        """调用 DeepSeek API（兼容 OpenAI 格式）。"""
        from openai import AsyncOpenAI
        import os

        if not self._client:
            # 密钥优先级：命令行传入 > DEEPSEEK_API_KEY > OPENAI_API_KEY
            api_key = self.config.api_key or os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError(
                    "未找到 DeepSeek API 密钥。请通过以下任一方式设置：\n"
                    "  1. 命令行: --api-key sk-xxx\n"
                    "  2. 环境变量: $env:DEEPSEEK_API_KEY = \"sk-xxx\"\n"
                )
            base_url = self.config.api_base or "https://api.deepseek.com"
            self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)

        response = await self._client.chat.completions.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )

        return {
            "content": response.choices[0].message.content or "",
            "model": response.model,
            "usage": {
                "input": response.usage.prompt_tokens,
                "output": response.usage.completion_tokens,
                "total": response.usage.total_tokens,
            },
        }


def _strip_json_markdown(content: str) -> str:
    """去除 JSON 周围的 markdown 代码块标记。"""
    content = content.strip()
    if content.startswith("```"):
        # 找到第一个换行
        nl = content.find("\n")
        if nl > 0:
            content = content[nl + 1:]
        if content.endswith("```"):
            content = content[:-3]
    return content.strip()


def _save_debug_response(content: str) -> None:
    """保存 AI 原始输出到调试文件。"""
    import os
    debug_dir = "output/debug"
    os.makedirs(debug_dir, exist_ok=True)
    import time
    ts = int(time.time() * 1000)
    fpath = os.path.join(debug_dir, f"ai_response_{ts}.txt")
    with open(fpath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"\n  [调试] AI 原始输出已保存到 {fpath}")


def _extract_partial_json(content: str) -> dict | None:
    """从残缺 JSON 中尽力提取 beats 数组等可用数据。"""
    import re
    result = {}

    # 提取 scene_id
    m = re.search(r'"scene_id"\s*:\s*"([^"]*)"', content)
    if m:
        result["scene_id"] = m.group(1)

    # 提取 heading
    m = re.search(r'"heading"\s*:\s*(\{[^}]*\})', content)
    if m:
        try:
            result["heading"] = json.loads(m.group(1))
        except json.JSONDecodeError:
            pass

    # 提取所有完整的 beat 对象
    beats = []
    beat_pattern = re.compile(r'\{\s*"type"\s*:\s*"(narration|action|dialogue|transition)"[^}]*\}', re.DOTALL)
    for m in beat_pattern.finditer(content):
        try:
            beat = json.loads(m.group())
            beats.append(beat)
        except json.JSONDecodeError:
            continue

    if beats:
        result["beats"] = beats

    return result if ("beats" in result and result["beats"]) else None


def _repair_truncated_json(content: str) -> str | None:
    """尝试修复被截断的 JSON。

    策略：
    1. 补全缺失的结尾括号和引号
    2. 如果 JSON 以不完整的字符串结尾，截断到最后一个合法位置
    """
    content = _strip_json_markdown(content)
    if not content:
        return None

    # 统计括号
    open_braces = content.count('{') - content.count('}')
    open_brackets = content.count('[') - content.count(']')

    # 检查是否以未闭合的字符串结尾
    in_string = False
    last_quote = -1
    for i, ch in enumerate(content):
        if ch == '"' and (i == 0 or content[i-1] != '\\'):
            in_string = not in_string
            if not in_string:
                last_quote = i

    # 如果在字符串中间截断，截断到最后一个完整字符串之后
    if in_string:
        # 找到最后一个完整的键值对
        last_comma = content.rfind(',', 0, last_quote)
        if last_comma > 0:
            content = content[:last_comma]
            # 重新统计括号
            open_braces = content.count('{') - content.count('}')
            open_brackets = content.count('[') - content.count(']')

    # 补全缺失的括号
    content += ']' * open_brackets
    content += '}' * open_braces

    # 简单验证：至少以 } 或 ] 结尾
    if content.strip().endswith(('}', ']')):
        return content
    return None
