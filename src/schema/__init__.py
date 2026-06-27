"""Schema 模块 —— 剧本数据模型与校验。"""

from .models import (
    Act,
    Archetype,
    Beat,
    BeatType,
    Chapter,
    Character,
    GeneratedBy,
    Gender,
    Heading,
    LocationType,
    MetaInfo,
    Note,
    NoteType,
    RelationType,
    Relationship,
    Scene,
    Script,
    Structure,
    TimeOfDay,
    TransitionType,
)
from .validator import ValidationIssue, ValidationReport, validate_script

__all__ = [
    # 模型
    "Script",
    "MetaInfo",
    "GeneratedBy",
    "Character",
    "Relationship",
    "Act",
    "Chapter",
    "Scene",
    "Heading",
    "Beat",
    "Note",
    "Structure",
    # 枚举
    "BeatType",
    "LocationType",
    "TimeOfDay",
    "Gender",
    "Archetype",
    "RelationType",
    "NoteType",
    "TransitionType",
    # 校验
    "validate_script",
    "ValidationReport",
    "ValidationIssue",
]
