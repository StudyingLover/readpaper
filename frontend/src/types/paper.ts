// 任务状态
export type TaskStatus = "pending" | "processing" | "completed" | "failed" | "cached";

// 报告列表项
export interface ReportListItem {
  task_id: string;
  title: string;
  keywords: string;
  tldr: string;
  source_type: string;
  source_value: string;
  completed_at: string;
}

// 报告列表响应
export interface ReportsListResponse {
  total: number;
  limit: number;
  offset: number;
  reports: ReportListItem[];
}

// 报告详情响应
export interface ReportDetailResponse {
  task_id: string;
  status: TaskStatus;
  title: string;
  keywords: string;
  prerequisites: string;
  tldr: string;
  implementation: string;
  reusable_techniques: string;
  report_content: string;
}

// 任务状态响应
export interface TaskStatusResponse {
  task_id: string;
  status: TaskStatus;
  progress: number;
  current_step: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

// 提交任务响应
export interface TaskSubmitResponse {
  task_id: string;
  status: string;
  message: string;
}

// 任务列表项
export interface TaskListItem {
  task_id: string;
  status: TaskStatus;
  progress: number;
  current_step: string;
  error_message: string | null;
  source_type: string;
  source_value: string;
  title: string;
  keywords: string;
  tldr: string;
  created_at: string;
  completed_at: string | null;
}

// 任务列表响应
export interface TasksListResponse {
  total: number;
  limit: number;
  offset: number;
  tasks: TaskListItem[];
}
