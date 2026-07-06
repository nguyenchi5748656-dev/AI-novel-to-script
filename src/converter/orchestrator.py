"""转换编排器 —— 协调整个小说→剧本的转换流程。

流水线阶段：
1. 文本预处理（章节切分、清洗）
2. 角色提取（全局角色识别 + 关系图谱）
3. 场景检测（每章的场景分割）
4. 节拍生成（每场景的叙事→节拍转换）
5. 组装合并（汇总为完整 Script 对象）
6. 校验输出（Schema 验证 + YAML 序列化）
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from src.parser import split_chapters, clean_text, ChapterSegment, ParseResult
from src.ai.client import AIClient, AIConfig, count_tokens, split_text_by_tokens
from src.schema.models import (
    Act, Beat, Chapter, Character, GeneratedBy, Heading, MetaInfo,
    Note, NoteType, Scene, Script, Structure,
)
from src.schema.validator import validate_script, ValidationReport
from .merger import merge_scene_data

logger = logging.getLogger(__name__)


# ============================================================
# 配置
# ============================================================

@dataclass
class ConvertConfig:
    """转换配置"""
    # 输入
    novel_text: str
    novel_title: str = ""
    novel_author: str = ""

    # AI 配置
    ai_config: AIConfig = field(default_factory=AIConfig)

    # 处理策略
    max_chapter_tokens: int = 80_000       # 单章最大 token 数
    act_structure: str = "三幕"            # 三幕 | 四幕 | 五幕
    skip_character_extraction: bool = False
    skip_validation: bool = False

    # 输出
    output_path: Optional[Path] = None
    artifact_dir: Optional[Path] = None

    # Prompt 路径
    prompts_dir: Path = Path(__file__).parent.parent / "ai" / "prompts"


# ============================================================
# 编排器
# ============================================================

class ConversionOrchestrator:
    """主导整个转换流程的执行。"""

    def __init__(self, config: ConvertConfig):
        self.config = config
        self.client = AIClient(config.ai_config)
        self._characters: list[Character] = []
        self._progress_callback: Optional[Callable[[dict], None]] = None

    def set_progress_callback(self, callback: Callable[[dict], None]) -> None:
        """Register a progress callback for agent-style job updates."""
        self._progress_callback = callback

    # ============================================================
    # 公共入口
    # ============================================================

    async def run(self) -> tuple[Script, ValidationReport]:
        """执行完整转换流水线。"""
        logger.info("=" * 60)
        logger.info("AI 小说转剧本工具 — 开始转换")
        logger.info(f"  标题: {self.config.novel_title or '(未命名)'}")
        logger.info(f"  模型: {self.config.ai_config.model}")
        logger.info(f"  幕结构: {self.config.act_structure}")
        logger.info("=" * 60)
        self._emit("started", "Agent job started", 2, "准备转换任务")
        self._write_artifact("job_config.json", {
            "novel_title": self.config.novel_title,
            "novel_author": self.config.novel_author,
            "provider": self.config.ai_config.provider,
            "model": self.config.ai_config.model,
            "act_structure": self.config.act_structure,
        })

        # ---- 阶段 1: 预处理 ----
        logger.info("[1/5] 文本预处理...")
        self._emit("preprocess", "Preprocessing source text", 8, "清洗文本并识别章节")
        cleaned = clean_text(self.config.novel_text)
        parse_result = split_chapters(cleaned)
        logger.info(f"  检测到 {parse_result.total_chapters} 章")
        for w in parse_result.parse_warnings:
            logger.warning(f"  ⚠ {w}")
        self._write_artifact("analysis.json", {
            "char_count": len(self.config.novel_text),
            "cleaned_char_count": len(cleaned),
            "total_chapters": parse_result.total_chapters,
            "detected_format": parse_result.detected_format,
            "warnings": parse_result.parse_warnings,
            "segments": [
                {
                    "index": seg.index,
                    "title": seg.title,
                    "type": seg.section_type,
                    "char_count": len(seg.content),
                    "token_estimate": count_tokens(seg.content),
                }
                for seg in parse_result.segments
            ],
        })
        self._emit("preprocess", "Preprocessing complete", 18, f"识别到 {parse_result.total_chapters} 个章节/段落")

        # ---- 阶段 2: 角色提取 ----
        if not self.config.skip_character_extraction:
            logger.info("[2/5] 角色提取...")
            self._emit("characters", "Extracting characters", 22, "提取角色与关系")
            self._characters = await self._extract_characters(parse_result)
            logger.info(f"  提取到 {len(self._characters)} 个角色")
            self._write_artifact("characters.json", [
                c.model_dump(mode="json", exclude_none=True)
                for c in self._characters
            ])
            self._emit("characters", "Characters extracted", 34, f"提取到 {len(self._characters)} 个角色")
        else:
            self._characters = []

        # ---- 阶段 3+4: 逐章场景检测 + 节拍生成 ----
        logger.info("[3/5] 场景检测与节拍生成...")
        self._emit("generate", "Generating scenes and beats", 38, "逐章生成场景与节拍")
        chapters_data: list[dict] = []
        processable_segments = [
            seg for seg in parse_result.segments
            if seg.section_type in ("chapter", "preamble", "epilogue")
        ]
        total_segments = max(len(processable_segments), 1)
        for idx, seg in enumerate(processable_segments, start=1):
            if seg.section_type not in ("chapter", "preamble", "epilogue"):
                continue
            logger.info(f"  处理: {seg.title}")
            progress = 38 + int(idx / total_segments * 34)
            self._emit("generate", "Processing chapter", progress, f"{idx}/{total_segments}: {seg.title[:40]}")
            chapter_data = await self._process_chapter(seg)
            chapters_data.append(chapter_data)
            self._write_artifact(f"chapter_{seg.index:03d}.json", chapter_data)
        self._write_artifact("chapters_raw.json", chapters_data)

        # ---- 阶段 5: 组装 ----
        logger.info("[4/5] 组装剧本结构...")
        self._emit("assemble", "Assembling script", 76, "组装完整剧本结构")
        script = self._assemble_script(parse_result, chapters_data)
        self._write_artifact("draft_script.json", script.model_dump(mode="json", exclude_none=True))

        # ---- 阶段 6: 校验 ----
        logger.info("[5/5] Schema 校验...")
        self._emit("validate", "Validating script", 88, "运行 Schema 和一致性校验")
        report = validate_script(script)
        logger.info(f"  {report.summary()}")
        self._write_artifact("validation_report.json", self._report_to_dict(report))
        self._emit("validate", "Validation complete", 94, report.summary())

        # ---- 输出 ----
        if self.config.output_path:
            self._write_yaml(script, self.config.output_path)
            logger.info(f"  剧本已写入: {self.config.output_path}")
            self._emit("export", "YAML exported", 98, f"输出文件: {self.config.output_path}")

        logger.info("转换完成 ✅")
        self._emit("completed", "Agent job completed", 100, "转换完成")
        return script, report

    # ============================================================
    # 私有方法 — 各阶段实现
    # ============================================================

    async def _extract_characters(self, parse_result: ParseResult) -> list[Character]:
        """全局角色提取。

        策略：
        - 短篇小说：取前 N 章全文发送
        - 长篇小说：取前几章 + 角色密集章节采样，且限制输入大小
        """
        prompt = self._load_prompt("character_extraction.md")

        # 取前部分文本用于角色提取
        sample_text = '\n\n'.join(
            seg.content for seg in parse_result.segments[:10]
            if seg.section_type == "chapter"
        )

        # 字符提取只需 20K tokens 即可覆盖大部分角色
        max_input_tokens = 30_000
        if count_tokens(sample_text) > max_input_tokens:
            sample_text = sample_text[:int(max_input_tokens * 1.2)]
            # 确保截断在句子边界
            last_period = max(sample_text.rfind('。'), sample_text.rfind('\n'))
            if last_period > 0:
                sample_text = sample_text[:last_period + 1]

        # 角色提取需要较大输出空间
        saved_max_tokens = self.config.ai_config.max_tokens
        self.config.ai_config.max_tokens = 8192

        try:
            response = await self.client.chat(
                system_prompt=prompt,
                user_message=f"请从以下小说文本中提取所有角色：\n\n{sample_text}",
                json_mode=True,
            )
        finally:
            self.config.ai_config.max_tokens = saved_max_tokens

        if response.parsed_json and "characters" in response.parsed_json:
            chars = []
            for cdata in response.parsed_json["characters"]:
                try:
                    chars.append(Character(**cdata))
                except Exception as e:
                    logger.warning(f"角色解析跳过: {cdata.get('name', '?')} — {e}")
            return chars

        return []

    async def _process_chapter(self, seg: ChapterSegment) -> dict:
        """处理单章：场景检测 + 节拍生成。"""
        token_count = count_tokens(seg.content)
        paragraph_count = len(seg.content.split('\n\n'))
        logger.info(f"    章节 '{seg.title[:20]}' — {token_count} tokens, {paragraph_count} 段落")

        # 自动分段策略（针对 DeepSeek 8K 输出上限优化）：
        # 每个段落平均产生 2-3 条 beat，每条 beat 约 100-200 JSON 字符
        # 所以 15 段 ≈ 45 条 beat ≈ 9000+ JSON 字符，接近输出上限
        # 保守起见，超过 15 段或 20K token 就分段
        need_chunk = (
            token_count > 10_000
            or paragraph_count > 10
        )

        if not need_chunk:
            return await self._process_chapter_single(seg)
        else:
            logger.info(f"    自动分段处理（{token_count} tokens, {paragraph_count} 段）")
            return await self._process_chapter_chunked(seg)

    async def _process_chapter_single(self, seg: ChapterSegment) -> dict:
        """单章内容不超标，一次性处理。"""
        prompt = self._load_prompt("beat_generation.md")
        user_msg = self._build_chapter_message(seg)

        try:
            response = await self.client.chat(
                system_prompt=prompt,
                user_message=user_msg,
                json_mode=True,
            )
        except Exception as e:
            logger.warning(f"章节 '{seg.title}' 处理失败: {e}，返回空数据")
            return {
                "chapter_index": seg.index,
                "chapter_title": seg.title,
                "section_type": seg.section_type,
                "raw": {},
            }

        return {
            "chapter_index": seg.index,
            "chapter_title": seg.title,
            "section_type": seg.section_type,
            "raw": response.parsed_json or {},
        }

    async def _process_chapter_chunked(self, seg: ChapterSegment) -> dict:
        """分段处理长章节。

        策略：
        1. 第一块：AI 输出完整场景数据（scene_id, heading, setting + beats）
        2. 后续块：仅输出 beats，追加到场景中
        3. 合并所有 beats，用第一块的场景元数据组装
        """
        CHUNK_TOKENS = 6000  # 留足输出余量
        chunks = split_text_by_tokens(seg.content, CHUNK_TOKENS)
        all_beats: list[dict] = []
        scene_meta: dict = {}
        prev_summary = ""

        # 构建角色表文本（所有 chunk 共用）
        char_list = "\n".join(
            f"- {c.id}: {c.name}" + (f" (别名: {', '.join(c.aliases)})" if c.aliases else "")
            for c in self._characters
        ) if self._characters else ""

        for i, chunk in enumerate(chunks):
            is_first = (i == 0)
            prompt = self._load_prompt("beat_generation.md")
            if char_list:
                prompt += f"\n\n# 可用角色表（必须使用这些 ID）\n{char_list}"

            context = f"[前情提要]\n{prev_summary}\n\n" if prev_summary else ""
            if is_first:
                instruction = "是第一段，请输出完整 JSON（scene_id, heading, setting, characters_present, beats）。"
            else:
                instruction = "是续段，只输出 beats 数组即可。"

            try:
                response = await self.client.chat(
                    system_prompt=prompt,
                    user_message=(
                        f"章节 {seg.title}，第 {i+1}/{len(chunks)} 段{instruction}\n\n"
                        f"{context}{chunk}"
                    ),
                    json_mode=True,
                )
            except Exception as e:
                logger.warning(f"    第 {i+1}/{len(chunks)} 段处理失败: {e}，跳过继续")
                prev_summary = f"(上一段处理失败)"
                continue

            if response.parsed_json:
                data = response.parsed_json
                # AI 可能返回数组（裸 beats）或对象（含 scene 元数据）
                if isinstance(data, list):
                    beats = data
                else:
                    if is_first and not scene_meta:
                        scene_meta = {
                            "scene_id": data.get("scene_id", f"ch{seg.index}_s1"),
                            "heading": data.get("heading", {}),
                            "setting": data.get("setting", ""),
                            "characters_present": data.get("characters_present", []),
                        }
                    beats = data.get("beats", [])
                all_beats.extend(beats)
                prev_summary = self._summarize_beats(beats)

        # 补全缺失的 scene_id
        if not scene_meta.get("scene_id"):
            scene_meta["scene_id"] = f"ch{seg.index}_s1"

        return {
            "chapter_index": seg.index,
            "chapter_title": seg.title,
            "section_type": seg.section_type,
            "raw": {
                "scene_id": scene_meta.get("scene_id", f"ch{seg.index}_s1"),
                "heading": scene_meta.get("heading", {}),
                "setting": scene_meta.get("setting", ""),
                "characters_present": scene_meta.get("characters_present", []),
                "beats": all_beats,
            },
        }

    def _assemble_script(
        self,
        parse_result: ParseResult,
        chapters_data: list[dict],
    ) -> Script:
        """将各章转换结果组装为完整 Script 对象。"""
        # 使用 merge_scene_data 转换原始数据
        chapters = merge_scene_data(chapters_data, self._characters)

        # 按三幕分配章节
        acts = self._distribute_acts(chapters)

        return Script(
            meta=MetaInfo(
                title=self.config.novel_title or "未命名剧本",
                source_title=self.config.novel_title or "未知原著",
                source_author=self.config.novel_author or "未知作者",
                generated_by=GeneratedBy(
                    tool="AI小说转剧本工具",
                    model=self.config.ai_config.model,
                ),
            ),
            characters=self._characters,
            structure=Structure(acts=acts),
            notes=[
                Note(
                    type=NoteType.ADAPTATION_NOTE,
                    content=(
                        f"由 AI 自动生成。原著共 {parse_result.total_chapters} 章，"
                        f"采用 {self.config.act_structure} 结构。"
                        f"请编剧本人在此基础上进一步打磨。"
                    ),
                )
            ],
        )

    def _distribute_acts(self, chapters: list[Chapter]) -> list[Act]:
        """按幕结构分配章节。

        默认按 25% / 50% / 25% 比例分配到三幕。
        """
        n = len(chapters)
        if self.config.act_structure == "三幕":
            splits = [int(n * 0.25), int(n * 0.75)]
            act_titles = ["建置", "对抗", "解决"]
        elif self.config.act_structure == "四幕":
            splits = [int(n * 0.25), int(n * 0.5), int(n * 0.75)]
            act_titles = ["建置", "发展", "转折", "解决"]
        elif self.config.act_structure == "五幕":
            splits = [int(n * 0.2), int(n * 0.4), int(n * 0.6), int(n * 0.8)]
            act_titles = ["建置", "上升", "中点", "下降", "解决"]
        else:
            splits = [int(n * 0.25), int(n * 0.75)]
            act_titles = ["建置", "对抗", "解决"]

        acts: list[Act] = []
        prev = 0
        for i, split_point in enumerate(splits + [n]):
            act_chapters = chapters[prev:split_point]
            prev = split_point
            if not act_chapters:
                continue  # 跳过空幕
            acts.append(Act(
                act_number=len(acts) + 1,
                act_title=act_titles[i] if i < len(act_titles) else f"第{len(acts)+1}幕",
                chapters=act_chapters,
            ))

        # 如果最终无幕，至少保留一个
        if not acts:
            acts.append(Act(act_number=1, act_title="正文", chapters=chapters))

        return acts

    # ============================================================
    # 辅助方法
    # ============================================================

    def _load_prompt(self, filename: str) -> str:
        """加载 Prompt 模板文件。"""
        prompt_path = self.config.prompts_dir / filename
        if prompt_path.exists():
            return prompt_path.read_text(encoding="utf-8")
        logger.warning(f"Prompt 文件缺失: {prompt_path}")
        return ""

    def _emit(self, stage: str, event: str, progress: int, message: str) -> None:
        if self._progress_callback:
            self._progress_callback({
                "stage": stage,
                "event": event,
                "progress": max(0, min(100, progress)),
                "message": message,
            })

    def _write_artifact(self, filename: str, data) -> None:
        if not self.config.artifact_dir:
            return
        self.config.artifact_dir.mkdir(parents=True, exist_ok=True)
        path = self.config.artifact_dir / filename
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @staticmethod
    def _report_to_dict(report: ValidationReport) -> dict:
        return {
            "is_valid": report.is_valid,
            "summary": report.summary(),
            "error_count": len(report.errors),
            "warning_count": len(report.warnings),
            "issues": [
                {
                    "rule": issue.rule_id,
                    "severity": issue.severity.value,
                    "message": issue.message,
                    "location": issue.location,
                }
                for issue in report.issues
            ],
        }

    def _build_chapter_message(self, seg: ChapterSegment) -> str:
        """构建发送给 AI 的章节处理消息。"""
        char_list = "\n".join(
            f"- {c.id}: {c.name}" + (f" (别名: {', '.join(c.aliases)})" if c.aliases else "")
            for c in self._characters
        ) if self._characters else "(角色表为空，请直接从文本识别)"

        return (
            f"# 角色表\n{char_list}\n\n"
            f"# 章节: {seg.title}\n\n"
            f"{seg.content}"
        )

    @staticmethod
    def _summarize_beats(beats: list[dict]) -> str:
        """对节拍列表做简短摘要，用于分段处理的上下文传递。"""
        if not beats:
            return ""
        dialogue_beats = [b for b in beats if b.get("type") == "dialogue"]
        action_beats = [b for b in beats if b.get("type") == "action"]
        return (
            f"本段共 {len(beats)} 个节拍，"
            f"其中对白 {len(dialogue_beats)} 条，动作 {len(action_beats)} 个。"
            f"最后一条: {beats[-1].get('content', '')[:100]}..."
        )

    @staticmethod
    def _write_yaml(script: Script, path: Path) -> None:
        """将 Script 对象序列化为 YAML 并写入文件。"""
        from ruamel.yaml import YAML

        yaml = YAML()
        yaml.indent(mapping=2, sequence=4, offset=2)
        yaml.width = 120
        yaml.allow_unicode = True

        # 转换为字典（mode='json' 确保枚举转字符串，去除 null 字段）
        data = script.model_dump(mode="json", exclude_none=True)
        data = _strip_empty(data)

        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(data, f)


def _strip_empty(obj):
    """递归去除空列表、空字符串和 null 值。"""
    if isinstance(obj, dict):
        return {
            k: _strip_empty(v)
            for k, v in obj.items()
            if v is not None and v != "" and v != []
        }
    elif isinstance(obj, list):
        return [_strip_empty(v) for v in obj if v is not None and v != "" and v != []]
    return obj
