"""章节切分模块 —— 识别小说章节边界并拆分。

支持多种中文小说格式：
- 传统章回体："第X章"
- 数字标题："1.", "001"
- Markdown 标题："# 第一章"
- 分隔线：`***`, `---`

核心挑战：
1. 章节标题格式不统一
2. 卷/篇/章的多级结构
3. 前言/楔子/尾声/番外等特殊段落
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


# ============================================================
# 章节识别模式库（按优先级排序）
# ============================================================

CHAPTER_PATTERNS: list[tuple[str, int]] = [
    # 中文数字 + "章"："第一章"、"第三十五章"
    (r'^第[零一二三四五六七八九十百千万\d]+章', 10),
    # 中文数字 + 卷/篇/回："第一卷"、"第二篇"、"第三回"
    (r'^第[零一二三四五六七八九十百千万\d]+[卷篇回]', 9),
    # 阿拉伯数字 + "章"："第1章"、"第35章"
    (r'^第\d+章', 10),
    # 纯数字："1."、"001"、"Chapter 1"
    (r'^Chapter\s+\d+', 8),
    # Markdown 标题包含章节关键字
    (r'^#{1,3}\s+.*[章回卷篇楔序终尾番外]', 7),
]

# 特殊段落模式
SPECIAL_SECTIONS: dict[str, re.Pattern] = {
    "preamble": re.compile(r'(序[章言]?|楔子|引子|前言|卷首)'),
    "epilogue": re.compile(r'(尾声|后记|结局|终章|大结局)'),
    "extra": re.compile(r'(番外|外传|附录|设定集)'),
    "interlude": re.compile(r'(间章|幕间|插叙)'),
}

# 中文数字转换
CN_NUM_MAP: dict[str, int] = {
    '零': 0, '一': 1, '二': 2, '三': 3, '四': 4,
    '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
    '十': 10, '百': 100, '千': 1000, '万': 10000,
}


def _parse_cn_number(text: str) -> Optional[int]:
    """解析中文数字为整数（如 "三十五" → 35）。"""
    text = text.strip()
    if not text:
        return None

    # 处理纯阿拉伯数字
    try:
        return int(text)
    except ValueError:
        pass

    # 处理中文数字
    result = 0
    unit = 1
    for ch in reversed(text):
        if ch in CN_NUM_MAP:
            val = CN_NUM_MAP[ch]
            if val >= 10:
                unit = val
            else:
                result += val * unit
        else:
            return None
    return result if result > 0 else None


@dataclass
class ChapterSegment:
    """章节片段"""
    index: int                          # 章节序号（从 1 开始）
    title: str                          # 章节标题
    content: str                        # 章节正文
    start_line: int = 0                 # 在原文本中的起始行号
    end_line: int = 0                   # 结束行号
    section_type: str = "chapter"       # chapter | preamble | epilogue | extra | interlude
    raw_title_line: str = ""            # 原标题行（保留原始格式）


@dataclass
class ParseResult:
    """章节解析结果"""
    segments: list[ChapterSegment]
    total_chapters: int
    detected_format: str                # 检测到的格式类型
    parse_warnings: list[str] = field(default_factory=list)


def detect_chapter_format(text: str) -> str:
    """检测文本使用的章节格式。

    遍历前 200 行，统计各模式匹配次数，返回最高频格式。
    """
    lines = text.split('\n')[:200]
    scores: dict[str, float] = {}

    for line in lines:
        line = line.strip()
        if not line:
            continue
        for pattern, weight in CHAPTER_PATTERNS:
            if re.match(pattern, line):
                # 用 pattern 字符串作为格式名
                scores[pattern] = scores.get(pattern, 0) + weight

    if not scores:
        return "unknown"

    return max(scores, key=scores.get)  # type: ignore[arg-type]


def split_chapters(
    text: str,
    min_chapter_length: int = 100,
) -> ParseResult:
    """将完整小说文本按章节切分。

    Args:
        text: 完整小说文本
        min_chapter_length: 章节最短字符数，短于此值视为误判

    Returns:
        ParseResult 包含章节片段列表和元信息
    """
    lines = text.split('\n')
    chapter_starts: list[tuple[int, str, str]] = []  # (line_no, title, full_line)
    warnings: list[str] = []

    # ---- 第一遍扫描：找出所有可能的章节标题行 ----
    for i, raw_line in enumerate(lines):
        line = raw_line.strip()
        if not line or len(line) > 60:
            # 跳过空行和过长行（不太可能是标题）
            continue

        for pattern, _ in CHAPTER_PATTERNS:
            if re.match(pattern, line):
                chapter_starts.append((i, line, raw_line))
                break

    # ---- 第二遍：过滤误判 ----
    # 去除连续紧邻的候选（保留第一个）
    filtered: list[tuple[int, str, str]] = []
    for i, (line_no, title, raw_line) in enumerate(chapter_starts):
        if filtered and line_no - filtered[-1][0] <= 2:
            warnings.append(
                f"行 {line_no+1}: 疑似标题 '{title}' 紧邻前一标题，已跳过"
            )
            continue
        filtered.append((line_no, title, raw_line))

    chapter_starts = filtered

    # ---- 第三遍：如果没有找到任何章节，返回全文为一个章节 ----
    if not chapter_starts:
        return ParseResult(
            segments=[
                ChapterSegment(
                    index=1,
                    title="全文",
                    content=text,
                    start_line=0,
                    end_line=len(lines) - 1,
                    section_type="chapter",
                )
            ],
            total_chapters=0,
            detected_format="unknown",
            parse_warnings=["未检测到章节标题，将全文视为单章处理"],
        )

    # ---- 第四遍：按章节标题切分 ----
    segments: list[ChapterSegment] = []
    ch_index = 0  # 每类段落的独立计数器

    for idx, (start_line, title, raw_line) in enumerate(chapter_starts):
        # 确定结束行
        if idx + 1 < len(chapter_starts):
            end_line = chapter_starts[idx + 1][0] - 1
        else:
            end_line = len(lines) - 1

        # 提取章节内容（跳过标题行）
        content_start = start_line + 1
        chapter_lines = lines[content_start:end_line + 1]
        content = '\n'.join(chapter_lines).strip()

        # 判断段落类型
        section_type = _classify_section(title)

        ch_index += 1
        segments.append(ChapterSegment(
            index=ch_index,
            title=title,
            content=content,
            start_line=start_line,
            end_line=end_line,
            section_type=section_type,
            raw_title_line=raw_line,
        ))

        # 章节长度过短警告
        if section_type == "chapter" and len(content) < min_chapter_length:
            warnings.append(
                f"第 {ch_index} 章 '{title}' 内容仅 {len(content)} 字符，可能识别有误"
            )

    # ---- 检测格式类型 ----
    detected_format = detect_chapter_format(text)

    # ---- 统计 ----
    normal_chapters = [
        s for s in segments
        if s.section_type == "chapter" and s.title != "全文"
    ]

    return ParseResult(
        segments=segments,
        total_chapters=len(normal_chapters),
        detected_format=detected_format,
        parse_warnings=warnings,
    )


def _classify_section(title: str) -> str:
    """判断段落类型"""
    for stype, pattern in SPECIAL_SECTIONS.items():
        if pattern.search(title):
            return stype
    return "chapter"


def get_chapter_number(title: str) -> Optional[int]:
    """尝试从章节标题中提取数字。"""
    # 匹配阿拉伯数字
    m = re.search(r'(\d+)', title)
    if m:
        return int(m.group(1))
    # 匹配中文数字
    m = re.search(r'第([零一二三四五六七八九十百千万]+)[章卷回篇]', title)
    if m:
        return _parse_cn_number(m.group(1))
    return None
