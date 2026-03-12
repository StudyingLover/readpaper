"""
数据模型定义
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CACHED = "cached"


class SourceType(str, Enum):
    ARXIV_ID = "arxiv_id"
    PDF_URL = "pdf_url"
    PDF_UPLOAD = "pdf_upload"


class TaskSubmitRequest(BaseModel):
    """任务提交请求"""
    source_type: Literal["arxiv_id", "pdf_url", "pdf_upload"]
    source_value: Optional[str] = Field(None, description="arxiv ID 或 PDF URL")
    # pdf_upload 时使用文件上传


class TaskSubmitResponse(BaseModel):
    """任务提交响应"""
    task_id: str
    status: str
    message: str


class TaskStatusResponse(BaseModel):
    """任务状态响应"""
    task_id: str
    status: TaskStatus
    progress: int = 0
    current_step: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    completed_at: Optional[str] = None


class ReportResponse(BaseModel):
    """报告响应"""
    task_id: str
    status: TaskStatus
    title: Optional[str] = None
    keywords: Optional[str] = None
    prerequisites: Optional[str] = None
    tldr: Optional[str] = None
    implementation: Optional[str] = None
    reusable_techniques: Optional[str] = None
    report_content: Optional[str] = None
