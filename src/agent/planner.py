"""Agent planner for conversion workflows.

The first version is deterministic so it works without an LLM call. It creates
an explicit plan artifact and shared step IDs for the web timeline. Later this
class can call a task-planning prompt without changing the session API.
"""

from __future__ import annotations

from dataclasses import dataclass

from .state import AgentPlan, AgentStep


@dataclass
class PlannerInput:
    filename: str
    title: str = ""
    author: str = ""
    act_structure: str = "三幕"
    target_format: str = "yaml_script"
    user_goal: str = ""


class AgentPlanner:
    def build_plan(self, request: PlannerInput) -> AgentPlan:
        title = request.title or request.filename.rsplit(".", 1)[0]
        goal = request.user_goal or f"将《{title}》改编为结构化 YAML 剧本"
        strategy = (
            "先分析文本与章节，再提取角色，随后逐章生成场景与节拍，"
            "最后组装剧本、校验结构并导出 artifacts。"
        )
        steps = [
            AgentStep(
                id="upload",
                title="保存源文件",
                description="记录原文输入，建立本次 Agent 任务的 artifact 目录。",
            ),
            AgentStep(
                id="preprocess",
                title="文本分析",
                description="清洗文本、识别章节、估算 token，并输出 analysis.json。",
            ),
            AgentStep(
                id="characters",
                title="角色抽取",
                description="提取角色、别名、关系和人物定位，并输出 characters.json。",
            ),
            AgentStep(
                id="generate",
                title="场景与节拍生成",
                description="按章节生成场景、对白、动作和转场，并输出章节级 JSON。",
            ),
            AgentStep(
                id="assemble",
                title="剧本组装",
                description=f"按 {request.act_structure} 结构合并为完整 Script 对象。",
            ),
            AgentStep(
                id="validate",
                title="质量校验",
                description="运行 Schema 与一致性检查，输出 validation_report.json。",
            ),
            AgentStep(
                id="repair",
                title="自动修复预留",
                description="根据校验报告执行最多 3 轮局部修复。当前版本先记录入口。",
            ),
            AgentStep(
                id="export",
                title="导出结果",
                description="输出 YAML 剧本和本次任务的 artifacts 清单。",
            ),
        ]
        return AgentPlan(
            goal=goal,
            strategy=strategy,
            steps=steps,
            assumptions=[
                "当前版本保留原有转换质量，不改变核心生成 prompt。",
                "AgentPlanner 先使用确定性计划，后续可升级为 LLM 动态规划。",
                "自动修复循环已预留步骤，完整修复 prompt 可在下一阶段接入。",
            ],
        )
