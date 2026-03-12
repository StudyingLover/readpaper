"""
PDF处理模块 - 使用Mineru将PDF转换为文本并提取图片
"""

import subprocess
import os
from pathlib import Path
from typing import Optional, Dict, Any


def convert_pdf_to_text(
    pdf_path: str,
    output_dir: str = "transformer",
    device: str = "cpu",
    backend: str = "pipeline"
) -> Dict[str, Any]:
    """
    使用Mineru将PDF转换为文本并提取图片

    Args:
        pdf_path: PDF文件路径
        output_dir: 输出目录，默认为 "transformer"
        device: 运行设备，默认为 "cpu"
        backend: 后端类型，默认为 "pipeline"

    Returns:
        包含转换结果的字典

    Raises:
        FileNotFoundError: PDF文件不存在
        subprocess.CalledProcessError: Mineru命令执行失败
    """
    pdf_path = Path(pdf_path)

    # 检查PDF文件是否存在
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")

    # 构建Mineru命令
    cmd = [
        "mineru",
        "-p", str(pdf_path),
        "-o", output_dir,
        "-d", device,
        "-b", backend
    ]

    print(f"执行命令: {' '.join(cmd)}")

    # 执行命令
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise subprocess.CalledProcessError(
            result.returncode,
            cmd,
            result.stdout,
            result.stderr
        )

    return {
        "success": True,
        "pdf_path": str(pdf_path),
        "output_dir": output_dir,
        "stdout": result.stdout,
        "stderr": result.stderr
    }


def get_output_files(output_dir: str, recursive: bool = True) -> Dict[str, list]:
    """
    获取输出目录中的文件列表

    Args:
        output_dir: 输出目录路径
        recursive: 是否递归搜索子目录，默认为True

    Returns:
        包含文件路径的字典
    """
    output_path = Path(output_dir)

    if not output_path.exists():
        return {"markdown": [], "images": []}

    # 查找markdown文件
    if recursive:
        markdown_files = list(output_path.rglob("*.md")) + list(output_path.rglob("*.markdown"))
    else:
        markdown_files = list(output_path.glob("*.md")) + list(output_path.glob("*.markdown"))

    # 查找图片文件
    image_extensions = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
    image_files = []
    for ext in image_extensions:
        if recursive:
            image_files.extend(output_path.rglob(f"*{ext}"))
        else:
            image_files.extend(output_path.glob(f"*{ext}"))

    return {
        "markdown": [str(f) for f in markdown_files],
        "images": [str(f) for f in image_files]
    }


if __name__ == "__main__":
    # 测试代码
    import sys

    if len(sys.argv) > 1:
        pdf_file = sys.argv[1]
        output = sys.argv[2] if len(sys.argv) > 2 else "transformer"

        try:
            result = convert_pdf_to_text(pdf_file, output)
            print("转换成功!")
            print(f"输出目录: {result['output_dir']}")

            files = get_output_files(output)
            print(f"Markdown文件: {files['markdown']}")
            print(f"图片文件: {files['images']}")
        except Exception as e:
            print(f"转换失败: {e}")
            sys.exit(1)
    else:
        print("用法: python src/pdf_processor.py <pdf文件路径> [输出目录]")
