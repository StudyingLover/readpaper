"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Header from "@/components/Header";
import { getReport, getTaskStatus } from "@/app/utils";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";

// Obsidian 风格 Markdown 组件
function ObsidianMarkdown({ content }: { content: string }) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        h1: ({ children }) => <h1 className="text-2xl font-bold mt-6 mb-3 border-b pb-2">{children}</h1>,
        h2: ({ children }) => <h2 className="text-xl font-bold mt-5 mb-2">{children}</h2>,
        h3: ({ children }) => <h3 className="text-lg font-semibold mt-4 mb-2">{children}</h3>,
        p: ({ children }) => <p className="mb-3 leading-relaxed">{children}</p>,
        ul: ({ children }) => <ul className="list-disc pl-6 mb-3 space-y-1">{children}</ul>,
        ol: ({ children }) => <ol className="list-decimal pl-6 mb-3 space-y-1">{children}</ol>,
        li: ({ children }) => <li className="text-gray-700 leading-relaxed">{children}</li>,
        a: ({ href, children }) => <a href={href} className="text-blue-600 hover:underline" target="_blank" rel="noopener noreferrer">{children}</a>,
        blockquote: ({ children }) => <blockquote className="border-l-4 border-gray-300 pl-4 py-1 my-3 bg-gray-50 italic text-gray-600">{children}</blockquote>,
        code: ({ className, children, ...props }) => {
          const match = /language-(\w+)/.exec(className || '');
          const isInline = !match;
          if (isInline) {
            return <code className="bg-gray-100 px-1.5 py-0.5 rounded text-sm font-mono text-pink-600">{children}</code>;
          }
          return (
            <SyntaxHighlighter
              style={oneDark}
              language={match[1]}
              PreTag="div"
              className="rounded-md my-3 text-sm"
            >
              {String(children).replace(/\n$/, '')}
            </SyntaxHighlighter>
          );
        },
        strong: ({ children }) => <strong className="font-bold text-gray-900">{children}</strong>,
        em: ({ children }) => <em className="italic">{children}</em>,
        hr: () => <hr className="my-6 border-t border-gray-200" />,
        table: ({ children }) => <table className="w-full border-collapse my-4">{children}</table>,
        thead: ({ children }) => <thead className="bg-gray-100">{children}</thead>,
        th: ({ children }) => <th className="border px-3 py-2 text-left font-semibold">{children}</th>,
        td: ({ children }) => <td className="border px-3 py-2">{children}</td>,
      }}
    >
      {content}
    </ReactMarkdown>
  );
}

type Params = Promise<{ id: string }>;

export default function Page(props: { params: Params }) {
  const router = useRouter();
  const [report, setReport] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [taskId, setTaskId] = useState<string>("");

  useEffect(() => {
    async function load() {
      const params = await props.params;
      setTaskId(params.id);

      // 先获取报告
      const data = await getReport(params.id);
      setReport(data);
      setLoading(false);

      // 如果不是completed状态，轮询检查
      if (data.status !== "completed") {
        const interval = setInterval(async () => {
          try {
            const status = await getTaskStatus(params.id);

            // 如果缓存命中，跳转到原任务
            if (status.status === "cached" && status.current_step) {
              clearInterval(interval);
              router.push(`/paper/${status.current_step}`);
              return;
            }

            // 如果完成，重新获取报告
            if (status.status === "completed") {
              clearInterval(interval);
              const updatedReport = await getReport(params.id);
              setReport(updatedReport);
            }
          } catch (e) {
            console.error("轮询失败:", e);
          }
        }, 2000);

        return () => clearInterval(interval);
      }
    }
    load();
  }, [props.params, router]);

  if (loading) {
    return (
      <>
        <Header />
        <div className="max-w-4xl mx-auto px-4 py-8">
          <Link href="/" className="text-blue-600 hover:underline mb-4 inline-block">
            ← 返回列表
          </Link>
          <p className="text-center text-gray-500 py-8">加载中...</p>
        </div>
      </>
    );
  }

  // 如果任务失败，显示错误信息
  if (report.status === "failed") {
    return (
      <>
        <Header />
        <div className="max-w-4xl mx-auto px-4 py-8">
          <Link href="/" className="text-blue-600 hover:underline mb-4 inline-block">
            ← 返回列表
          </Link>
          <div className="border border-red-200 bg-red-50 rounded-lg p-8">
            <h1 className="text-2xl font-bold mb-4 text-red-700">任务失败</h1>
            {report.tldr && (
              <p className="text-gray-600 mb-4">错误原因: {report.tldr}</p>
            )}
            <p className="text-sm text-gray-500">请重新提交任务</p>
          </div>
        </div>
      </>
    );
  }

  // 如果任务处理中，显示状态
  if (report.status !== "completed") {
    return (
      <>
        <Header />
        <div className="max-w-4xl mx-auto px-4 py-8">
          <Link href="/" className="text-blue-600 hover:underline mb-4 inline-block">
            ← 返回列表
          </Link>
          <div className="border rounded-lg p-8 text-center">
            <h1 className="text-2xl font-bold mb-4">任务处理中</h1>
            <p className="text-gray-600">状态: {report.status}</p>
            <p className="text-sm text-gray-500 mt-2">请稍后刷新页面</p>
          </div>
        </div>
      </>
    );
  }

  return (
    <>
      <Header />
      <div className="max-w-4xl mx-auto px-4 py-8">
        <Link href="/" className="text-blue-600 hover:underline mb-4 inline-block">
          ← 返回列表
        </Link>

        <article className="prose lg:prose-xl max-w-none">
          <h1 className="text-3xl font-bold mb-4">{report.title}</h1>

          {report.keywords && (
            <div className="mb-4 text-gray-600">
              <span className="font-semibold">关键词:</span> {report.keywords}
            </div>
          )}

          {report.tldr && (
            <section className="mb-8">
              <h2 className="text-2xl font-bold mb-3">TL;DR</h2>
              <p>{report.tldr}</p>
            </section>
          )}

          {report.prerequisites && (
            <section className="mb-8">
              <h2 className="text-2xl font-bold mb-3">前置知识</h2>
              <ObsidianMarkdown content={report.prerequisites} />
            </section>
          )}

          {report.implementation && (
            <section className="mb-8">
              <h2 className="text-2xl font-bold mb-3">具体实现</h2>
              <ObsidianMarkdown content={report.implementation} />
            </section>
          )}

          {report.reusable_techniques && (
            <section className="mb-8">
              <h2 className="text-2xl font-bold mb-3">可复用技术</h2>
              <ObsidianMarkdown content={report.reusable_techniques} />
            </section>
          )}
        </article>
      </div>
    </>
  );
}
