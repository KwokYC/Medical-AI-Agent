# Medical AI Agent

AI 驱动的医疗理赔自动化代理系统，支持 CMS-1500 和 UB-04 理赔表格的 OCR 识别、结构化数据提取、校验、人工审核和 ANSI X12 837 电子理赔导出。

## 架构

```
上传理赔表格 → OCR识别 → AI提取字段 → 校验审核 → 人工复核 → 导出X12 837
```

- **Backend**: FastAPI + LangGraph 多代理编排
- **AI Model**: Claude API（Anthropic）
- **Frontend**: Streamlit
- **存储**: SQLite（理赔数据）+ ChromaDB（向量检索）

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 Tesseract OCR（Windows）

从 [UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki) 下载安装，默认安装路径即可。

### 3. 设置 API Key

```bash
set ANTHROPIC_API_KEY=sk-ant-xxx
```

不设置 API Key 也能运行，但 AI 提取功能会使用模拟数据。

### 4. 启动后端

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. 启动前端

```bash
streamlit run frontend/main.py
```

前端默认打开 `http://localhost:8501`

### 6. 生成测试表单

```bash
python generate_sample_form.py
```

会生成 `sample_cms1500.png` 和 `sample_ub04.png`，可直接上传测试。

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/api/claims/upload` | 上传理赔表（PDF/JPG/PNG/TXT） |
| GET | `/api/claims/` | 获取所有理赔列表 |
| GET | `/api/claims/{id}` | 获取单个理赔详情 |
| POST | `/api/claims/{id}/approve` | 人工审核通过 |
| POST | `/api/claims/{id}/reject` | 驳回理赔 |
| POST | `/api/claims/{id}/export?fmt=x12` | 导出 X12 837 电子理赔格式 |

## 理赔处理流程

| 阶段 | 状态 | 说明 |
|------|------|------|
| 上传 | `uploaded` | 文件已上传 |
| OCR | `ocr_processing` | 正在识别文档文字 |
| 提取 | `extracted` | AI 提取结构化字段 |
| 校验 | `validating` | 检查必填字段、ICD-10/CPT 格式、NPI 编号 |
| 待审核 | `pending_review` | 发现问题，需人工复核 |
| 已通过 | `approved` | 审核通过，可导出 |
| 已驳回 | `rejected` | 审核驳回 |
| 已导出 | `exported` | 已生成 X12 837 文件 |

## 校验规则

- **必填字段**: 患者姓名、出生日期、诊断编码、手术编码、服务日期
- **格式校验**: NPI 10 位数字、ICD-10 格式、CPT/HCPCS 编码
- **逻辑校验**: 总费用与明细匹配、日期合理性
- **警告**: 缺少保险 ID、费用为 0 等

## 项目结构

```
项目1/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置
│   ├── agents/              # AI 代理
│   │   ├── orchestrator.py  # LangGraph 状态机
│   │   ├── ocr_agent.py     # OCR 识别
│   │   ├── extraction_agent.py  # 字段提取
│   │   ├── validation_agent.py  # 理赔校验
│   │   └── export_agent.py  # X12 837 导出
│   ├── models/claims.py     # Pydantic 数据模型
│   ├── services/            # 业务服务
│   ├── routers/claims.py    # API 路由
│   └── db/database.py       # SQLite 数据库
├── frontend/
│   ├── main.py              # Streamlit 入口
│   └── pages/
│       ├── upload.py        # 上传理赔
│       ├── dashboard.py     # 理赔列表
│       └── review.py        # 人工审核
├── shared/constants.py      # 表单字段映射、编码规则
└── sample_cms1500.txt       # 测试用 OCR 文本
```

## License

MIT
