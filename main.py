from dotenv import load_dotenv
from openai import OpenAI
from src.pdf_processor import convert_pdf_to_text, get_output_files
import re
import json

# 加载 .env 环境变量
load_dotenv()

# 创建 OpenAI 客户端
client = OpenAI()

# 示例：用 transformer.pdf
pdf_path = "transformer.pdf"
output_dir = "transformer"

# 获取md文件
files = get_output_files(output_dir)
if not files["markdown"]:
    print(f"处理 PDF: {pdf_path}")
    result = convert_pdf_to_text(pdf_path, output_dir)
    print(f"转换完成，输出目录: {output_dir}")
    files = get_output_files(output_dir)

md_file = files["markdown"][0]
print(f"读取 Markdown: {md_file}")

# 读取md文件内容
with open(md_file, "r", encoding="utf-8") as f:
    md_content = f.read()

# 提取图片标注（图片位置的前后各100个字符）
def extract_image_captions(md_content):
    """提取md中图片的标注"""
    # 匹配 ![xxx](图片路径) 或 ![](图片路径) 格式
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

image_captions = extract_image_captions(md_content)

# 加载已有关键词
keyword_file = "keyword.json"
with open(keyword_file, "r", encoding="utf-8") as f:
    keyword_data = json.load(f)
existing_keywords = keyword_data.get("keywords", [])

# ========== 0. 标题 ==========
print("\n" + "="*50)
print("0. 标题")
print("="*50)
response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是一个专业的学术论文阅读助手。请直接输出纯文本，不要使用任何markdown格式。"},
        {"role": "user", "content": f"请从以下论文中提取论文标题（Title），直接输出纯文本，不要加任何**或其他markdown标记：\n\n{md_content[:3000]}"}
    ]
)
title = response.choices[0].message.content.strip()
# 去掉markdown格式
title = re.sub(r'\*+', '', title)
print(title)

# ========== 0.1 关键词 ==========
print("\n" + "="*50)
print("0.1 关键词")
print("="*50)
response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是一个专业的学术论文阅读助手。"},
        {"role": "user", "content": f"""请从以下论文中提取3-6个关键词。
已有的关键词列表：{existing_keywords}

请从以上列表中选择合适的关键词，同时也可以提出新的关键词。
请按以下JSON格式返回：
{{
    "selected": ["关键词1", "关键词2", ...],  // 从已有列表中选择的
    "new": ["新关键词1", "新关键词2", ...]    // 新提出的关键词（如果 没有新关键词则为空数组）
}}

论文内容：
{md_content[:5000]}"""}
    ]
)
try:
    # 提取JSON部分
    json_match = re.search(r'\{[\s\S]*\}', response.choices[0].message.content)
    if json_match:
        keyword_result = json.loads(json_match.group())
        selected_keywords = keyword_result.get("selected", [])
        new_keywords = keyword_result.get("new", [])

        print(f"已有关键词: {selected_keywords}")
        print(f"新关键词: {new_keywords}")

        # 如果有新关键词，更新keyword.json
        if new_keywords:
            all_keywords = list(set(existing_keywords + new_keywords))
            keyword_data["keywords"] = all_keywords
            with open(keyword_file, "w", encoding="utf-8") as f:
                json.dump(keyword_data, f, ensure_ascii=False, indent=2)
            print(f"已更新关键词文件，新增: {new_keywords}")

        final_keywords = selected_keywords + new_keywords
        keywords_str = ", ".join(final_keywords)
        print(f"最终关键词: {keywords_str}")
except Exception as e:
    print(f"解析关键词失败: {e}")
    print(response.choices[0].message.content)
    keywords_str = ""

# ========== 1. TL;DR ==========
print("\n" + "="*50)
print("1. TL;DR - 文章概述")
print("="*50)
response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是一个专业的学术论文阅读助手。"},
        {"role": "user", "content": f"请用2-3句话概括以下论文的主要内容：\n\n{md_content[:8000]}"}
    ]
)
tldr = response.choices[0].message.content.strip()
print(tldr)

# ========== 2. 具体技术 ==========
print("\n" + "="*50)
print("2. 具体技术")
print("="*50)
response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是一个专业的学术论文阅读助手，擅长解释技术细节。"},
        {"role": "user", "content": f"请详细解释这篇论文使用的技术方法：\n\n{md_content[:8000]}"}
    ]
)
implementation = response.choices[0].message.content.strip()
print(implementation)

# ========== 3. 可复用技术 ==========
print("\n" + "="*50)
print("3. 可复用技术")
print("="*50)
response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是一个专业的技术顾问，擅长提取可复用的技术方案。"},
        {"role": "user", "content": f"请分析这篇论文中有哪些技术方案是可以复用到其他项目的：\n\n{md_content[:8000]}"}
    ]
)
reusable_techniques = response.choices[0].message.content.strip()
print(reusable_techniques)

# ========== 3.1 前置知识/参考文献 ==========
print("\n" + "="*50)
print("3.1 前置知识/参考文献")
print("="*50)

response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是一个专业的学术论文阅读助手。你需要从论文中提取参考文献（References）部分，并判断哪些是理解这篇论文所必须的前置知识。请严格按照JSON格式返回。"},
        {"role": "user", "content": f"""请从以下论文中提取参考文献（References）部分，找出对理解本文最重要的前置知识论文。

要求：
1. 找出论文中列出的参考文献（通常在论文最后部分）
2. 挑选3-5篇对理解本文最重要的前置知识论文
3. 如果有DOI，请提供 DOI 链接（格式：https://doi.org/xxx）
4. 说明为什么每篇论文是前置知识

请按以下JSON格式返回，必须包含prerequisites字段：
{{
    "prerequisites": [
        {{"title": "论文完整标题", "link": "https://doi.org/xxx 或 空字符串", "reason": "为什么这篇是前置知识（1-2句话）"}}
    ]
}}

完整论文内容：
{md_content}"""}
    ]
)
prerequisites_str = ""
try:
    # 打印模型原始返回
    print("模型原始返回:")
    raw_response = response.choices[0].message.content
    print(raw_response[:1000] if len(raw_response) > 1000 else raw_response)

    # 去除markdown代码块
    raw_response = re.sub(r'^```json\s*', '', raw_response)
    raw_response = re.sub(r'\s*```$', '', raw_response)

    json_match = re.search(r'\{[\s\S]*\}', raw_response)
    if json_match:
        ref_result = json.loads(json_match.group())
        prerequisites = ref_result.get("prerequisites", [])

        # 生成markdown格式的参考文献列表
        prereq_lines = []
        for p in prerequisites:
            title = p.get("title", "")
            link = p.get("link", "")
            reason = p.get("reason", "")
            if link and link != "论文标题":
                prereq_lines.append(f"- [{title}]({link}): {reason}")
            else:
                prereq_lines.append(f"- {title}: {reason}")

        prerequisites_str = "\n".join(prereq_lines)
        print(prerequisites_str)
    else:
        print("未找到JSON格式")
except Exception as e:
    print(f"解析参考文献失败: {e}")
    print(response.choices[0].message.content)

# ========== 4. 图片分析 ==========
print("\n" + "="*50)
print("4. 图片分析 - 需要重点关注的图")
print("="*50)
captions_text = "\n".join([f"- 图片{i+1}: alt='{c['alt']}'\n  上下文: {c['context']}" for i, c in enumerate(image_captions)])
response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": "你是一个专业的学术论文阅读助手，擅长分析图表。"},
        {"role": "user", "content": f"以下论文中的所有图片及其上下文标注，请分析哪些图是理解论文关键内容所必需的，应该放在阅读报告里，并说明理由：\n\n{captions_text}"}
    ]
)
image_analysis = response.choices[0].message.content.strip()
print(image_analysis)
print(f"\n共发现 {len(image_captions)} 张图片")

# ========== 生成报告 ==========
print("\n" + "="*50)
print("生成报告")
print("="*50)

# 读取模板
with open("template.md", "r", encoding="utf-8") as f:
    template = f.read()

# 替换占位符
report = template.replace("{{ paper_title}}", title)
report = report.replace("{{ keywords }}", keywords_str)
report = report.replace("{{ prerequisites }}", prerequisites_str)
report = report.replace("{{ TL_DR }}", tldr)
report = report.replace("{{ implementation }}", implementation)
report = report.replace("{{ reusable_techniques }}", reusable_techniques)

# 写入报告
report_file = f"{output_dir}/report.md"
with open(report_file, "w", encoding="utf-8") as f:
    f.write(report)

print(f"报告已生成: {report_file}")
