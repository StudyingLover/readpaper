"""
论文处理核心模块
"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

import requests
from openai import OpenAI
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 创建 OpenAI 客户端
client = OpenAI()

# 模板路径
TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "template.md")
KEYWORD_PATH = os.path.join(os.path.dirname(__file__), "keyword.json")


def download_pdf_from_url(url: str, output_dir: str) -> str:
    """从 URL 下载 PDF"""
    os.makedirs(output_dir, exist_ok=True)
    filename = os.path.join(output_dir, "input.pdf")

    response = requests.get(url, timeout=60)
    response.raise_for_status()

    with open(filename, "wb") as f:
        f.write(response.content)

    return filename


def download_pdf_from_arxiv(arxiv_id: str, output_dir: str) -> str:
    """从 ArXiv 下载 PDF"""
    os.makedirs(output_dir, exist_ok=True)
    # ArXiv PDF URL 格式
    url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
    return download_pdf_from_url(url, output_dir)


def get_file_hash(file_path: str) -> str:
    """计算文件的 MD5 hash"""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def convert_pdf_to_markdown(pdf_path: str, output_dir: str) -> str:
    """使用 Mineru 将 PDF 转换为 Markdown，如果失败则使用 pdftotext 备选"""
    cmd = [
        "mineru",
        "-p", str(pdf_path),
        "-o", output_dir,
        "-d", "cpu",
        "-b", "pipeline"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0:
            # 获取生成的 markdown 文件
            md_files = list(Path(output_dir).rglob("*.md"))
            if md_files:
                return str(md_files[0])
    except subprocess.TimeoutExpired:
        print("Mineru 超时，尝试使用 pdftotext 备选方案")
    except Exception as e:
        print(f"Mineru 执行出错: {e}，尝试使用 pdftotext 备选方案")

    # Mineru 失败，使用 pdftotext 备选
    print("使用 pdftotext 作为备选方案")
    return convert_pdf_with_pdftotext(pdf_path, output_dir)


def convert_pdf_with_pdftotext(pdf_path: str, output_dir: str) -> str:
    """使用 pdftotext 将 PDF 转换为 Markdown"""
    os.makedirs(output_dir, exist_ok=True)
    md_path = os.path.join(output_dir, "output.md")

    # 使用 pdftotext 转换为文本
    txt_path = md_path.replace(".md", ".txt")
    cmd = ["pdftotext", "-layout", str(pdf_path), txt_path]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            raise Exception(f"pdftotext 转换失败: {result.stderr}")

        # 读取文本内容
        if os.path.exists(txt_path):
            with open(txt_path, "r", encoding="utf-8") as f:
                content = f.read()

            # 简单转换为 Markdown 格式
            md_content = f"# 论文内容\n\n{content}"

            # 写入 markdown 文件
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_content)

            return md_path
        else:
            raise Exception("pdftotext 未生成输出文件")
    except Exception as e:
        raise Exception(f"PDF 转换失败: {str(e)}")


def extract_image_captions(md_content: str) -> list:
    """提取 md 中图片的标注"""
    pattern = r'!\[([^\]]*)\]\([^)]+\)'
    matches = re.finditer(pattern, md_content)

    captions = []
    for match in matches:
        alt_text = match.group(1) if match.group(1) else ""
        start = max(0, match.start() - 100)
        end = min(len(md_content), match.end() + 100)
        context = md_content[start:end].replace("\n", " ").strip()
        captions.append({
            "alt": alt_text,
            "context": context
        })

    return captions


def load_keywords() -> list:
    """加载已有关键词"""
    if os.path.exists(KEYWORD_PATH):
        with open(KEYWORD_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("keywords", [])
    return []


def save_keywords(keywords: list) -> None:
    """保存关键词"""
    with open(KEYWORD_PATH, "w", encoding="utf-8") as f:
        json.dump({"keywords": keywords}, f, ensure_ascii=False, indent=2)


def call_llm(system_prompt: str, user_prompt: str, max_tokens: int = 4000) -> str:
    """调用 LLM 生成内容"""
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        max_tokens=max_tokens
    )
    return response.choices[0].message.content.strip()


def generate_title(md_content: str) -> str:
    """生成论文标题"""
    result = call_llm(
        "你是一个专业的学术论文阅读助手。请直接输出纯文本，不要使用任何markdown格式。",
        f"请从以下论文中提取论文标题（Title），直接输出纯文本，不要加任何**或其他markdown标记：\n\n{md_content[:3000]}"
    )
    return re.sub(r'\*+', '', result)


def generate_keywords(md_content: str, existing_keywords: list) -> Tuple[list, list]:
    """生成关键词，返回 (最终关键词, 新关键词)"""
    result = call_llm(
        "你是一个专业的学术论文阅读助手。",
        f"""请从以下论文中提取3-6个关键词。
已有的关键词列表：{existing_keywords}

请从以上列表中选择合适的关键词，同时也可以提出新的关键词。
请按以下JSON格式返回：
{{
    "selected": ["关键词1", "关键词2", ...],  // 从已有列表中选择的
    "new": ["新关键词1", "新关键词2", ...]    // 新提出的关键词（如果 没有新关键词则为空数组）
}}

论文内容：
{md_content[:5000]}"""
    )

    try:
        json_match = re.search(r'\{[\s\S]*\}', result)
        if json_match:
            keyword_result = json.loads(json_match.group())
            selected = keyword_result.get("selected", [])
            new = keyword_result.get("new", [])

            # 更新关键词文件
            if new:
                all_keywords = list(set(existing_keywords + new))
                save_keywords(all_keywords)

            return selected + new, new
    except Exception as e:
        print(f"解析关键词失败: {e}")

    return [], []


def generate_tldr(md_content: str) -> str:
    """生成 TL;DR"""
    return call_llm(
        "你是一个专业的学术论文阅读助手。",
        f"请用2-3句话概括以下论文的主要内容：\n\n{md_content[:8000]}"
    )


def generate_implementation(md_content: str) -> str:
    """生成具体技术实现"""
    return call_llm(
        "你是一个专业的学术论文阅读助手，擅长解释技术细节。",
        f"请详细解释这篇论文使用的技术方法：\n\n{md_content[:8000]}"
    )


def generate_reusable_techniques(md_content: str) -> str:
    """生成可复用技术"""
    return call_llm(
        "    return call_ll你是一个专业的技术顾问，擅长提取可复用的技术方案。",
        f"请分析这篇论文中有哪些技术方案是可以复用到其他项目的：\n\n{md_content[:8000]}"
    )


def generate_prerequisites(md_content: str) -> str:
    """生成前置知识/参考文献"""
    result = call_llm(
        "你是一个专业的学术论文阅读助手，擅长总结前置知识。你需要从论文中提取参考文献，并挑选出对理解本文最重要的前置知识。",
        f"""请从以下论文中提取并分析参考文献，找出对理解本文最重要的前置知识论文。

要求：
1. 找出论文中列出的参考文献（通常在论文最后部分）
2. 挑选3-5篇对理解本文最重要的前置知识论文
3. 每条以 Markdown 列表格式输出，格式为：- **论文标题**: 原因
4. 如果有 DOI，尽量提供链接

请直接输出 Markdown 列表格式，不要 JSON，不要代码块。

完整论文内容：
{md_content[:15000]}"""
    )

    # 直接返回结果（已经是 Markdown 列表格式）
    if result:
        # 清理可能的代码块
        result = re.sub(r'^```(markdown)?\s*', '', result)
        result = re.sub(r'\s*```$', '', result)
        return result.strip()

    return ""


def generate_image_analysis(image_captions: list) -> str:
    """生成图片分析"""
    captions_text = "\n".join([
        f"- 图片{i+1}: alt='{c['alt']}'\n  上下文: {c['context']}"
        for i, c in enumerate(image_captions)
    ])

    return call_llm(
        "你是一个专业的学术论文阅读助手，擅长分析图表。",
        f"以下论文中的所有图片及其上下文标注，请分析哪些图是理解论文关键内容所必需的，应该放在阅读报告里，并说明理由：\n\n{captions_text}"
    )


def generate_report(
    title: str,
    keywords_str: str,
    prerequisites: str,
    tldr: str,
    implementation: str,
    reusable_techniques: str
) -> str:
    """生成最终报告"""
    # 读取模板
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

    # 替换占位符
    report = template.replace("{{ paper_title}}", title)
    report = report.replace("{{ keywords }}", keywords_str)
    report = report.replace("{{ prerequisites }}", prerequisites)
    report = report.replace("{{ TL_DR }}", tldr)
    report = report.replace("{{ implementation }}", implementation)
    report = report.replace("{{ reusable_techniques }}", reusable_techniques)

    return report


def process_paper(pdf_path: str, task_id: str, update_callback) -> Dict[str, Any]:
    """
    处理论文的完整流程

    Args:
        pdf_path: PDF 文件路径
        task_id: 任务 ID
        update_callback: 进度更新回调函数 (progress: int, status: str)

    Returns:
        包含报告数据的字典
    """
    # 创建临时输出目录
    output_dir = os.path.join(os.path.dirname(__file__), "..", "temp", task_id)
    os.makedirs(output_dir, exist_ok=True)

    try:
        # 步骤 1: 转换 PDF 到 Markdown
        update_callback(5, "正在转换 PDF 到 Markdown...")
        md_file = convert_pdf_to_markdown(pdf_path, output_dir)

        # 读取 Markdown 内容
        with open(md_file, "r", encoding="utf-8") as f:
            md_content = f.read()

        # 步骤 2: 提取图片标注
        update_callback(10, "正在提取图片信息...")
        image_captions = extract_image_captions(md_content)

        # 加载已有关键词
        existing_keywords = load_keywords()

        # 步骤 3: 生成标题
        update_callback(20, "正在提取论文标题...")
        title = generate_title(md_content)

        # 步骤 4: 生成关键词
        update_callback(30, "正在提取关键词...")
        final_keywords, new_keywords = generate_keywords(md_content, existing_keywords)
        keywords_str = ", ".join(final_keywords)

        # 步骤 5: 生成 TL;DR
        update_callback(40, "正在生成摘要...")
        tldr = generate_tldr(md_content)

        # 步骤 6: 生成具体技术
        update_callback(50, "正在分析技术实现...")
        implementation = generate_implementation(md_content)

        # 步骤 7: 生成可复用技术
        update_callback(60, "正在提取可复用技术...")
        reusable_techniques = generate_reusable_techniques(md_content)

        # 步骤 8: 生成前置知识
        update_callback(70, "正在查找前置知识...")
        prerequisites = generate_prerequisites(md_content)

        # 步骤 9: 生成报告
        update_callback(80, "正在生成阅读报告...")
        report_content = generate_report(
            title, keywords_str, prerequisites,
            tldr, implementation, reusable_techniques
        )

        # 保存报告到文件
        report_file = os.path.join(output_dir, "report.md")
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(report_content)

        update_callback(100, "完成")

        return {
            "title": title,
            "keywords": keywords_str,
            "prerequisites": prerequisites,
            "tldr": tldr,
            "implementation": implementation,
            "reusable_techniques": reusable_techniques,
            "report_content": report_content,
            "report_file": report_file
        }

    except Exception as e:
        raise Exception(f"处理论文失败: {str(e)}")
    finally:
        # 清理临时文件（可选，保留用于调试）
        pass
