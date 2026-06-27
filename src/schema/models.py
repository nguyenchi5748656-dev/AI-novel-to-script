"""剧本数据模型 —— 基于 Pydantic 的完整类型定义。

层级结构：Script → Act → Chapter → Scene → Beat
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, model_validator


# ============================================================
# 枚举类型
# ============================================================

class BeatType(str, Enum):
    """节拍类型"""
    NARRATION = "narration"       # 叙述/环境描写
    DIALOGUE = "dialogue"         # 角色对白
    ACTION = "action"             # 角色动作
    TRANSITION = "transition"     # 转场


class LocationType(str, Enum):
    """场景地点类型"""
    INT = "int"                   # 内景
    EXT = "ext"                   # 外景
    INT_EXT = "int/ext"           # 内外景混合


class TimeOfDay(str, Enum):
    """时段"""
    DAWN = "dawn"
    MORNING = "morning"
    NOON = "noon"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    NIGHT = "night"
    MIDNIGHT = "midnight"


class Gender(str, Enum):
    """性别"""
    MALE = "男"
    FEMALE = "女"
    OTHER = "其他"


class Archetype(str, Enum):
    """角色原型（基于荣格原型 + 编剧经典原型）"""
    HERO = "英雄"
    MENTOR = "导师"
    THRESHOLD_GUARDIAN = "边界守卫"
    HERALD = "信使"
    SHAPESHIFTER = "变形者"
    SHADOW = "阴影"
    TRICKSTER = "恶作剧者"
    LOVER = "爱人"
    EVERYMAN = "普通人"
    EXPLORER = "探索者"
    REBEL = "叛逆者"
    CREATOR = "创造者"
    RULER = "统治者"
    CAREGIVER = "照顾者"
    INNOCENT = "天真者"
    SAGE = "智者"
    JESTER = "小丑"


class RelationType(str, Enum):
    """角色关系类型"""
    FAMILY = "亲属"
    LOVER = "恋人"
    FRIEND = "朋友"
    RIVAL = "对手"
    ALLY = "盟友"
    MASTER_STUDENT = "师徒"
    SUPERIOR_SUBORDINATE = "上下级"
    ENEMY = "仇敌"
    MENTOR = "导师"


class NoteType(str, Enum):
    """注释类型"""
    REMINDER = "reminder"               # 提醒
    SUGGESTION = "suggestion"           # 建议
    QUESTION = "question"               # 不确定
    ADAPTATION_NOTE = "adaptation_note" # 改编说明
    FIXME = "fixme"                     # 已知问题标记


class TransitionType(str, Enum):
    """转场效果"""
    CUT = "cut"
    DISSOLVE = "dissolve"
    FADE_IN = "fade_in"
    FADE_OUT = "fade_out"
    WIPE = "wipe"
    SMASH_CUT = "smash_cut"
    MATCH_CUT = "match_cut"


# ============================================================
# 基础组件
# ============================================================

class GeneratedBy(BaseModel):
    """AI 生成信息"""
    tool: str = "AI小说转剧本工具"
    tool_version: str = "1.0.0"
    model: str
    generated_at: datetime = Field(default_factory=datetime.now)


class MetaInfo(BaseModel):
    """剧本元信息"""
    title: str
    source_title: str
    source_author: str
    script_version: str = "0.1.0"
    generated_by: GeneratedBy
    estimated_pages: Optional[int] = None
    genre: list[str] = Field(default_factory=list)
    logline: Optional[str] = None


class Relationship(BaseModel):
    """角色关系"""
    target: str                           # 目标角色 ID
    type: str  # 关系类型标签，不限制枚举值
    description: str = ""                 # 关系描述


class Character(BaseModel):
    """角色定义"""
    id: str                               # 唯一标识符，如 "char_001"
    name: str                             # 正名
    aliases: list[str] = Field(default_factory=list)  # 别名/绰号
    description: str = ""                 # 角色简介
    archetype: Optional[str] = None  # 角色原型标签，不限制枚举值
    gender: Optional[str] = None  # 不限制枚举值
    age_range: Optional[str] = None       # 年龄段，如 "15-20"
    first_appearance: Optional[str] = None  # scene_id
    relationships: list[Relationship] = Field(default_factory=list)

    @property
    def all_names(self) -> list[str]:
        """返回该角色所有可能的名称（用于匹配）"""
        return [self.name] + self.aliases


class Heading(BaseModel):
    """场标题"""
    location: str                         # 地点名称
    location_type: LocationType = LocationType.INT
    time: str = ""                        # 时间描述
    time_of_day: Optional[TimeOfDay] = None
    time_label: Optional[str] = None      # 模糊时间标注，如 "三年前"


class Beat(BaseModel):
    """节拍 —— 剧本最小叙事单元"""
    type: BeatType
    character: Optional[str] = None       # 角色 ID（dialogue/action 必填）
    content: str                          # 节拍内容
    parenthetical: Optional[str] = None   # 括号说明（表演指导）
    emotion: Optional[str] = None         # 情感标注
    simultaneous_action: Optional[str] = None  # 同时发生的动作
    transition_type: Optional[TransitionType] = None  # 转场效果（type=transition 时）

    @model_validator(mode="after")
    def check_character_required(self) -> "Beat":
        """dialogue 和 action 类型必须有 character。允许 AI 偶尔遗漏，自动补默认值。"""
        if self.type in (BeatType.DIALOGUE, BeatType.ACTION):
            if self.character is None:
                # 不抛异常，自动补占位符——由校验器后续报告
                object.__setattr__(self, 'character', '__missing__')
        return self


class Note(BaseModel):
    """编剧注释"""
    type: NoteType
    content: str


class Scene(BaseModel):
    """一场戏"""
    scene_id: str                         # 唯一标识，如 "ch1_s1"
    heading: Heading
    setting: str                          # 场景环境描写
    characters_present: list[str] = Field(default_factory=list)  # 出场角色 ID 列表
    beats: list[Beat]                     # 节拍序列
    notes: list[Note] = Field(default_factory=list)


class Chapter(BaseModel):
    """一章"""
    chapter_number: int
    source_chapter: Optional[int] = None  # 对应原著章节号
    chapter_title: str = ""
    scenes: list[Scene]


class Act(BaseModel):
    """一幕"""
    act_number: int
    act_title: str = ""
    chapters: list[Chapter]


class Structure(BaseModel):
    """剧本结构容器"""
    acts: list[Act]


class Script(BaseModel):
    """剧本根节点"""
    meta: MetaInfo
    characters: list[Character]
    structure: Structure
    notes: list[Note] = Field(default_factory=list)

    # ============================================================
    # 便捷方法
    # ============================================================

    def get_character(self, char_id: str) -> Optional[Character]:
        """按 ID 查找角色"""
        for c in self.characters:
            if c.id == char_id:
                return c
        return None

    def get_character_by_name(self, name: str) -> Optional[Character]:
        """按名称或别名查找角色"""
        for c in self.characters:
            if name in c.all_names:
                return c
        return None

    def all_character_ids(self) -> set[str]:
        """返回所有角色 ID"""
        return {c.id for c in self.characters}

    def all_scene_ids(self) -> set[str]:
        """返回所有 scene_id"""
        ids: set[str] = set()
        for act in self.structure.acts:
            for ch in act.chapters:
                for sc in ch.scenes:
                    ids.add(sc.scene_id)
        return ids

    def total_scenes(self) -> int:
        """总场次数"""
        return sum(
            1 for act in self.structure.acts
            for ch in act.chapters
            for _ in ch.scenes
        )

    def total_beats(self) -> int:
        """总节拍数"""
        return sum(
            len(sc.beats)
            for act in self.structure.acts
            for ch in act.chapters
            for sc in ch.scenes
        )

    def beat_type_stats(self) -> dict[str, int]:
        """统计各类型节拍数量"""
        stats: dict[str, int] = {}
        for act in self.structure.acts:
            for ch in act.chapters:
                for sc in ch.scenes:
                    for beat in sc.beats:
                        key = beat.type.value
                        stats[key] = stats.get(key, 0) + 1
        return stats

    def character_appearance_count(self) -> dict[str, int]:
        """统计每个角色的出场场次"""
        counts: dict[str, int] = {}
        for act in self.structure.acts:
            for ch in act.chapters:
                for sc in ch.scenes:
                    for char_id in sc.characters_present:
                        counts[char_id] = counts.get(char_id, 0) + 1
        return counts
