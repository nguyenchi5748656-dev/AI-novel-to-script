"""Token 计数工具 —— 用于文本分段策略决策。"""

from __future__ import annotations


def estimate_tokens(text: str) -> int:
    """快速估算文本 token 数（无需 tiktoken 依赖）。

    经验公式（适用于中英文混合文本）：
    - 中文字符：约 1.5 字符 = 1 token
    - 英文单词：约 1 单词 = 1.3 token
    - 其他字符：约 4 字符 = 1 token
    """
    chinese = 0
    english_words = 0
    other = 0

    # 英文单词计数
    import re
    english_words = len(re.findall(r'[a-zA-Z]+', text))
    english_chars = sum(1 for c in text if c.isascii() and c.isalpha())

    # 中文字符
    for c in text:
        if '一' <= c <= '鿿' or '㐀' <= c <= '䶿':
            chinese += 1
        elif c.isascii() and c.isalpha():
            pass  # 已计入 english_words
        elif not c.isascii():
            other += 1

    tokens_chinese = int(chinese / 1.5)
    tokens_english = int(english_words * 1.3)
    tokens_other = int(other / 4)
    tokens_punctuation = max(0, len(text) - chinese - english_chars - other) // 4

    return tokens_chinese + tokens_english + tokens_other + tokens_punctuation


def format_tokens(count: int) -> str:
    """人类可读的 token 数量格式化。"""
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    elif count >= 1_000:
        return f"{count / 1_000:.1f}K"
    return str(count)


def suggest_segment_strategy(token_count: int, max_context: int = 128_000) -> dict:
    """根据 token 数量建议分段策略。

    Args:
        token_count: 已估算的 token 数
        max_context: 模型最大上下文 token 数（DeepSeek 默认 128K）
    """
    if token_count < 30_000:
        return {
            "strategy": "全文一次处理",
            "segments": 1,
            "need_summary_chain": False,
        }
    elif token_count < max_context * 0.8:
        return {
            "strategy": "分批处理 + 角色库传递",
            "segments": max(1, token_count // (max_context // 2)),
            "need_summary_chain": False,
        }
    else:
        return {
            "strategy": "分章节处理 + 摘要级联",
            "segments": max(1, token_count // (max_context // 3)),
            "need_summary_chain": True,
        }
