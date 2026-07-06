"""FastAPI Web 服务 — AI 小说转剧本工具前端后端。"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Optional

from fastapi import Body, FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from src.parser import clean_text, split_chapters, extract_dialogue_candidates
from src.agent.planner import AgentPlanner, PlannerInput
from src.agent.session import AgentSessionRegistry
from src.agent.state import AgentStatus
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
JOB_DIR = OUTPUT_DIR / "jobs"
JOB_DIR.mkdir(parents=True, exist_ok=True)
jobs = AgentSessionRegistry(JOB_DIR)
planner = AgentPlanner()


# ============================================================
# 页面
# ============================================================

VUE_DIST = Path(__file__).parent.parent.parent / "frontend" / "dist"

# 如果 Vue dist 存在，挂载为静态文件
if VUE_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(VUE_DIST / "assets")), name="vue_assets")


@app.get("/", response_class=HTMLResponse)
async def index():
    """返回前端页面。优先使用 Vue 构建产物，否则返回旧 HTML。"""
    vue_index = VUE_DIST / "index.html"
    if vue_index.exists():
        return vue_index.read_text(encoding="utf-8")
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
    """Backward-compatible conversion endpoint; creates an Agent job."""
    return await _create_agent_job(file, provider, model, api_key, act_structure, title, author)


@app.post("/api/jobs")
async def api_create_job(
    file: UploadFile = File(...),
    provider: str = Form("deepseek"),
    model: str = Form("deepseek-chat"),
    api_key: str = Form(""),
    act_structure: str = Form("三幕"),
    title: str = Form(""),
    author: str = Form(""),
):
    """Create a professional Agent job for novel-to-script conversion."""
    return await _create_agent_job(file, provider, model, api_key, act_structure, title, author)


async def _create_agent_job(
    file: UploadFile,
    provider: str,
    model: str,
    api_key: str,
    act_structure: str,
    title: str,
    author: str,
):
    text = (await file.read()).decode("utf-8")
    original_name = Path(file.filename or "novel.txt").name
    job = jobs.create()
    job.status = AgentStatus.RUNNING
    job.emit("created", "Conversion job created", 1, f"任务 {job.id} 已创建")

    plan = planner.build_plan(PlannerInput(
        filename=original_name,
        title=title,
        author=author,
        act_structure=act_structure,
    ))
    job.set_plan(plan)

    asyncio.create_task(_run_convert_job(
        job_id=job.id,
        text=text,
        filename=original_name,
        provider=provider,
        model=model,
        api_key=api_key,
        act_structure=act_structure,
        title=title,
        author=author,
    ))

    return {
        "job_id": job.id,
        "status": job.status.value,
        "plan": plan.to_dict(),
        "events_url": f"/api/jobs/{job.id}/events",
        "status_url": f"/api/jobs/{job.id}",
    }


async def _run_convert_job(
    *,
    job_id: str,
    text: str,
    filename: str,
    provider: str,
    model: str,
    api_key: str,
    act_structure: str,
    title: str,
    author: str,
) -> None:
    job = jobs.get(job_id)
    if not job:
        return
    job.status = AgentStatus.RUNNING

    save_path = UPLOAD_DIR / f"{job_id}_{filename}"
    save_path.write_text(text, encoding="utf-8")
    job.emit("upload", "Source file saved", 4, f"源文件已保存: {save_path.name}")
    job.complete_step("upload", [save_path.name])

    yaml_path = OUTPUT_DIR / f"{save_path.stem}_剧本.yaml"
    job.yaml_path = str(yaml_path)

    config = ConvertConfig(
        novel_text=text,
        novel_title=title or filename.rsplit(".", 1)[0],
        novel_author=author or "未知作者",
        ai_config=AIConfig(
            provider=provider,
            model=model,
            api_key=api_key or None,
        ),
        act_structure=act_structure,
        output_path=yaml_path,
        artifact_dir=job.artifact_dir,
    )

    try:
        orchestrator = ConversionOrchestrator(config)
        orchestrator.set_progress_callback(lambda payload: _handle_agent_progress(job, payload))
        script, report = await orchestrator.run()
        repair_report = {
            "enabled": False,
            "max_rounds": 3,
            "rounds": [],
            "reason": "repair prompt loop is reserved for the next Agent phase",
            "validation_valid": report.is_valid,
            "error_count": len(report.errors),
            "warning_count": len(report.warnings),
        }
        job.write_artifact("repair_attempts.json", repair_report)
        job.emit("repair", "Repair loop reserved", 96, "自动修复循环入口已记录")
        job.complete_step("repair", ["repair_attempts.json"])
        job.result = _convert_result_payload(script, report, yaml_path)
        job.status = AgentStatus.COMPLETED
        job.complete_step("export", [Path(yaml_path).name])
        job.emit("completed", "Job completed", 100, "Agent 工作流完成")
    except Exception as e:
        job.fail(str(e))


def _convert_result_payload(script: Script, report, yaml_path: Path) -> dict:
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


def _handle_agent_progress(job, payload: dict) -> None:
    stage = payload.get("stage", "running")
    event = payload.get("event", "Progress")
    progress = payload.get("progress", job.progress)
    message = payload.get("message", "")

    if stage == "assemble":
        job.complete_step("generate", ["chapters_raw.json"])
    elif stage == "validate":
        job.complete_step("assemble", ["draft_script.json"])
    elif stage == "export":
        job.complete_step("validate", ["validation_report.json"])

    job.emit(stage, event, progress, message)

    if event == "Preprocessing complete":
        job.complete_step("preprocess", ["analysis.json"])
    elif event == "Characters extracted":
        job.complete_step("characters", ["characters.json"])
    elif event == "Validation complete":
        job.complete_step("validate", ["validation_report.json"])
    elif event == "YAML exported":
        job.complete_step("export", [Path(job.yaml_path).name])


@app.get("/api/jobs/{job_id}")
async def api_job_status(job_id: str):
    job = jobs.get(job_id)
    if not job:
        return {"error": "job not found"}
    return job.to_dict()


@app.get("/api/jobs/{job_id}/artifacts")
async def api_job_artifacts(job_id: str):
    job = jobs.get(job_id)
    if not job:
        return {"error": "job not found"}
    return {"job_id": job.id, "artifacts": job.artifacts()}


@app.post("/api/jobs/{job_id}/approve")
async def api_job_approve(job_id: str, payload: Optional[dict] = Body(default=None)):
    job = jobs.get(job_id)
    if not job:
        return {"error": "job not found"}
    job.approve(payload or {})
    return job.to_dict()


@app.post("/api/jobs/{job_id}/revise")
async def api_job_revise(job_id: str, payload: Optional[dict] = Body(default=None)):
    job = jobs.get(job_id)
    if not job:
        return {"error": "job not found"}
    payload = payload or {}
    instruction = payload.get("instruction") or "用户请求修订"
    job.revise(instruction, payload)
    return job.to_dict()


@app.get("/api/jobs/{job_id}/events")
async def api_job_events(job_id: str):
    job = jobs.get(job_id)
    if not job:
        async def missing():
            yield "event: error\ndata: {\"error\":\"job not found\"}\n\n"
        return StreamingResponse(missing(), media_type="text/event-stream")

    async def event_stream():
        index = 0
        while True:
            while index < len(job.events):
                event = job.events[index]
                index += 1
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            if job.status in (AgentStatus.COMPLETED, AgentStatus.FAILED, AgentStatus.CANCELLED):
                yield f"data: {json.dumps(job.to_dict(), ensure_ascii=False)}\n\n"
                break
            await asyncio.sleep(0.8)

    return StreamingResponse(event_stream(), media_type="text/event-stream")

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


@app.get("/{full_path:path}", response_class=HTMLResponse)
async def spa_fallback(full_path: str):
    """Return the Vue entry for client-side routes such as /app."""
    if full_path.startswith(("api/", "static/", "assets/")):
        return HTMLResponse("Not found", status_code=404)

    vue_index = VUE_DIST / "index.html"
    if vue_index.exists():
        return vue_index.read_text(encoding="utf-8")

    template_path = Path(__file__).parent / "templates" / "index.html"
    return template_path.read_text(encoding="utf-8")
