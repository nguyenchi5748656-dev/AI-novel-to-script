"""Parser 模块 —— 小说文本预处理。"""

from .chapter import (
    ChapterSegment,
    CHAPTER_PATTERNS,
    ParseResult,
    detect_chapter_format,
    get_chapter_number,
    split_chapters,
)
from .cleaner import (
    clean_text,
    extract_dialogue_candidates,
    split_paragraphs,
)

__all__ = [
    "split_chapters",
    "detect_chapter_format",
    "get_chapter_number",
    "ChapterSegment",
    "ParseResult",
    "CHAPTER_PATTERNS",
    "clean_text",
    "split_paragraphs",
    "extract_dialogue_candidates",
]
