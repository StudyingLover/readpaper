import { backendUrl } from "@/app/const";
import { ReportsListResponse, ReportDetailResponse, TaskStatusResponse, TaskSubmitResponse, TasksListResponse } from "@/types/paper";

// 获取报告列表
export async function getReports(
  limit: number = 50,
  offset: number = 0
): Promise<ReportsListResponse> {
  const res = await fetch(
    `${backendUrl}/reports?limit=${limit}&offset=${offset}`,
    { cache: "no-store" }
  );
  if (!res.ok) {
    throw new Error("Failed to fetch reports");
  }
  return res.json();
}

// 获取所有任务列表
export async function getTasks(
  limit: number = 50,
  offset: number = 0
): Promise<TasksListResponse> {
  const res = await fetch(
    `${backendUrl}/tasks?limit=${limit}&offset=${offset}`,
    { cache: "no-store" }
  );
  if (!res.ok) {
    throw new Error("Failed to fetch tasks");
  }
  return res.json();
}

// 获取报告详情
export async function getReport(taskId: string): Promise<ReportDetailResponse> {
  const res = await fetch(
    `${backendUrl}/report/${taskId}`,
    { cache: "no-store" }
  );
  if (!res.ok) {
    throw new Error("Failed to fetch report");
  }
  return res.json();
}

// 获取任务状态
export async function getTaskStatus(taskId: string): Promise<TaskStatusResponse> {
  const res = await fetch(
    `${backendUrl}/status/${taskId}`,
    { cache: "no-store" }
  );
  if (!res.ok) {
    throw new Error("Failed to fetch task status");
  }
  return res.json();
}

// 提交论文任务 (ArXiv ID 或 PDF URL)
export async function submitTask(
  sourceType: "arxiv_id" | "pdf_url",
  sourceValue: string
): Promise<TaskSubmitResponse> {
  const formData = new FormData();
  formData.append("source_type", sourceType);
  formData.append("source_value", sourceValue);

  const res = await fetch(`${backendUrl}/submit`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    throw new Error("Failed to submit task");
  }
  return res.json();
}

// 提交 PDF 文件上传
export async function submitPdfTask(file: File): Promise<TaskSubmitResponse> {
  const formData = new FormData();
  formData.append("source_type", "pdf_upload");
  formData.append("file", file);

  const res = await fetch(`${backendUrl}/submit`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    throw new Error("Failed to submit task");
  }
  return res.json();
}

// 删除任务
export async function deleteTask(taskId: string): Promise<void> {
  const res = await fetch(`${backendUrl}/task/${taskId}`, {
    method: "DELETE",
  });
  if (!res.ok) {
    throw new Error("Failed to delete task");
  }
}
