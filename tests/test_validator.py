"""测试 Schema 校验器。"""

import pytest

from src.schema.models import (
    Act,
    Beat,
    BeatType,
    Chapter,
    Character,
    Heading,
    LocationType,
    MetaInfo,
    GeneratedBy,
    Scene,
    Script,
    Structure,
    TimeOfDay,
)
from src.schema.validator import validate_script, Severity


@pytest.fixture
def valid_script() -> Script:
    """创建一个完全合法的 Script"""
    return Script(
        meta=MetaInfo(
            title="测试剧本",
            source_title="测试小说",
            source_author="作者",
            generated_by=GeneratedBy(model="test"),
        ),
        characters=[
            Character(id="char_001", name="张三"),
            Character(id="char_002", name="李四"),
        ],
        structure=Structure(acts=[
            Act(act_number=1, chapters=[
                Chapter(chapter_number=1, scenes=[
                    Scene(
                        scene_id="ch1_s1",
                        heading=Heading(location="大厅", location_type=LocationType.INT),
                        setting="宽敞明亮的大厅，阳光透过窗户洒在地板上。",
                        characters_present=["char_001", "char_002"],
                        beats=[
                            Beat(type=BeatType.NARRATION, content="张三坐在椅子上。"),
                            Beat(type=BeatType.DIALOGUE, character="char_001", content="你好。"),
                            Beat(type=BeatType.ACTION, character="char_002", content="李四站起来。"),
                        ],
                    )
                ])
            ])
        ]),
    )


class TestValidator:
    """校验器测试"""

    def test_valid_script_passes(self, valid_script):
        report = validate_script(valid_script)
        assert report.is_valid is True
        assert len(report.errors) == 0

    def test_unknown_character_in_beat(self, valid_script):
        """R02: beat 引用不存在的角色（降级为警告）"""
        valid_script.structure.acts[0].chapters[0].scenes[0].beats.append(
            Beat(type=BeatType.DIALOGUE, character="char_999", content="不存在的人说话。")
        )
        report = validate_script(valid_script)
        warnings = [w for w in report.warnings if w.rule_id == "R02"]
        assert len(warnings) >= 1

    def test_unknown_character_in_present(self, valid_script):
        """R01: characters_present 引用不存在的角色"""
        valid_script.structure.acts[0].chapters[0].scenes[0].characters_present.append(
            "char_999"
        )
        report = validate_script(valid_script)
        errors = [e for e in report.errors if e.rule_id == "R01"]
        assert len(errors) >= 1

    def test_short_setting_warns(self, valid_script):
        """R09: setting 过短应该警告"""
        valid_script.structure.acts[0].chapters[0].scenes[0].setting = "短"
        report = validate_script(valid_script)
        warnings = [w for w in report.warnings if w.rule_id == "R09"]
        assert len(warnings) >= 1

    def test_empty_characters_present_warns(self, valid_script):
        """R10: characters_present 为空应该警告"""
        valid_script.structure.acts[0].chapters[0].scenes[0].characters_present = []
        report = validate_script(valid_script)
        warnings = [w for w in report.warnings if w.rule_id == "R10"]
        assert len(warnings) >= 1

    def test_duplicate_scene_id(self, valid_script):
        """R07: 重复的 scene_id"""
        valid_script.structure.acts[0].chapters.append(
            Chapter(chapter_number=2, scenes=[
                Scene(
                    scene_id="ch1_s1",  # 重复！
                    heading=Heading(location="另一个地方", location_type=LocationType.EXT),
                    setting="户外场景描述足够长。",
                    characters_present=["char_001"],
                    beats=[Beat(type=BeatType.NARRATION, content="测试。")],
                )
            ])
        )
        report = validate_script(valid_script)
        errors = [e for e in report.errors if e.rule_id == "R07"]
        assert len(errors) >= 1

    def test_dialogue_missing_character_auto_fills(self):
        """缺少 character 时自动填充 __missing__ 占位符"""
        beat = Beat(type=BeatType.DIALOGUE, content="无主的对白")
        assert beat.character == '__missing__'

    def test_first_appearance_invalid_scene(self, valid_script):
        """R03: first_appearance 引用不存在的 scene"""
        valid_script.characters.append(
            Character(id="char_003", name="王五", first_appearance="ch99_s99")
        )
        report = validate_script(valid_script)
        warnings = [w for w in report.warnings if w.rule_id == "R03"]
        assert len(warnings) >= 1
