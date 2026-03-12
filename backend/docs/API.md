# 论文阅读助手 API 接口文档

## 基本信息

- **Base URL**: `http://localhost:8000`
- **API Title**: 论文阅读助手 API
- **Version**: 1.0.0

---

## 接口列表

### 1. 健康检查

**GET** `/health`

检查服务是否正常运行。

**响应示例:**
```json
{
  "status": "healthy"
}
```

---

### 2. 根路径

**GET** `/`

返回 API 基本信息。

**响应示例:**
```json
{
  "message": "论文阅读助手 API",
  "version": "1.0.0"
}
```

---

### 3. 提交论文处理任务

**POST** `/submit`

提交论文进行智能分析，支持三种输入方式。

**请求体 (Form Data):**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `source_type` | string | 是 | 来源类型：`arxiv_id`、`pdf_url`、`pdf_upload` |
| `source_value` | string | 否 | 当 `source_type` 为 `arxiv_id` 或 `pdf_url` 时必填 |
| `file` | file | 否 | 当 `source_type` 为 `pdf_upload` 时必填 |

**source_type 说明:**

- `arxiv_id`: ArXiv 论文 ID（如 `"1706.03762"`）
- `pdf_url`: PDF 文件的 URL 地址
- `pdf_upload`: 直接上传 PDF 文件

**响应示例:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "任务已提交，正在处理"
}
```

**错误响应:**

- `400`: 无效的 source_type 或参数缺失
- `400`: 必须上传 PDF 文件

---

### 4. 获取任务状态

**GET** `/status/{task_id}`

获取指定任务的处理状态。

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 任务 ID |

**响应示例:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "progress": 45,
  "current_step": "正在提取文本...",
  "error_message": null,
  "created_at": "2024-01-01T10:00:00",
  "updated_at": "2024-01-01T10:05:00",
  "completed_at": null
}
```

**任务状态 (status):**

| 状态 | 说明 |
|------|------|
| `pending` | 任务等待中 |
| `processing` | 正在处理 |
| `completed` | 处理完成 |
| `failed` | 处理失败 |
| `cached` | 命中缓存（直接返回之前的结果）|

**错误响应:**

- `404`: 任务不存在

---

### 5. 获取任务报告

**GET** `/report/{task_id}`

获取论文分析报告内容。

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 任务 ID |

**响应示例:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "title": "Attention Is All You Need",
  "keywords": "Transformer, Attention, NLP, Seq2Seq",
  "prerequisites": "深度学习基础, NLP基础, 注意力机制",
  "tldr": "本文提出Transformer架构，完全基于注意力机制，摒弃了传统的循环和卷积结构",
  "implementation": "详细实现描述...",
  "reusable_techniques": "可复用技术...",
  "report_content": "完整报告内容..."
}
```

**错误响应:**

- `404`: 任务或报告不存在

---

### 6. 下载报告文件

**GET** `/download/{task_id}`

下载 Markdown 格式的分析报告。

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 任务 ID |

**响应:** 返回 Markdown 文件下载

**错误响应:**

- `404`: 任务或报告文件不存在
- `400`: 任务尚未完成

---

### 7. 获取任务列表

**GET** `/tasks`

获取所有任务列表（按创建时间倒序）。

**查询参数:**

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `limit` | int | 50 | 返回数量限制 |
| `offset` | int | 0 | 偏移量 |

**响应示例:**
```json
{
  "total": 100,
  "limit": 50,
  "offset": 0,
  "tasks": [
    {
      "task_id": "...",
      "status": "completed",
      "progress": 100,
      "current_step": "完成",
      "error_message": null,
      "source_type": "arxiv_id",
      "source_value": "1706.03762",
      "title": "Attention Is All You Need",
      "keywords": "Transformer, Attention",
      "tldr": "...",
      "created_at": "2024-01-01T10:00:00",
      "completed_at": "2024-01-01T10:05:00"
    }
  ]
}
```

---

### 8. 获取报告列表

**GET** `/reports`

获取已完成的任务报告列表（按完成时间倒序）。

**查询参数:**

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `limit` | int | 50 | 返回数量限制 |
| `offset` | int | 0 | 偏移量 |

**响应示例:**
```json
{
  "total": 50,
  "limit": 50,
  "offset": 0,
  "reports": [
    {
      "task_id": "...",
      "title": "Attention Is All You Need",
      "keywords": "Transformer, Attention",
      "tldr": "...",
      "source_type": "arxiv_id",
      "source_value": "1706.03762",
      "completed_at": "2024-01-01T10:05:00"
    }
  ]
}
```

---

### 9. 删除任务

**DELETE** `/task/{task_id}`

删除指定任务及其相关数据。

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 任务 ID |

**响应示例:**
```json
{
  "message": "删除成功"
}
```

**错误响应:**

- `404`: 任务不存在
- `500`: 删除失败

---

## 使用流程

```
1. 提交任务: POST /submit
         ↓
2. 轮询状态: GET /status/{task_id}
         ↓
3. 获取报告: GET /report/{task_id}  (当 status === "completed")
```
