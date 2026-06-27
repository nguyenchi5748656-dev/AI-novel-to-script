"""测试 Pydantic 数据模型的构造和校验。"""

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


class TestBeat:
    """Beat 模型测试"""

    def test_dialogue_missing_character_auto_fills(self):
        """dialogue 缺少 character 时自动填充占位符"""
        beat = Beat(type=BeatType.DIALOGUE, content="你好")
        assert beat.character == '__missing__'

    def test_action_missing_character_auto_fills(self):
        """action 缺少 character 时自动填充占位符"""
        beat = Beat(type=BeatType.ACTION, content="他站起来")
        assert beat.character == '__missing__'

    def test_narration_without_character(self):
        """narration 类型可以没有 character"""
        beat = Beat(type=BeatType.NARRATION, content="夜色如墨。")
        assert beat.character is None

    def test_dialogue_with_character(self):
        """dialogue 有 character 时正常创建"""
        beat = Beat(
            type=BeatType.DIALOGUE,
            character="char_001",
            content="你好！",
            parenthetical="笑着",
            emotion="喜悦",
        )
        assert beat.character == "char_001"
        assert beat.emotion == "喜悦"


class TestCharacter:
    """Character 模型测试"""

    def test_all_names_includes_aliases(self):
        c = Character(id="char_001", name="张三", aliases=["三哥", "阿三"])
        assert c.all_names == ["张三", "三哥", "阿三"]

    def test_all_names_no_aliases(self):
        c = Character(id="char_002", name="李四")
        assert c.all_names == ["李四"]


class TestScript:
    """Script 模型测试"""

    @pytest.fixture
    def minimal_script(self) -> Script:
        return Script(
            meta=MetaInfo(
                title="测试剧本",
                source_title="测试小说",
                source_author="测试作者",
                generated_by=GeneratedBy(model="test-model"),
            ),
            characters=[
                Character(id="char_001", name="主角"),
                Character(id="char_002", name="配角"),
            ],
            structure=Structure(
                acts=[
                    Act(
                        act_number=1,
                        act_title="第一幕",
                        chapters=[
                            Chapter(
                                chapter_number=1,
                                chapter_title="第一章",
                                scenes=[
                                    Scene(
                                        scene_id="ch1_s1",
                                        heading=Heading(
                                            location="测试地点",
                                            location_type=LocationType.INT,
                                            time="深夜",
                                            time_of_day=TimeOfDay.NIGHT,
                                        ),
                                        setting="这是一个测试场景。",
                                        characters_present=["char_001"],
                                        beats=[
                                            Beat(
                                                type=BeatType.NARRATION,
                                                content="测试叙事",
                                            ),
                                            Beat(
                                                type=BeatType.DIALOGUE,
                                                character="char_001",
                                                content="测试对白",
                                            ),
                                        ],
                                    )
                                ],
                            )
                        ],
                    )
                ],
            ),
        )

    def test_minimal_script(self, minimal_script):
        assert minimal_script.meta.title == "测试剧本"
        assert len(minimal_script.characters) == 2

    def test_get_character(self, minimal_script):
        c = minimal_script.get_character("char_001")
        assert c is not None
        assert c.name == "主角"

    def test_get_character_not_found(self, minimal_script):
        assert minimal_script.get_character("char_999") is None

    def test_get_character_by_name(self, minimal_script):
        c = minimal_script.get_character_by_name("主角")
        assert c is not None
        assert c.id == "char_001"

    def test_all_character_ids(self, minimal_script):
        assert minimal_script.all_character_ids() == {"char_001", "char_002"}

    def test_all_scene_ids(self, minimal_script):
        assert minimal_script.all_scene_ids() == {"ch1_s1"}

    def test_total_scenes(self, minimal_script):
        assert minimal_script.total_scenes() == 1

    def test_total_beats(self, minimal_script):
        assert minimal_script.total_beats() == 2

    def test_beat_type_stats(self, minimal_script):
        stats = minimal_script.beat_type_stats()
        assert stats["narration"] == 1
        assert stats["dialogue"] == 1

    def test_character_appearance_count(self, minimal_script):
        counts = minimal_script.character_appearance_count()
        assert counts["char_001"] == 1
