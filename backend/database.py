"""
数据库模块 - 使用 SQLite 存储任务状态
"""
import sqlite3
import os
from pathlib import Path
from typing import Optional, Dict, Any
from contextlib import contextmanager

DATABASE_PATH = os.getenv("DATABASE_PATH", "papers.db")


def get_db_path() -> str:
    """获取数据库路径"""
    return os.path.join(os.path.dirname(__file__), DATABASE_PATH)


@contextmanager
def get_db_connection():
    """获取数据库连接的上下文管理器"""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """初始化数据库表"""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path, isolation_level=None)
    cursor = conn.cursor()

    # 创建任务表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            status TEXT NOT NULL DEFAULT 'pending',
            source_type TEXT NOT NULL,
            source_value TEXT NOT NULL,
            pdf_hash TEXT,
            md5_hash TEXT,
            progress INTEGER DEFAULT 0,
            current_step TEXT,
            error_message TEXT,
            title TEXT,
            keywords TEXT,
            tldr TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        )
    """)

    # 给已存在的数据库添加缺失的列（如果不存在）
    try:
        cursor.execute("ALTER TABLE tasks ADD COLUMN title TEXT")
    except:
        pass
    try:
        cursor.execute("ALTER TABLE tasks ADD COLUMN keywords TEXT")
    except:
        pass
    try:
        cursor.execute("ALTER TABLE tasks ADD COLUMN tldr TEXT")
    except:
        pass

    # 创建报告表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            title TEXT,
            keywords TEXT,
            prerequisites TEXT,
            tldr TEXT,
            implementation TEXT,
            reusable_techniques TEXT,
            report_content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks(id)
        )
    """)

    # 创建缓存表（保存完整报告信息）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cache (
            pdf_hash TEXT PRIMARY KEY,
            task_id TEXT NOT NULL,
            title TEXT,
            keywords TEXT,
            prerequisites TEXT,
            tldr TEXT,
            implementation TEXT,
            reusable_techniques TEXT,
            report_content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks(id)
        )
    """)

    conn.commit()
    conn.close()


def create_task(task_id: str, source_type: str, source_value: str) -> None:
    """创建新任务"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tasks (id, source_type, source_value, status) VALUES (?, ?, ?, ?)",
            (task_id, source_type, source_value, "pending")
        )
        conn.commit()


def update_task_status(
    task_id: str,
    status: str,
    progress: Optional[int] = None,
    current_step: Optional[str] = None,
    error_message: Optional[str] = None,
    pdf_hash: Optional[str] = None,
    md5_hash: Optional[str] = None,
    title: Optional[str] = None,
    keywords: Optional[str] = None,
    tldr: Optional[str] = None
) -> None:
    """更新任务状态"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        updates = ["status = ?", "updated_at = CURRENT_TIMESTAMP"]
        params = [status]

        if progress is not None:
            updates.append("progress = ?")
            params.append(progress)
        if current_step is not None:
            updates.append("current_step = ?")
            params.append(current_step)
        if error_message is not None:
            updates.append("error_message = ?")
            params.append(error_message)
        if pdf_hash is not None:
            updates.append("pdf_hash = ?")
            params.append(pdf_hash)
        if md5_hash is not None:
            updates.append("md5_hash = ?")
            params.append(md5_hash)
        if title is not None:
            updates.append("title = ?")
            params.append(title)
        if keywords is not None:
            updates.append("keywords = ?")
            params.append(keywords)
        if tldr is not None:
            updates.append("tldr = ?")
            params.append(tldr)
        if status == "completed":
            updates.append("completed_at = CURRENT_TIMESTAMP")

        params.append(task_id)
        query = f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, params)
        conn.commit()


def update_task_report_info(task_id: str, title: str, keywords: str, tldr: str) -> None:
    """更新任务的报告信息（title, keywords, tldr）"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE tasks SET title = ?, keywords = ?, tldr = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (title, keywords, tldr, task_id)
        )
        conn.commit()


def update_task_timestamp(task_id: str) -> None:
    """更新任务时间戳（用于缓存命中时更新原任务时间）"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE tasks SET updated_at = CURRENT_TIMESTAMP, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
            (task_id,)
        )
        conn.commit()


def get_task(task_id: str) -> Optional[Dict[str, Any]]:
    """获取任务信息"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None


def get_task_by_hash(pdf_hash: str) -> Optional[Dict[str, Any]]:
    """通过 pdf_hash 查找缓存的任务"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE pdf_hash = ? AND status = 'completed'", (pdf_hash,))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None


def save_report(task_id: str, report_data: Dict[str, Any]) -> None:
    """保存报告"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # 使用 INSERT OR REPLACE 处理重复插入的情况
        cursor.execute(
            """INSERT OR REPLACE INTO reports
               (task_id, title, keywords, prerequisites, tldr, implementation, reusable_techniques, report_content)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                task_id,
                report_data.get("title"),
                report_data.get("keywords"),
                report_data.get("prerequisites"),
                report_data.get("tldr"),
                report_data.get("implementation"),
                report_data.get("reusable_techniques"),
                report_data.get("report_content")
            )
        )
        conn.commit()


def get_report(task_id: str) -> Optional[Dict[str, Any]]:
    """获取报告"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reports WHERE task_id = ?", (task_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None


def save_cache(pdf_hash: str, task_id: str, report_data: Dict[str, Any]) -> None:
    """保存缓存"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """INSERT OR REPLACE INTO cache
               (pdf_hash, task_id, title, keywords, prerequisites, tldr, implementation, reusable_techniques, report_content, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            (
                pdf_hash,
                task_id,
                report_data.get("title"),
                report_data.get("keywords"),
                report_data.get("prerequisites"),
                report_data.get("tldr"),
                report_data.get("implementation"),
                report_data.get("reusable_techniques"),
                report_data.get("report_content")
            )
        )
        conn.commit()


def get_cache(pdf_hash: str) -> Optional[Dict[str, Any]]:
    """获取缓存"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM cache WHERE pdf_hash = ?", (pdf_hash,))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None


def get_report_list(limit: int = 50, offset: int = 0) -> list:
    """获取报告列表（按完成时间倒序）"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT t.id, t.status, t.source_type, t.source_value, t.completed_at,
                   r.title, r.keywords, r.tldr
            FROM tasks t
            LEFT JOIN reports r ON t.id = r.task_id
            WHERE t.status = 'completed' AND t.completed_at IS NOT NULL
            ORDER BY t.completed_at DESC
            LIMIT ? OFFSET ?
        """, (limit, offset))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_report_count() -> int:
    """获取报告总数"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM tasks
            WHERE status = 'completed' AND completed_at IS NOT NULL
        """)
        return cursor.fetchone()[0]


def get_all_tasks(limit: int = 50, offset: int = 0) -> list:
    """获取所有任务列表（按更新时间倒序）"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT t.id, t.status, t.source_type, t.source_value, t.progress,
                   t.current_step, t.error_message, t.created_at, t.completed_at,
                   r.title, r.keywords, r.tldr
            FROM tasks t
            LEFT JOIN reports r ON t.id = r.task_id
            ORDER BY t.updated_at DESC
            LIMIT ? OFFSET ?
        """, (limit, offset))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_all_tasks_count() -> int:
    """获取所有任务总数"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM tasks")
        return cursor.fetchone()[0]


def delete_task(task_id: str) -> bool:
    """删除任务及相关数据"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # 删除报告
        cursor.execute("DELETE FROM reports WHERE task_id = ?", (task_id,))
        # 删除任务
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        return cursor.rowcount > 0


if __name__ == "__main__":
    init_db()
    print(f"数据库初始化完成: {get_db_path()}")
