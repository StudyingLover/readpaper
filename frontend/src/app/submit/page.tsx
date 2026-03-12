"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Header from "@/components/Header";
import { submitTask, submitPdfTask } from "@/app/utils";

export default function SubmitPage() {
  const router = useRouter();
  const [sourceType, setSourceType] = useState<"arxiv_id" | "pdf_url" | "pdf_upload">("arxiv_id");
  const [sourceValue, setSourceValue] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      let result;
      if (sourceType === "pdf_upload") {
        if (!file) {
          setError("请选择 PDF 文件");
          setLoading(false);
          return;
        }
        result = await submitPdfTask(file);
      } else {
        if (!sourceValue.trim()) {
          setError("请输入内容");
          setLoading(false);
          return;
        }
        result = await submitTask(sourceType, sourceValue);
      }

      // 如果是缓存命中，直接跳转到原任务
      if (result.status === "cached") {
        router.push(`/paper/${result.task_id}`);
        return;
      }

      // 跳转到报告详情页
      router.push(`/paper/${result.task_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "提交失败");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <Header />
      <div className="max-w-xl mx-auto px-4 py-8">
        <Link href="/" className="text-blue-600 hover:underline mb-4 inline-block">
          ← 返回列表
        </Link>

        <h1 className="text-2xl font-bold mb-6">提交论文</h1>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* 来源类型选择 */}
          <div>
            <label className="block text-sm font-medium mb-2">输入方式</label>
            <div className="flex gap-4">
              <label className="flex items-center gap-2">
                <input
                  type="radio"
                  name="sourceType"
                  value="arxiv_id"
                  checked={sourceType === "arxiv_id"}
                  onChange={() => {
                    setSourceType("arxiv_id");
                    setSourceValue("");
                    setFile(null);
                  }}
                />
                ArXiv ID
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="radio"
                  name="sourceType"
                  value="pdf_url"
                  checked={sourceType === "pdf_url"}
                  onChange={() => {
                    setSourceType("pdf_url");
                    setSourceValue("");
                    setFile(null);
                  }}
                />
                PDF URL
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="radio"
                  name="sourceType"
                  value="pdf_upload"
                  checked={sourceType === "pdf_upload"}
                  onChange={() => {
                    setSourceType("pdf_upload");
                    setSourceValue("");
                    setFile(null);
                  }}
                />
                上传 PDF
              </label>
            </div>
          </div>

          {/* 输入框 */}
          {sourceType === "arxiv_id" && (
            <div>
              <label className="block text-sm font-medium mb-2">ArXiv ID</label>
              <input
                type="text"
                value={sourceValue}
                onChange={(e) => setSourceValue(e.target.value)}
                placeholder="例如: 1706.03762"
                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          )}

          {sourceType === "pdf_url" && (
            <div>
              <label className="block text-sm font-medium mb-2">PDF URL</label>
              <input
                type="url"
                value={sourceValue}
                onChange={(e) => setSourceValue(e.target.value)}
                placeholder="https://example.com/paper.pdf"
                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          )}

          {sourceType === "pdf_upload" && (
            <div>
              <label className="block text-sm font-medium mb-2">上传 PDF 文件</label>
              <input
                type="file"
                accept=".pdf"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="w-full px-4 py-2 border rounded-lg"
              />
              {file && <p className="mt-2 text-sm text-gray-600">已选择: {file.name}</p>}
            </div>
          )}

          {/* 错误提示 */}
          {error && (
            <p className="text-red-600 text-sm">{error}</p>
          )}

          {/* 提交按钮 */}
          <button
            type="submit"
            disabled={loading}
            className="w-full px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? "提交中..." : "提交"}
          </button>
        </form>
      </div>
    </>
  );
}
