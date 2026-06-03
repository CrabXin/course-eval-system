# 高校课程评价系统

一个面向高校的**匿名**课程评价系统：学生匿名提交课程评价，教师查看可视化数据看板，管理员配置问卷周期、管理用户、批量做 AI 情感分析并导出 Excel。借助本地大模型（Ollama / qwen:7b）对评语做情感分析与关键词提取。

## ✨ 功能特性

| 角色 | 功能 |
| --- | --- |
| 学生 | 查看本学期选修课、匿名提交评价（每课一次、评后不可改）、查看自己的提交记录 |
| 教师 | 我的课程 →「数据看板」：5 维度雷达图、情感分布饼图、历史趋势折线图、评语关键词标签云 |
| 管理员 | 配置问卷周期（开放/截止时间）、用户管理、批量 AI 情感分析、导出 Excel 报表 |

### 🔒 匿名保护设计
- 提交时只记录 **学号的加盐 SHA-256 哈希**（`utils/security.py` 的 `hash_student`），数据库不存储原始学号。
- 学号哈希仅用于：① 防止重复提交（`responses` 表 `(questionnaire_id, student_hash)` 唯一约束）；② 让学生查看自己的记录。哈希不可逆，无法反推真实学号。
- 教师端只返回 **聚合统计**，不返回任何单条评价的提交者信息。

## 🛠 技术栈
- **后端**：Python Flask + SQLAlchemy + SQLite + Flask-JWT-Extended + openpyxl
- **前端**：Vue 3 + Vite + Element Plus + Vue Router + Pinia
- **图表**：ECharts（雷达 / 饼图 / 折线）+ HTML 标签云
- **AI**：Ollama 本地模型 `qwen:7b`（情感分析 / 关键词提取），离线时自动降级 jieba 词频

## 📁 项目结构
```
chooseProject/
├── server/                     # Flask 后端
│   ├── app.py                  # 应用工厂 + 蓝图注册 + 错误处理（热重载已开启）
│   ├── config.py               # 配置（数据库 / JWT / 哈希盐 / Ollama）
│   ├── extensions.py           # 扩展实例（db、jwt）
│   ├── models.py               # 5 张表：users/courses/enrollments/questionnaires/responses
│   ├── seed.py                 # 初始化数据库 + 演示数据
│   ├── start.ps1               # 一键启动（依赖检查 + 首次建库 + 启动）
│   ├── requirements.txt
│   ├── services/
│   │   └── ollama.py           # Ollama 情感分析 + 关键词提取（含降级）
│   ├── utils/
│   │   ├── security.py         # hash_student：加盐 SHA-256 学号哈希
│   │   └── auth.py             # role_required 角色权限装饰器
│   └── routes/
│       ├── auth.py             # 登录鉴权
│       ├── student.py          # 学生端：选课 / 提交 / 我的记录
│       ├── teacher.py          # 教师端：课程 / 报告 / 数据看板 / 关键词
│       └── admin.py            # 管理员：课程 / 问卷 / 用户 / 情感分析 / 导出
└── frontend/                   # Vue 3 前端
    ├── package.json
    ├── vite.config.js          # /api 代理到后端 5000 端口
    ├── start.ps1               # 一键启动（依赖检查 + 启动）
    └── src/
        ├── api/index.js        # axios 封装（自动注入 token）
        ├── store/user.js       # Pinia 用户状态
        ├── router/index.js     # 路由 + 角色守卫
        └── views/
            ├── Login.vue
            ├── Layout.vue
            ├── student/        # CourseList / EvaluateForm / MyRecords
            ├── teacher/        # CourseList / Dashboard / Report
            └── admin/          # Periods（问卷周期）/ Users / Analysis
```

## 🚀 快速开始

### 方式一：一键脚本（Windows PowerShell，推荐）

开**两个 PowerShell 窗口**，各跑一个；脚本会自动检查依赖、首次自动建库：

```powershell
# 窗口1：后端
cd server
.\start.ps1
```
```powershell
# 窗口2：前端
cd frontend
.\start.ps1
```

> 若提示脚本被禁止运行（ExecutionPolicy 限制），改用：
> `powershell -ExecutionPolicy Bypass -File .\start.ps1`

启动后浏览器访问 **http://localhost:5173**（请用 `localhost`，不要用 `127.0.0.1`——Vite 默认只监听 IPv6 的 localhost）。

### 方式二：手动命令

**后端**
```bash
cd server
pip install -r requirements.txt
python seed.py        # 首次：初始化数据库 + 演示数据
python app.py         # 启动 http://localhost:5000（已开启热重载）
```

**前端**
```bash
cd frontend
npm install
npm run dev           # 启动 http://localhost:5173
```

### Ollama（AI 情感分析，可选）

未安装时系统自动降级：情感标记为「未分析」、关键词用 jieba 词频，主流程不受影响。

```bash
# 安装：https://ollama.com/download
ollama pull qwen:7b
ollama serve          # 通常安装后自动在 11434 端口运行
```

启用后：学生新提交会自动分析情感；历史数据可在 **管理员 → AI分析/导出** 点「开始批量分析」补算。

## 👤 演示账号（密码均为 `123456`）

| 角色 | 账号 |
| --- | --- |
| 管理员 | `admin` |
| 教师 | `teacher1`、`teacher2` |
| 学生 | `student1`、`student2`、`student3` |

## 🧭 三端使用路径

- **学生**（`student1`）：选课列表 → 待评价课程点「去评价」→ 5 维打分 + 评语提交 → 「我的评价记录」查看。
- **教师**（`teacher1`）：我的课程 → 点某门课「数据看板」→ 查看雷达图 / 情感饼图 / 趋势折线 / 关键词云。
- **管理员**（`admin`）：问卷周期（选课程配开放/截止时间）/ 用户管理（新建账号）/ AI分析导出（选课程 → 批量情感分析 / 导出 Excel）。

> 演示数据中「数据结构（2024春）」已有评价与历史学期趋势，登录 `teacher1` 可直接看到完整看板。

## 📡 核心 API 一览

| 方法 | 路径 | 说明 | 权限 |
| --- | --- | --- | --- |
| POST | `/api/auth/login` | 登录获取 JWT | 公开 |
| GET | `/api/student/courses` | 我的选修课（含问卷开放/已评状态） | 学生 |
| POST | `/api/student/submit` | 提交评价（匿名，按 `questionnaire_id`） | 学生 |
| GET | `/api/student/submissions` | 我的提交记录 | 学生 |
| GET | `/api/teacher/courses` | 我的授课课程（含评价份数） | 教师 |
| GET | `/api/teacher/dashboard/<id>` | 数据看板聚合（维度/情感/关键词/趋势） | 教师 |
| GET | `/api/teacher/report/<id>` | 课程报告（维度均分/分布/情感/趋势） | 教师 |
| GET | `/api/teacher/keywords/<id>` | Ollama 评语关键词提取 | 教师 |
| GET | `/api/admin/courses` | 所有课程（含评价份数） | 管理员 |
| GET / POST | `/api/admin/questionnaires`<br>`/api/admin/questionnaire` | 问卷周期 列表 / 创建 | 管理员 |
| GET / POST | `/api/admin/users` | 用户 列表 / 创建 | 管理员 |
| POST | `/api/admin/analyze-sentiment` | 批量情感分析（可指定 `course_id`） | 管理员 |
| GET | `/api/admin/export/<id>` | 导出该课程 Excel 报表 | 管理员 |

所有非公开接口需在请求头携带 `Authorization: Bearer <token>`；角色不符返回 **403**，无/过期凭证返回 **401**（均为统一 JSON）。

## 🗄 数据库表

| 表 | 关键字段 |
| --- | --- |
| `users` | id, username, password_hash, role(student/teacher/admin), name |
| `courses` | id, name, teacher_id, semester |
| `enrollments` | student_id, course_id |
| `questionnaires` | id, course_id, open_time, close_time, is_active |
| `responses` | id, questionnaire_id, **student_hash**, teaching_method, course_content, homework, interaction, overall, comment, **sentiment**, submitted_at |

## 🔧 开发说明
- **热重载**：后端 `app.py` 已开启 Flask debug 热重载（依赖 `watchdog>=3`），改 `server/` 下任意 `.py` 保存即自动重启；前端 Vite 自带 HMR。
- **重置数据库**：删除 `server/instance/app.db` 后重跑 `python seed.py`（或直接重跑 `start.ps1`）。

## ⚙️ 生产部署提示
- **务必**通过环境变量覆盖 `JWT_SECRET_KEY` 与 `HASH_SALT`（`HASH_SALT` 一旦更换，旧的学号哈希将全部失效）。
- 生产关闭 debug：用 Gunicorn/uWSGI 运行（`debug=True` 会暴露调试器，严禁线上使用）。
- SQLite 换 PostgreSQL：修改 `config.py` 的 `SQLALCHEMY_DATABASE_URI`。
- 前端 `npm run build` 产出 `dist/`，用 Nginx 托管并反向代理 `/api` 到后端。

## 📄 License
MIT（仅供教学演示）
