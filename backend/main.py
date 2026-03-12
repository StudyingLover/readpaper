"""
FastAPI 后端服务
"""
import hashlib
import json
import os
import shutil
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from database import (
    init_db,
    create_task,
    update_task_status,
    update_task_report_info,
    update_task_timestamp,
    get_task,
    get_task_by_hash,
    get_report as db_get_report,
    save_report,
    save_cache,
    get_cache,
    get_report_list,
    get_report_count,
    get_all_tasks,
    get_all_tasks_count,
    delete_task
)
from models import (
    TaskSubmitResponse,
    TaskStatusResponse,
    ReportResponse,
    TaskStatus,
    SourceType
)
from processor import (
    download_pdf_from_url,
    download_pdf_from_arxiv,
    get_file_hash,
    process_paper
)

# 初始化数据库
init_db()

app = FastAPI(title="论文阅读助手 API", version="1.0.0")

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 临时文件目录
TEMP_DIR = os.path.join(os.path.dirname(__file__), "..", "temp")
os.makedirs(TEMP_DIR, exist_ok=True)


def update_task_progress(task_id: str, progress: int, status: str = "processing"):
    """更新任务进度"""
    update_task_status(task_id, status, progress=progress)


def run_full_task_in_background(task_id: str, source_type: str, source_value: str, task_temp_dir: str):
    """在后台运行完整任务（下载 + 处理）"""
    try:
        update_task_status(task_id, "processing", progress=0, current_step="正在下载论文...")

        pdf_path = ""

        if source_type == "arxiv_id":
            # 从 ArXiv 下载
            pdf_path = download_pdf_from_arxiv(source_value, task_temp_dir)

        elif source_type == "pdf_url":
            # 从 URL 下载
            import requests
            response = requests.get(source_value, timeout=120)
            response.raise_for_status()
            pdf_path = os.path.join(task_temp_dir, "input.pdf")
            with open(pdf_path, "wb") as f:
                f.write(response.content)

        elif source_type == "pdf_upload":
            # 上传的文件已经在 task_temp_dir 中
            # 需要从临时目录找到 PDF 文件
            pdf_files = list(Path(task_temp_dir).glob("*.pdf"))
            if pdf_files:
                pdf_path = str(pdf_files[0])
            else:
                raise Exception("未找到上传的 PDF 文件")

        if not pdf_path or not os.path.exists(pdf_path):
            raise Exception("PDF 文件不存在")

        # 计算 PDF hash
        pdf_hash = get_file_hash(pdf_path)

        # 检查缓存
        cached = get_cache(pdf_hash)
        if cached:
            print(f"找到缓存，直接返回结果: {task_id}")
            original_task_id = cached.get("task_id")
            title = cached.get("title") or "Cached Report"
            keywords = cached.get("keywords") or ""
            tldr = cached.get("tldr") or ""
            report_data = {
                "title": title,
                "keywords": keywords,
                "prerequisites": cached.get("prerequisites") or "",
                "tldr": tldr,
                "implementation": cached.get("implementation") or "",
                "reusable_techniques": cached.get("reusable_techniques") or "",
                "report_content": cached.get("report_content") or ""
            }
            save_report(task_id, report_data)
            # 更新任务的报告信息
            update_task_report_info(task_id, title, keywords, tldr)
            # 更新原任务的时间戳，让它排到最前面
            update_task_timestamp(original_task_id)
            # 设置状态为cached，current_step存储原任务ID供前端跳转
            update_task_status(task_id, "cached", progress=100, current_step=original_task_id)

            # 延迟30秒后删除任务，让前端有时间完成轮询
            def delayed_delete():
                import time
                time.sleep(30)
                delete_task(task_id)
                if os.path.exists(task_temp_dir):
                    shutil.rmtree(task_temp_dir, ignore_errors=True)

            threading.Thread(target=delayed_delete, daemon=True).start()
            return

        # 更新状态
        update_task_status(task_id, "processing", pdf_hash=pdf_hash)

        # 处理论文
        def progress_callback(progress: int, current_step: str):
            if current_step == "完成":
                update_task_status(task_id, "completed", progress=100, current_step="完成")
            else:
                update_task_status(task_id, "processing", progress=progress, current_step=current_step)

        report_data = process_paper(pdf_path, task_id, progress_callback)

        # 保存报告
        save_report(task_id, report_data)

        # 保存缓存
        save_cache(pdf_hash, task_id, report_data)

    except Exception as e:
        print(f"任务 {task_id} 失败: {e}")
        update_task_status(task_id, "failed", error_message=str(e))


def run_task_in_background(task_id: str, pdf_path: str, pdf_hash: str):
    """在后台运行任务"""
    try:
        # 检查缓存
        cached = get_cache(pdf_hash)
        if cached:
            print(f"找到缓存，直接返回结果: {task_id}")
            # 将缓存的报告复制到当前任务
            title = cached.get("title") or "Cached Report"
            keywords = cached.get("keywords") or ""
            tldr = cached.get("tldr") or ""
            report_data = {
                "title": title,
                "keywords": keywords,
                "prerequisites": cached.get("prerequisites") or "",
                "tldr": tldr,
                "implementation": cached.get("implementation") or "",
                "reusable_techniques": cached.get("reusable_techniques") or "",
                "report_content": cached.get("report_content") or ""
            }
            save_report(task_id, report_data)
            # 更新任务的报告信息
            update_task_report_info(task_id, title, keywords, tldr)
            update_task_status(task_id, "completed", progress=100, current_step="完成")
            return

        # 处理论文
        def progress_callback(progress: int, current_step: str):
            if current_step == "完成":
                update_task_status(task_id, "completed", progress=100, current_step="完成")
            else:
                update_task_status(task_id, "processing", progress=progress, current_step=current_step)

        report_data = process_paper(pdf_path, task_id, progress_callback)

        # 保存报告
        save_report(task_id, report_data)

        # 保存缓存
        save_cache(pdf_hash, task_id, report_data)

    except Exception as e:
        print(f"任务 {task_id} 失败: {e}")
        update_task_status(task_id, "failed", error_message=str(e))


@app.get("/")
async def root():
    return {"message": "论文阅读助手 API", "version": "1.0.0"}


@app.post("/submit", response_model=TaskSubmitResponse)
async def submit_task(
    source_type: str = Form(...),
    source_value: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None)
):
    """
    提交论文处理任务

    支持三种输入方式：
    - arxiv_id: ArXiv 论文 ID（如 "1706.03762"）
    - pdf_url: PDF 文件的 URL
    - pdf_upload: 上传 PDF 文件

    立即返回task_id，后台处理，缓存命中时更新状态为cached
    """
    # 验证输入
    if source_type not in ["arxiv_id", "pdf_url", "pdf_upload"]:
        raise HTTPException(status_code=400, detail="无效的 source_type")

    if source_type in ["arxiv_id", "pdf_url"] and not source_value:
        raise HTTPException(status_code=400, detail="source_value 不能为空")

    if source_type == "pdf_upload" and not file:
        raise HTTPException(status_code=400, detail="必须上传 PDF 文件")

    # 创建任务ID
    task_id = str(uuid.uuid4())
    source = source_value if source_value else (file.filename if file else "")

    # 创建任务记录
    create_task(task_id, source_type, source)

    # 创建临时目录
    temp_dir = os.path.join(TEMP_DIR, task_id)
    os.makedirs(temp_dir, exist_ok=True)

    # 保存上传文件（如果有）
    if source_type == "pdf_upload" and file:
        pdf_path = os.path.join(temp_dir, file.filename)
        with open(pdf_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

    # 立即启动后台任务
    thread = threading.Thread(
        target=run_full_task_in_background,
        args=(task_id, source_type, source_value or "", temp_dir)
    )
    thread.start()

    return TaskSubmitResponse(
        task_id=task_id,
        status="pending",
        message="任务已提交，正在处理"
    )


@app.get("/status/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """获取任务状态"""
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    return TaskStatusResponse(
        task_id=task["id"],
        status=task["status"],
        progress=task["progress"],
        current_step=task.get("current_step"),
        error_message=task["error_message"],
        created_at=task["created_at"],
        updated_at=task["updated_at"],
        completed_at=task["completed_at"]
    )


@app.get("/report/{task_id}", response_model=ReportResponse)
async def get_report(task_id: str):
    """获取任务报告"""
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task["status"] != "completed":
        return ReportResponse(
            task_id=task_id,
            status=task["status"],
            title="任务尚未完成",
            keywords="",
            prerequisites="",
            tldr="",
            implementation="",
            reusable_techniques="",
            report_content=""
        )

    report = db_get_report(task_id)
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")

    return ReportResponse(
        task_id=task_id,
        status=task["status"],
        title=report["title"],
        keywords=report["keywords"],
        prerequisites=report["prerequisites"],
        tldr=report["tldr"],
        implementation=report["implementation"],
        reusable_techniques=report["reusable_techniques"],
        report_content=report["report_content"]
    )


@app.get("/download/{task_id}")
async def download_report(task_id: str):
    """下载报告文件"""
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task["status"] != "completed":
        raise HTTPException(status_code=400, detail="任务尚未完成")

    # 报告文件路径
    report_file = os.path.join(TEMP_DIR, task_id, "report.md")
    if not os.path.exists(report_file):
        raise HTTPException(status_code=404, detail="报告文件不存在")

    return FileResponse(
        report_file,
        media_type="text/markdown",
        filename=f"report_{task_id}.md"
    )


@app.get("/tasks")
async def get_tasks_list(limit: int = 50, offset: int = 0):
    """获取所有任务列表（按创建时间倒序）"""
    tasks = get_all_tasks(limit=limit, offset=offset)
    total = get_all_tasks_count()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "tasks": [
            {
                "task_id": t["id"],
                "status": t["status"],
                "progress": t["progress"],
                "current_step": t.get("current_step") or "",
                "error_message": t["error_message"],
                "source_type": t["source_type"],
                "source_value": t["source_value"],
                "title": t.get("title") or "",
                "keywords": t.get("keywords") or "",
                "tldr": t.get("tldr") or "",
                "created_at": t["created_at"],
                "completed_at": t["completed_at"]
            }
            for t in tasks
        ]
    }


@app.delete("/task/{task_id}")
async def delete_task_endpoint(task_id: str):
    """删除任务"""
    # 检查任务是否存在
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 删除任务及相关数据
    success = delete_task(task_id)
    if not success:
        raise HTTPException(status_code=500, detail="删除失败")

    # 删除临时文件
    task_temp_dir = os.path.join(TEMP_DIR, task_id)
    if os.path.exists(task_temp_dir):
        shutil.rmtree(task_temp_dir, ignore_errors=True)

    return {"message": "删除成功"}


@app.get("/reports")
async def get_reports_list(limit: int = 50, offset: int = 0):
    """获取报告列表（按完成时间倒序）"""
    reports = get_report_list(limit=limit, offset=offset)
    total = get_report_count()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "reports": [
            {
                "task_id": r["id"],
                "title": r["title"] or "未命名",
                "keywords": r["keywords"] or "",
                "tldr": r["tldr"] or "",
                "source_type": r["source_type"],
                "source_value": r["source_value"],
                "completed_at": r["completed_at"]
            }
            for r in reports
        ]
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
