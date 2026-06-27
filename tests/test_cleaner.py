"""测试文本清洗模块。"""

from src.parser.cleaner import (
    clean_text,
    split_paragraphs,
    extract_dialogue_candidates,
)


class TestCleanText:
    """文本清洗测试"""

    def test_remove_url(self):
        text = "这是一段文字。https://example.com 请支持。"
        cleaned = clean_text(text)
        assert "https://example.com" not in cleaned

    def test_remove_author_note(self):
        text = "正文内容。PS：记得投票哦。继续正文。"
        cleaned = clean_text(text)
        assert "PS" not in cleaned

    def test_normalize_newlines(self):
        text = "第一行\r\n第二行\r第三行"
        cleaned = clean_text(text)
        assert "\r\n" not in cleaned
        assert "\r" not in cleaned

    def test_aggressive_remove_brackets(self):
        text = "他说（笑）今天天气不错（作者注：这里要改）。"
        cleaned = clean_text(text, aggressive=True)
        assert "笑" not in cleaned
        assert "作者注" not in cleaned


class TestSplitParagraphs:
    """段落切分"""

    def test_basic_split(self):
        text = "第一段\n\n第二段\n\n第三段"
        paras = split_paragraphs(text)
        assert len(paras) == 3

    def test_long_paragraph_split(self):
        text = "。".join(["这是一个很长的句子"] * 100)
        paras = split_paragraphs(text)
        assert len(paras) > 1  # 长段落应被拆分


class TestExtractDialogue:
    """对白提取"""

    def test_double_quotes(self):
        text = '张三说："你好，李四。"'
        candidates = extract_dialogue_candidates(text)
        assert any("你好，李四" in c["content"] for c in candidates)

    def test_corner_brackets(self):
        text = "张三说：「你好。」"
        candidates = extract_dialogue_candidates(text)
        assert any("你好" in c["content"] for c in candidates)

    def test_dash_dialogue(self):
        text = "张三停下脚步。——这里就是目的地。他环顾四周。"
        candidates = extract_dialogue_candidates(text)
        assert len(candidates) >= 1

    def test_no_dialogue(self):
        text = "这是一段纯描写，没有任何对白。"
        candidates = extract_dialogue_candidates(text)
        assert len(candidates) == 0
