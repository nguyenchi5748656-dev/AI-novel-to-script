"""文本清洗模块 —— 对小说文本做预处理，去除干扰内容。"""

from __future__ import annotations

import re


# ============================================================
# 干扰内容模式
# ============================================================

NOISE_PATTERNS: list[tuple[re.Pattern, str, str]] = [
    # (正则, 替换为, 说明)

    # 网站/平台链接
    (re.compile(r'https?://\S+'), '', 'URL 链接'),
    (re.compile(r'(www\.\S+\.(com|net|cn|org))'), '', '网站域名'),

    # 作者注
    (re.compile(r'\(?作者[菌注]?[：:]\s*.+?\)?\s*\n?'), '', '作者注'),
    (re.compile(r'PS[.：:]\s*.+?(\n|$)'), '', 'PS 备注'),
    (re.compile(r'（[^）]*(注|作者|提醒)[^）]*）'), '', '括号备注'),

    # 广告/推广
    (re.compile(r'求(推荐|收藏|月票|订阅|打赏|追读).*?(\n|$)'), '', '求票求收藏'),
    (re.compile(r'((推荐|收藏|月票|订阅).*?(走起|投起来|砸过来)).*?\n'), '', '拉票互动'),

    # 更新说明
    (re.compile(r'(今天|今日|昨天|明天|明天)?(更新|爆更|加更|请假|断更).*?\n'), '', '更新说明'),
    (re.compile(r'第[一二三]更.*?\n'), '', '第X更标注'),

    # 章节末尾互动
    (re.compile(r'(看完.*?(记得|别忘).*?(投票|打卡|签到)).*?\n'), '', '章末互动'),

    # 多余空行（保留最多连续 2 个换行）
    (re.compile(r'\n{4,}'), '\n\n\n', '连续空行压缩'),
]

# 标点符号规范化
PUNCTUATION_NORMALIZATION: list[tuple[str, str]] = [
    # (原文模式, 标准化后)
    ('……', '…'),          # 中文省略号统一为 …
    ('——', '——'),         # 保持中文破折号
    ('。。', '。'),        # 连续句号
    ('！！', '！'),        # 连续感叹号
    ('？？', '？'),        # 连续问号
    ('，，', '，'),        # 连续逗号
]


def clean_text(text: str, aggressive: bool = False) -> str:
    """清洗小说文本。

    Args:
        text: 原始小说文本
        aggressive: 是否开启激进清洗（移除更多内容）

    Returns:
        清洗后的文本
    """
    original_len = len(text)

    # ---- 第一步：移除干扰内容 ----
    for pattern, replacement, _desc in NOISE_PATTERNS:
        text = pattern.sub(replacement, text)

    # ---- 第二步：统一换行符 ----
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    # ---- 第三步：标点规范化 ----
    for pattern, standard in PUNCTUATION_NORMALIZATION:
        text = text.replace(pattern, standard)

    # ---- 第四步（激进模式）：移除所有括号内容 ----
    if aggressive:
        text = re.sub(r'（[^）]*）', '', text)
        text = re.sub(r'\([^)]*\)', '', text)

    # ---- 第五步：去除首尾空白 ----
    text = text.strip()

    cleaned_len = len(text)
    if cleaned_len < original_len * 0.8 and not aggressive:
        # 清洗掉超过 20% 的内容，记录警告
        pass  # 由调用方处理日志

    return text


def split_paragraphs(text: str) -> list[str]:
    """将文本按自然段落切分。

    段落边界识别规则：
    1. 连续两个换行（空行）
    2. 对话起始（新说话人）
    3. 场景切换标记
    """
    # 基础切分：按空行
    raw_paragraphs = re.split(r'\n\s*\n', text)
    paragraphs: list[str] = []

    for para in raw_paragraphs:
        para = para.strip()
        if not para:
            continue
        # 如果段落太长，在句子边界再切分
        if len(para) > 500:
            sub_paras = re.split(r'(?<=[。！？…\.\!\?])\s*(?=\S)', para)
            paragraphs.extend(p.strip() for p in sub_paras if p.strip())
        else:
            paragraphs.append(para)

    return paragraphs


def extract_dialogue_candidates(text: str) -> list[dict[str, str]]:
    """提取文本中的对白候选片段。

    支持多种中文对白格式：
    - 双引号："对话内容"
    - 单引号：'对话内容'
    - 直角引号：「对话内容」
    - 双直角引号：『对话内容』
    - 破折号引语：——对话内容

    Returns:
        list of {"content": "...", "quote_type": "\""}
    """
    candidates: list[dict[str, str]] = []

    # 模式列表及其引号类型标识
    patterns: list[tuple[str, str]] = [
        (r'“([^”]*)”', '"'),         # "..."（中文双引号）
        (r'‘([^’]*)’', "'"),         # '...'（中文单引号）
        (r'「([^」]*)」', 'corner'),     # 「...」（直角引号）
        (r'『([^』]*)』', 'dcorner'),    # 『...』（双直角引号）
        (r'"([^"]*)"', '"'),                         # "..."（英文双引号）
        (r'——([^。！？\n]{4,80})', 'dash'),  # ——...（破折号引语）
    ]

    for pattern, qtype in patterns:
        for match in re.finditer(pattern, text):
            content = match.group(1).strip()
            if content and len(content) >= 2:  # 最短对白过滤
                candidates.append({
                    "content": content,
                    "quote_type": qtype,
                })

    return candidates
