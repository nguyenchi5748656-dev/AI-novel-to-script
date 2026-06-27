"""FastAPI Web 服务 — AI 小说转剧本工具前端后端。"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from src.parser import clean_text, split_chapters, extract_dialogue_candidates
from src.ai.client import count_tokens, AIConfig
from src.utils.token_counter import estimate_tokens, suggest_segment_strategy
from src.converter.orchestrator import ConvertConfig, ConversionOrchestrator
from src.schema.models import Script
from src.schema.validator import validate_script

app = FastAPI(title="AI 小说转剧本工具", version="0.1.0")

# 静态文件
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# 上传和输出目录
UPLOAD_DIR = Path("output/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 页面
# ============================================================

@app.get("/", response_class=HTMLResponse)
async def index():
    """返回前端页面。"""
    template_path = Path(__file__).parent / "templates" / "index.html"
    return template_path.read_text(encoding="utf-8")


# ============================================================
# API: 分析小说
# ============================================================

@app.post("/api/analyze")
async def api_analyze(file: UploadFile = File(...)):
    """分析小说文本，不需要 AI。"""
    text = (await file.read()).decode("utf-8")

    cleaned = clean_text(text)
    parse_result = split_chapters(cleaned)
    dialogues = extract_dialogue_candidates(cleaned)
    tokens = estimate_tokens(cleaned)
    strategy = suggest_segment_strategy(tokens)

    chapters = []
    for seg in parse_result.segments:
        chapters.append({
            "index": seg.index,
            "title": seg.title[:40],
            "type": seg.section_type,
            "char_count": len(seg.content),
            "token_estimate": estimate_tokens(seg.content),
        })

    return {
        "filename": file.filename,
        "char_count": len(text),
        "cleaned_char_count": len(cleaned),
        "token_estimate": tokens,
        "detected_format": parse_result.detected_format,
        "total_chapters": parse_result.total_chapters,
        "strategy": strategy["strategy"],
        "segments": strategy["segments"],
        "dialogue_count": len(dialogues),
        "chapters": chapters[:50],  # 最多展示 50 章
        "warnings": parse_result.parse_warnings,
    }


# ============================================================
# API: 转换
# ============================================================

@app.post("/api/convert")
async def api_convert(
    file: UploadFile = File(...),
    provider: str = Form("deepseek"),
    model: str = Form("deepseek-chat"),
    api_key: str = Form(""),
    act_structure: str = Form("三幕"),
    title: str = Form(""),
    author: str = Form(""),
):
    """执行完整小说→剧本转换。"""
    text = (await file.read()).decode("utf-8")

    # 保存上传文件
    save_path = UPLOAD_DIR / file.filename
    save_path.write_text(text, encoding="utf-8")

    yaml_path = OUTPUT_DIR / f"{save_path.stem}_剧本.yaml"

    config = ConvertConfig(
        novel_text=text,
        novel_title=title or file.filename.rsplit(".", 1)[0],
        novel_author=author or "未知作者",
        ai_config=AIConfig(
            provider=provider,
            model=model,
            api_key=api_key or None,
        ),
        act_structure=act_structure,
        output_path=yaml_path,
    )

    orchestrator = ConversionOrchestrator(config)
    script, report = await orchestrator.run()

    characters_data = [
        {
            "id": c.id,
            "name": c.name,
            "aliases": c.aliases,
            "description": c.description[:100],
            "archetype": c.archetype,
            "gender": c.gender,
        }
        for c in script.characters
    ]

    return {
        "stats": {
            "character_count": len(script.characters),
            "act_count": len(script.structure.acts),
            "scene_count": script.total_scenes(),
            "beat_count": script.total_beats(),
            "beat_distribution": script.beat_type_stats(),
        },
        "characters": characters_data,
        "meta": {
            "title": script.meta.title,
            "source_title": script.meta.source_title,
            "source_author": script.meta.source_author,
            "model": script.meta.generated_by.model,
        },
        "validation": {
            "is_valid": report.is_valid,
            "summary": report.summary(),
            "error_count": len(report.errors),
            "warning_count": len(report.warnings),
            "errors": [{"rule": e.rule_id, "message": e.message, "location": e.location} for e in report.errors],
            "warnings": [{"rule": w.rule_id, "message": w.message, "location": w.location} for w in report.warnings[:20]],
        },
        "yaml_path": str(yaml_path),
        "yaml_content": yaml_path.read_text(encoding="utf-8") if yaml_path.exists() else "",
        "has_yaml": yaml_path.exists(),
    }


# ============================================================
# API: 校验
# ============================================================

@app.post("/api/validate")
async def api_validate(file: UploadFile = File(...)):
    """校验已有剧本 YAML。"""
    import io
    from ruamel.yaml import YAML

    content = (await file.read()).decode("utf-8")

    yaml = YAML(typ="safe")
    data = yaml.load(io.StringIO(content))

    if data is None:
        return {
            "is_valid": False,
            "summary": "YAML 文件为空或格式不正确",
            "errors": [{"rule": "PARSE", "message": "无法解析 YAML"}],
            "warnings": [],
        }

    try:
        script = Script(**data)
    except Exception as e:
        return {
            "is_valid": False,
            "summary": f"数据模型解析失败: {e}",
            "errors": [{"rule": "MODEL", "message": str(e)}],
            "warnings": [],
        }

    report = validate_script(script)
    return {
        "is_valid": report.is_valid,
        "summary": report.summary(),
        "error_count": len(report.errors),
        "warning_count": len(report.warnings),
        "errors": [{"rule": e.rule_id, "message": e.message, "location": e.location} for e in report.errors],
        "warnings": [{"rule": w.rule_id, "message": w.message, "location": w.location} for w in report.warnings[:20]],
        "stats": {
            "character_count": len(script.characters),
            "scene_count": script.total_scenes(),
            "beat_count": script.total_beats(),
        },
    }


# ============================================================
# API: 下载
# ============================================================

@app.get("/api/download")
async def api_download(path: str = ""):
    """下载生成的 YAML 文件。"""
    file_path = Path(path)
    if not file_path.exists():
        return {"error": "文件不存在"}
    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type="text/yaml",
    )
