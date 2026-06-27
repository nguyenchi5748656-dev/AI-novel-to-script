"""Schema 校验器 —— 对生成的剧本进行结构和语义验证。"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .models import BeatType, Script


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass
class ValidationIssue:
    """单条校验结果"""
    rule_id: str
    severity: Severity
    message: str
    location: str = ""             # 定位信息，如 "ch1_s1.beats[3]"


@dataclass
class ValidationReport:
    """校验报告"""
    is_valid: bool = True          # ERROR 级问题 = 0 时为 True
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == Severity.ERROR]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == Severity.WARNING]

    def summary(self) -> str:
        n_err = len(self.errors)
        n_warn = len(self.warnings)
        status = "❌ 不通过" if n_err > 0 else "✅ 通过"
        return f"校验结果: {status} | {n_err} 个错误, {n_warn} 个警告"


def validate_script(script: Script) -> ValidationReport:
    """对完整剧本执行全量校验。

    校验规则参考《剧本YAML_Schema设计文档.md》第七章。
    """
    report = ValidationReport()
    valid_char_ids = script.all_character_ids()
    valid_scene_ids = script.all_scene_ids()

    for act in script.structure.acts:
        for ch in act.chapters:
            # R11: 每章至少有一个场景
            if not ch.scenes:
                report.issues.append(ValidationIssue(
                    rule_id="R11",
                    severity=Severity.ERROR,
                    message=f"章节 '{ch.chapter_title}' 没有任何场景（AI 输出可能失败）",
                    location=f"act_{act.act_number}.ch_{ch.chapter_number}",
                ))
                continue  # 跳过后续对此空章节的检查
            for sc in ch.scenes:
                scene_key = sc.scene_id

                # R01: characters_present 中的 ID 必须存在于 characters 表
                for i, cid in enumerate(sc.characters_present):
                    if cid not in valid_char_ids:
                        report.issues.append(ValidationIssue(
                            rule_id="R01",
                            severity=Severity.ERROR,
                            message=f"characters_present[{i}] 引用未知角色 '{cid}'",
                            location=scene_key,
                        ))

                # R02: beat.character 引用的 ID 必须存在
                for j, beat in enumerate(sc.beats):
                    if beat.character and beat.character not in valid_char_ids:
                        # 跳过内部占位符
                        if beat.character == '__missing__':
                            continue
                        severity = Severity.WARNING  # 降级为警告（AI 偶发）
                        report.issues.append(ValidationIssue(
                            rule_id="R02",
                            severity=severity,
                            message=f"beat.character 引用未知角色 '{beat.character}'",
                            location=f"{scene_key}.beats[{j}]",
                        ))

                # R05: dialogue 必须有 character
                for j, beat in enumerate(sc.beats):
                    if beat.type == BeatType.DIALOGUE and not beat.character:
                        report.issues.append(ValidationIssue(
                            rule_id="R05",
                            severity=Severity.ERROR,
                            message="dialogue 类型 beat 缺少 character 字段",
                            location=f"{scene_key}.beats[{j}]",
                        ))

                # R06: action 必须有 character
                for j, beat in enumerate(sc.beats):
                    if beat.type == BeatType.ACTION and not beat.character:
                        report.issues.append(ValidationIssue(
                            rule_id="R06",
                            severity=Severity.ERROR,
                            message="action 类型 beat 缺少 character 字段",
                            location=f"{scene_key}.beats[{j}]",
                        ))

                # R09: setting 不应过短
                if len(sc.setting.strip()) < 10:
                    report.issues.append(ValidationIssue(
                        rule_id="R09",
                        severity=Severity.WARNING,
                        message=f"setting 过短（{len(sc.setting.strip())} 字符），建议补充场景描写",
                        location=scene_key,
                    ))

                # R10: characters_present 不应为空
                if not sc.characters_present:
                    report.issues.append(ValidationIssue(
                        rule_id="R10",
                        severity=Severity.WARNING,
                        message="characters_present 为空，建议至少标注一个出场角色",
                        location=scene_key,
                    ))

    # R03: character.first_appearance 引用的 scene_id 必须存在
    for char in script.characters:
        if char.first_appearance and char.first_appearance not in valid_scene_ids:
            report.issues.append(ValidationIssue(
                rule_id="R03",
                severity=Severity.WARNING,
                message=f"角色 '{char.name}' 的 first_appearance 引用未知场景 '{char.first_appearance}'",
                location=f"character:{char.id}",
            ))

    # R04: 不应有完全相同的连续 beat
    for act in script.structure.acts:
        for ch in act.chapters:
            for sc in ch.scenes:
                for j in range(len(sc.beats) - 1):
                    if sc.beats[j].content == sc.beats[j+1].content:
                        report.issues.append(ValidationIssue(
                            rule_id="R04",
                            severity=Severity.WARNING,
                            message="连续两个 beat 内容完全相同，可能存在重复",
                            location=f"{sc.scene_id}.beats[{j}]",
                        ))

    # R07: scene_id 全局唯一
    seen_ids: set[str] = set()
    for act in script.structure.acts:
        for ch in act.chapters:
            for sc in ch.scenes:
                if sc.scene_id in seen_ids:
                    report.issues.append(ValidationIssue(
                        rule_id="R07",
                        severity=Severity.ERROR,
                        message=f"scene_id '{sc.scene_id}' 重复",
                        location=sc.scene_id,
                    ))
                seen_ids.add(sc.scene_id)

    # R08: dialogue content 不应以引号包裹
    for act in script.structure.acts:
        for ch in act.chapters:
            for sc in ch.scenes:
                for j, beat in enumerate(sc.beats):
                    if beat.type == BeatType.DIALOGUE and beat.content:
                        stripped = beat.content.strip()
                        if (stripped.startswith('"') and stripped.endswith('"')) or \
                           (stripped.startswith("'") and stripped.endswith("'")):
                            report.issues.append(ValidationIssue(
                                rule_id="R08",
                                severity=Severity.WARNING,
                                message="dialogue beat 内容被引号包裹，YAML 中建议写纯文本",
                                location=f"{sc.scene_id}.beats[{j}]",
                            ))

    # 综合判断
    report.is_valid = len(report.errors) == 0
    return report
