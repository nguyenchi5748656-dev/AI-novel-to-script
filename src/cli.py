"""命令行入口 —— novel2script 命令。"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# 修复 Windows 终端中文乱码 + 事件循环清理问题
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    # 用 SelectorEventLoop 替代 ProactorEventLoop，避免关闭后残留回调
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import click
from rich.console import Console
from rich.table import Table

from src.schema.validator import validate_script, ValidationReport
from src.ai.client import AIConfig, count_tokens
from src.utils.token_counter import suggest_segment_strategy

console = Console(force_terminal=False, legacy_windows=True)


@click.group()
@click.version_option(version="0.1.0", prog_name="novel2script")
def main():
    """AI 小说转剧本工具 —— 将小说文本转换为结构化 YAML 剧本。"""
    pass


@main.command()
@click.argument("novel_file", type=click.Path(exists=True))
@click.option("-o", "--output", default="剧本.yaml", help="输出 YAML 文件路径")
@click.option("-p", "--provider", default="deepseek",
              type=click.Choice(["anthropic", "openai", "deepseek"]), help="AI 提供商")
@click.option("-m", "--model", default="deepseek-chat", help="AI 模型名称")
@click.option("--api-key", default="", help="API 密钥（也可通过环境变量设置）")
@click.option("--api-base", default="", help="自定义 API 地址")
@click.option("--act-structure", default="三幕",
              type=click.Choice(["三幕", "四幕", "五幕"]), help="幕结构")
@click.option("--max-chapter-tokens", default=80000, help="单章最大 token 数")
@click.option("--title", default="", help="剧本标题（默认取自文件名）")
@click.option("--author", default="", help="原著作者")
@click.option("--dry-run", is_flag=True, help="仅分析文本，不调用 AI")
def convert(
    novel_file: str,
    output: str,
    provider: str,
    model: str,
    api_key: str,
    api_base: str,
    act_structure: str,
    max_chapter_tokens: int,
    title: str,
    author: str,
    dry_run: bool,
):
    """将小说文件转换为剧本 YAML。"""
    from src.converter.orchestrator import ConvertConfig, ConversionOrchestrator

    file_path = Path(novel_file)
    novel_text = file_path.read_text(encoding="utf-8")

    # 基本信息展示
    console.print(f"\n[bold cyan][输入文件][/] {file_path.name}")
    console.print(f"   字符数: {len(novel_text):,}")
    console.print(f"   估算 Token: {count_tokens(novel_text):,}")

    # 分段策略建议
    strategy = suggest_segment_strategy(count_tokens(novel_text))
    console.print(f"   推荐策略: [yellow]{strategy['strategy']}[/] (约 {strategy['segments']} 段)")

    if dry_run:
        console.print("\n[dim]Dry-run 模式，不执行 AI 转换。[/]")
        return

    # 执行转换
    config = ConvertConfig(
        novel_text=novel_text,
        novel_title=title or file_path.stem,
        novel_author=author,
        ai_config=AIConfig(
            provider=provider,
            model=model,
            api_key=api_key or None,
            api_base=api_base or None,
        ),
        max_chapter_tokens=max_chapter_tokens,
        act_structure=act_structure,
        output_path=Path(output),
    )

    orchestrator = ConversionOrchestrator(config)

    async def _run():
        return await orchestrator.run()

    script, report = asyncio.run(_run())

    # 结果展示
    _display_report(script, report, output)


@main.command()
@click.argument("novel_file", type=click.Path(exists=True))
@click.option("-o", "--output", default="角色表.yaml", help="输出文件路径")
@click.option("-p", "--provider", default="deepseek",
              type=click.Choice(["anthropic", "openai", "deepseek"]), help="AI 提供商")
@click.option("-m", "--model", default="deepseek-chat", help="AI 模型名称")
@click.option("--api-key", default="", help="API 密钥")
def extract_characters(novel_file: str, output: str, provider: str, model: str, api_key: str):
    """仅提取角色表，不生成完整剧本。"""
    from src.converter.orchestrator import ConvertConfig, ConversionOrchestrator
    from ruamel.yaml import YAML

    file_path = Path(novel_file)
    novel_text = file_path.read_text(encoding="utf-8")

    config = ConvertConfig(
        novel_text=novel_text,
        ai_config=AIConfig(provider=provider, model=model, api_key=api_key or None),
        output_path=Path(output),
    )

    async def _run():
        orchestrator = ConversionOrchestrator(config)
        # 只运行到角色提取阶段
        from src.parser import split_chapters, clean_text
        cleaned = clean_text(novel_text)
        parse_result = split_chapters(cleaned)
        characters = await orchestrator._extract_characters(parse_result)

        # 输出角色表
        yaml = YAML()
        yaml.indent(mapping=2, sequence=4, offset=2)
        yaml.allow_unicode = True
        chars_data = [c.model_dump(exclude_none=False) for c in characters]
        out_path = Path(output)
        with open(out_path, "w", encoding="utf-8") as f:
            yaml.dump({"characters": chars_data}, f)

        console.print(f"\n[green][OK][/] 提取到 [bold]{len(characters)}[/] 个角色，已写入 {out_path}")
        return characters

    asyncio.run(_run())


@main.command()
@click.argument("yaml_file", type=click.Path(exists=True))
def validate(yaml_file: str):
    """校验已有剧本 YAML 的结构和引用完整性。"""
    from ruamel.yaml import YAML
    from src.schema.models import Script

    file_path = Path(yaml_file)

    yaml = YAML(typ="safe")
    with open(file_path, "r", encoding="utf-8") as f:
        data = yaml.load(f)

    if data is None:
        console.print("[red][FAIL][/] YAML 文件为空或格式不正确")
        sys.exit(1)

    try:
        script = Script(**data)
    except Exception as e:
        console.print(f"[red][FAIL][/] 数据模型解析失败: {e}")
        sys.exit(1)

    report = validate_script(script)
    _display_report(script, report, str(file_path))


@main.command()
@click.argument("novel_file", type=click.Path(exists=True))
def analyze(novel_file: str):
    """分析小说文本，输出统计信息。"""
    from src.parser import split_chapters, clean_text, extract_dialogue_candidates
    from src.utils.token_counter import estimate_tokens

    file_path = Path(novel_file)
    novel_text = file_path.read_text(encoding="utf-8")

    cleaned = clean_text(novel_text)
    parse_result = split_chapters(cleaned)

    # 基本信息
    console.print(f"\n[bold cyan][文件] {file_path.name}[/]")
    console.print(f"  总字符数: {len(novel_text):,}")
    console.print(f"  清洗后字符数: {len(cleaned):,}")
    console.print(f"  估算 Token: {estimate_tokens(cleaned):,}")
    console.print(f"  检测格式: {parse_result.detected_format}")

    # 章节统计
    table = Table(title="章节列表")
    table.add_column("#", style="dim")
    table.add_column("类型")
    table.add_column("标题")
    table.add_column("字符数")
    table.add_column("Token 估算")

    for seg in parse_result.segments[:20]:
        table.add_row(
            str(seg.index),
            seg.section_type,
            seg.title[:30] + ("..." if len(seg.title) > 30 else ""),
            f"{len(seg.content):,}",
            f"{estimate_tokens(seg.content):,}",
        )

    console.print(table)

    if len(parse_result.segments) > 20:
        console.print(f"  ... 共 {len(parse_result.segments)} 个段落（仅展示前 20）")

    # 对白统计
    dialogues = extract_dialogue_candidates(cleaned)
    console.print(f"\n  预估对白数: {len(dialogues)}")

    # 策略建议
    strategy = suggest_segment_strategy(estimate_tokens(cleaned))
    console.print(f"  推荐处理策略: [yellow]{strategy['strategy']}[/]")


def _display_report(script, report: ValidationReport, output_path: str):
    """展示转换结果和校验报告。"""
    console.print(f"\n[bold][统计][/]")
    console.print(f"  角色数: {len(script.characters)}")
    console.print(f"  幕数: {len(script.structure.acts)}")
    console.print(f"  场次数: {script.total_scenes()}")
    console.print(f"  节拍数: {script.total_beats()}")

    # 节拍类型分布
    stats = script.beat_type_stats()
    console.print("  节拍分布: ", end="")
    for btype, count in stats.items():
        console.print(f"{btype}={count}", end="  ")
    console.print()

    # 校验报告
    if report.errors:
        console.print(f"\n[bold red][校验错误] ({len(report.errors)})[/]")
        for issue in report.errors:
            console.print(f"  [red]● {issue.rule_id}[/] {issue.message} ({issue.location})")
    else:
        console.print(f"\n[bold green][OK] Schema 校验通过[/]")

    if report.warnings:
        console.print(f"[bold yellow][WARN] 警告 ({len(report.warnings)})[/]")
        for issue in report.warnings[:10]:
            console.print(f"  [yellow]○ {issue.rule_id}[/] {issue.message} ({issue.location})")
        if len(report.warnings) > 10:
            console.print(f"  ... 共 {len(report.warnings)} 条警告")

    console.print(f"\n[bold green][输出] {output_path}[/]")


if __name__ == "__main__":
    main()
