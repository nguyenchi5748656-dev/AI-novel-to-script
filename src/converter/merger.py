"""片段合并器 —— 将 AI 返回的 JSON 片段组装为 Pydantic 模型。"""

from __future__ import annotations

import logging
from typing import Optional

from src.schema.models import (
    Beat, BeatType, Chapter, Character, Heading,
    LocationType, Note, NoteType, Scene, TimeOfDay,
    TransitionType,
)

logger = logging.getLogger(__name__)


def merge_scene_data(
    chapters_data: list[dict],
    characters: list[Character],
) -> list[Chapter]:
    """将 AI 返回的各章原始数据转换为 Chapter 对象列表。

    Args:
        chapters_data: 每章的 AI 响应原始数据
        characters: 全局角色表（用于 ID 校验）

    Returns:
        完整的 Chapter 对象列表
    """
    chapters: list[Chapter] = []
    valid_char_ids = {c.id for c in characters}

    for ch_data in chapters_data:
        chapter = _build_chapter(ch_data, valid_char_ids)
        if chapter:
            chapters.append(chapter)

    return chapters


def _build_chapter(ch_data: dict, valid_char_ids: set[str]) -> Optional[Chapter]:
    """从原始数据构建单个 Chapter 对象。"""
    try:
        raw = ch_data.get("raw", {})
        scene_data = raw

        # 处理两种输出格式：
        # 格式 A: 直接返回 scene（单场景）
        # 格式 B: 返回 {"scenes": [...]}（多场景）
        if "scenes" in scene_data:
            scenes = [
                _build_scene(s, ch_data["chapter_index"], valid_char_ids)
                for s in scene_data["scenes"]
            ]
            scenes = [s for s in scenes if s is not None]
        elif "scene_id" in scene_data or "heading" in scene_data:
            scene = _build_scene(scene_data, ch_data["chapter_index"], valid_char_ids)
            scenes = [scene] if scene else []
        else:
            logger.warning(f"章节 {ch_data.get('chapter_title', '?')} 无有效场景数据")
            scenes = []

        raw_title = ch_data.get("chapter_title", "")
        # 去除 Markdown 标题标记
        clean_title = raw_title.lstrip("#").lstrip("0123456789. ").strip()
        if not clean_title:
            clean_title = raw_title
        return Chapter(
            chapter_number=ch_data.get("chapter_index", 1),
            source_chapter=ch_data.get("chapter_index"),
            chapter_title=clean_title,
            scenes=scenes,
        )
    except Exception as e:
        logger.error(f"章节构建异常: {e}")
        return None


def _build_scene(
    sdata: dict,
    chapter_index: int,
    valid_char_ids: set[str],
    scene_index: int = 0,
) -> Optional[Scene]:
    """从原始数据构建单个 Scene 对象。"""
    try:
        scene_id = sdata.get("scene_id", f"ch{chapter_index}_s{scene_index + 1}")

        # 构建 heading
        heading_raw = sdata.get("heading", {})
        heading = Heading(
            location=heading_raw.get("location", "未知地点"),
            location_type=_safe_enum(heading_raw.get("location_type"), LocationType, LocationType.INT),
            time=heading_raw.get("time", ""),
            time_of_day=_safe_enum(heading_raw.get("time_of_day"), TimeOfDay, None),
            time_label=heading_raw.get("time_label"),
        )

        # 构建 setting
        setting = sdata.get("setting", "")

        # 校验 characters_present
        chars_present_raw = sdata.get("characters_present", [])
        chars_present = [c for c in chars_present_raw if c in valid_char_ids]
        if len(chars_present) != len(chars_present_raw):
            unknown = set(chars_present_raw) - set(chars_present)
            logger.debug(f"{scene_id}: 未知角色 {unknown} 已过滤")

        # 构建 beats
        beats = _build_beats(sdata.get("beats", []), valid_char_ids)

        # 构建 notes
        notes = _build_notes(sdata.get("notes", []))

        return Scene(
            scene_id=scene_id,
            heading=heading,
            setting=setting,
            characters_present=chars_present,
            beats=beats,
            notes=notes,
        )
    except Exception as e:
        logger.error(f"场景构建异常: {e}")
        return None


def _build_beats(beats_data: list[dict], valid_char_ids: set[str]) -> list[Beat]:
    """从原始数据构建 Beat 列表。"""
    beats: list[Beat] = []
    for bdata in beats_data:
        try:
            beat = Beat(
                type=_safe_enum(bdata.get("type"), BeatType, BeatType.NARRATION),
                character=_validate_char(bdata.get("character"), valid_char_ids),
                content=bdata.get("content", ""),
                parenthetical=bdata.get("parenthetical"),
                emotion=bdata.get("emotion"),
                simultaneous_action=bdata.get("simultaneous_action"),
                transition_type=_safe_enum(
                    bdata.get("transition_type"), TransitionType, None
                ),
            )
            beats.append(beat)
        except Exception as e:
            logger.warning(f"Beat 构建跳过: {e}")
            continue
    return beats


def _build_notes(notes_data: list[dict]) -> list[Note]:
    """从原始数据构建 Note 列表。"""
    notes: list[Note] = []
    for ndata in notes_data:
        try:
            note = Note(
                type=_safe_enum(ndata.get("type"), NoteType, NoteType.SUGGESTION),
                content=ndata.get("content", ""),
            )
            notes.append(note)
        except Exception:
            continue
    return notes


# ============================================================
# 辅助函数
# ============================================================

def _safe_enum(value, enum_cls, default):
    """安全地将字符串转换为枚举值，失败时返回默认值。"""
    if value is None:
        return default
    try:
        return enum_cls(value)
    except (ValueError, TypeError):
        return default


def _validate_char(char_id, valid_char_ids: set[str]) -> Optional[str]:
    """校验角色 ID，无效时返回 None 并记录警告。"""
    if char_id is None:
        return None
    # AI 偶尔会用这些词表示"不确定"，直接忽略
    lowered = str(char_id).lower()
    if lowered in ('unknown', 'null', 'none', 'undefined', 'n/a', ''):
        return None
    # 防止 AI 照抄 Prompt 模板里的占位符
    if lowered in ('char_xxx', 'char_yyy', 'char_unknown', 'char_placeholder'):
        return None
    if char_id in valid_char_ids:
        return char_id
    # AI 偶尔直接用中文角色名（如"侍者"）而非 char_xxx ID — 保留，校验阶段降级为警告
    logger.debug(f"未知角色 ID '{char_id}'，保留原值（可能尚未录入角色表）")
    return char_id  # 保留原值，在后续校验阶段报告
