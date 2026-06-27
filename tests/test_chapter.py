"""测试章节切分模块。"""

import pytest

from src.parser.chapter import (
    split_chapters,
    detect_chapter_format,
    get_chapter_number,
    _parse_cn_number,
)


class TestChineseNumber:
    """中文数字解析测试"""

    def test_simple(self):
        assert _parse_cn_number("五") == 5

    def test_compound(self):
        assert _parse_cn_number("三十五") == 35

    def test_large(self):
        assert _parse_cn_number("一百二十三") == 123

    def test_invalid(self):
        assert _parse_cn_number("abc") is None


class TestGetChapterNumber:
    """章节数字提取"""

    def test_arabic(self):
        assert get_chapter_number("第35章") == 35

    def test_chinese(self):
        assert get_chapter_number("第三十五章") == 35

    def test_no_number(self):
        assert get_chapter_number("楔子") is None


class TestSplitChapters:
    """章节切分测试"""

    def test_standard_format(self):
        text = "第一章 开始\n这是第一章的内容。\n\n第二章 发展\n这是第二章的内容。"
        result = split_chapters(text)
        assert result.total_chapters == 2
        assert result.segments[0].title == "第一章 开始"
        assert "第一章的内容" in result.segments[0].content

    def test_mixed_format(self):
        text = "# 楔子\n\n序章内容。\n\n第一章 正文\n\n第一章内容开始。"
        result = split_chapters(text)
        # 楔子也在 segments 中
        assert len(result.segments) >= 2

    def test_no_chapters(self):
        text = "这是一段没有章节标题的文本。" * 50
        result = split_chapters(text)
        assert result.total_chapters == 0
        assert len(result.segments) == 1
        assert result.segments[0].title == "全文"

    def test_chapter_with_arabic_numbers(self):
        text = "第1章 测试\n内容。\n\n第2章 继续\n更多内容。"
        result = split_chapters(text)
        assert result.total_chapters >= 2

    def test_special_sections(self):
        text = "楔子\n序章内容。\n\n第一章 正文\n第一章内容。\n\n尾声\n结尾内容。"
        result = split_chapters(text)
        types = [s.section_type for s in result.segments]
        assert "preamble" in types or "chapter" in types


class TestDetectFormat:
    """格式检测"""

    def test_standard_chinese(self):
        text = "\n".join([f"第{i}章" for i in range(1, 20)])
        fmt = detect_chapter_format(text)
        assert fmt != "unknown"
