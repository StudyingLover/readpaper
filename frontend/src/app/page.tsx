"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import Header from "@/components/Header";
import { getTasks, getTaskStatus, deleteTask } from "./utils";
import { TaskListItem, TaskStatus } from "@/types/paper";

function TaskCard({
  task,
  onStatusUpdate,
  onDelete,
}: {
  task: TaskListItem;
  onStatusUpdate: (
    id: string,
    status: TaskStatus,
    step?: string,
    error?: string,
  ) => void;
  onDelete: (id: string) => void;
}) {
  const [currentStatus, setCurrentStatus] = useState(task.status);
  const [currentStep, setCurrentStep] = useState(task.current_step);
  const [errorMessage, setErrorMessage] = useState(task.error_message);

  useEffect(() => {
    // 如果任务已完成或失败，停止轮询
    if (currentStatus === "completed" || currentStatus === "failed") {
      return;
    }

    // 轮询间隔
    const interval = setInterval(async () => {
      try {
        const status = await getTaskStatus(task.task_id);
        setCurrentStatus(status.status);
        if (status.current_step) {
          setCurrentStep(status.current_step);
        }
        if (status.error_message) {
          setErrorMessage(status.error_message);
        }
        onStatusUpdate(
          task.task_id,
          status.status,
          status.current_step || undefined,
          status.error_message || undefined,
        );

        // 如果完成或失败，停止轮询
        if (status.status === "completed" || status.status === "failed") {
          clearInterval(interval);
        }
      } catch (e) {
        // 如果任务不存在（被删除），停止轮询
        console.error("轮询失败:", e);
        clearInterval(interval);
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [task.task_id, currentStatus, onStatusUpdate]);

  const isClickable = currentStatus === "completed";

  const handleDelete = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!confirm("确定要删除这个任务吗？")) return;
    try {
      await deleteTask(task.task_id);
      onDelete(task.task_id);
    } catch (e) {
      console.error("删除失败:", e);
      alert("删除失败");
    }
  };

  const content = (
    <article
      className={`border rounded-lg p-6 transition ${isClickable ? "hover:shadow-lg cursor-pointer" : ""}`}
    >
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <h2 className="text-xl font-semibold mb-2">
            {task.title || "未命名"}
          </h2>
          {task.keywords && (
            <p className="text-sm text-gray-600 mb-2">
              关键词: {task.keywords}
            </p>
          )}
          {task.tldr && (
            <p className="text-sm mb-2 line-clamp-2">{task.tldr}</p>
          )}
          {/* 显示当前处理步骤 */}
          {currentStatus === "processing" && currentStep && (
            <p className="text-sm text-blue-600 mt-2">{currentStep}</p>
          )}
        </div>
        <div className="ml-4 flex flex-col items-end gap-2">
          <StatusBadge status={currentStatus} step={currentStep} />
          <button
            onClick={handleDelete}
            className="text-xs text-red-500 hover:text-red-700"
          >
            删除
          </button>
        </div>
      </div>

      <div className="text-sm text-gray-500 flex gap-2 flex-wrap mt-2">
        <span>来源: {task.source_type}</span>
        <span>•</span>
        <span>{task.source_value}</span>
        <span>•</span>
        <span>创建时间: {task.created_at}</span>
      </div>

      {currentStatus === "failed" && errorMessage && (
        <p className="text-sm text-red-600 mt-2">错误: {errorMessage}</p>
      )}
    </article>
  );

  if (isClickable) {
    return (
      <Link href={`/paper/${task.task_id}`} className="block">
        {content}
      </Link>
    );
  }

  return <div>{content}</div>;
}

function StatusBadge({ status, step }: { status: TaskStatus; step?: string }) {
  const statusConfig = {
    pending: { label: "等待中", color: "bg-gray-100 text-gray-700" },
    processing: { label: step || "处理中", color: "bg-blue-100 text-blue-700" },
    completed: { label: "已完成", color: "bg-green-100 text-green-700" },
    failed: { label: "失败", color: "bg-red-100 text-red-700" },
    cached: { label: "已存在", color: "bg-yellow-100 text-yellow-700" },
  };

  const config = statusConfig[status];

  return (
    <span className={`px-2 py-1 rounded text-xs ${config.color}`}>
      {config.label}
    </span>
  );
}

export default function Page() {
  const [tasks, setTasks] = useState<TaskListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const limit = 20;

  const loadTasks = async () => {
    try {
      const data = await getTasks(limit, offset);
      setTasks(data.tasks);
      setTotal(data.total);
    } catch (e) {
      console.error("加载失败:", e);
    } finally {
      setLoading(false);
    }
  };

  const handleStatusUpdate = (
    taskId: string,
    status: TaskStatus,
    step?: string,
    error?: string,
  ) => {
    setTasks((prev) =>
      prev.map((t) =>
        t.task_id === taskId
          ? {
              ...t,
              status,
              current_step: step || "",
              error_message: error || null,
            }
          : t,
      ),
    );
  };

  const handleDelete = (taskId: string) => {
    setTasks((prev) => prev.filter((t) => t.task_id !== taskId));
    setTotal((prev) => prev - 1);
  };

  useEffect(() => {
    loadTasks();
  }, [offset]);

  const currentPage = Math.floor(offset / limit) + 1;
  const totalPages = Math.ceil(total / limit);

  return (
    <>
      <Header />
      <div className="min-h-screen p-8 sm:p-20">
        <main className="flex flex-col gap-8 items-center sm:items-start w-full max-w-4xl mx-auto">
          {loading ? (
            <p className="text-center text-gray-500 py-8">加载中...</p>
          ) : tasks.length === 0 ? (
            <p className="text-center text-gray-500 py-8">暂无任务</p>
          ) : (
            <div className="w-full space-y-4">
              {tasks.map((task) => (
                <TaskCard
                  key={task.task_id}
                  task={task}
                  onStatusUpdate={handleStatusUpdate}
                  onDelete={handleDelete}
                />
              ))}
            </div>
          )}

          <nav className="flex justify-center gap-4 w-full mt-8">
            {offset > 0 && (
              <button
                onClick={() => setOffset(Math.max(0, offset - limit))}
                className="px-4 py-2 border rounded hover:bg-gray-100"
              >
                上一页
              </button>
            )}
            <span className="px-4 py-2">
              第 {currentPage} 页 / 共 {totalPages} 页
            </span>
            {offset + limit < total && (
              <button
                onClick={() => setOffset(offset + limit)}
                className="px-4 py-2 border rounded hover:bg-gray-100"
              >
                下一页
              </button>
            )}
          </nav>
        </main>
      </div>
    </>
  );
}
