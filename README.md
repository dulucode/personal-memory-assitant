# 个人记忆助手 · Personal Memory

把你的个人信息、荣誉奖项、项目经历存进一个**只属于你的本地记忆库**，随时用自然语言提问找回它们。

新简历默认使用参考布局：居中姓名、两列基本信息、右侧证件照与分项项目介绍；比赛奖项可隐藏、改名或替换为校园经历、开源贡献等补充板块，预览、PDF 与 Word 同步应用。使用说明见 [默认简历布局](docs/RESUME_LAYOUT.md)。

简历生成现在先按**具体岗位职责**筛选素材，展示采用、补充和排除的理由，确认后保存独立岗位版本；助管等岗位优先学生工作与实验室管理，无关技术项目排除。缺少通知时可选择公开网络调查并核对来源，详见[按岗位制作简历](docs/RESUME_ROLES.md)。

> 🤖 **AI Agent / 二次开发者请先读 [HANDOFF.md](./HANDOFF.md)**——项目渊源、代码级导览、API 清单、数据格式、踩坑记录、验证约定都在那里。

完整交接入口：[操作与运行手册](docs/OPERATIONS.md) · [架构、亮点与开发难点](docs/PROJECT_TECHNICAL_GUIDE.md) · [项目展示与面试讲述](docs/PROJECT_PRESENTATION.md)。三份说明按当前实现组织，历史取舍另见HANDOFF。

学习入口：[项目开发学习指南](docs/PROJECT_LEARNING_GUIDE.md)，面向仅有 Python 基础的读者，解释项目与 Agent 的关系、完整技术栈、十四个开发难点及三个阶段的动手练习。正文先讲原理与方案，不要求先读源码；Word 阅读版可用 `docs/build_learning_guide.py` 从同一 Markdown 生成。

- **对话**：跟助手聊天，说过的荣誉/项目/经历会被 AI 自动抽取存入记忆库
- **记忆库**：按类别（个人信息/荣誉/项目/经历/技能/偏好）浏览、搜索、手动录入、编辑、挂附件
- **待办事项**：独立清单，支持手动或聊天新增、编辑、完成、删除、优先级、截止时间和每天／每周／每月重复；每项最多附 10 个文件，原件上传不设应用层大小上限，完成记录保留在历史中，应用打开时提醒到期事项
- **导入（两种模式）**：
  - *文档拆条*：上传简历/笔记/表格（txt/md/docx/pdf/xlsx/csv），AI 拆条 → 预览确认 → 入库
  - *文件存档*：获奖证书、成绩单、毕业证等**原文件**直接导入（图片/PDF/Word 均可），
    每个文件存成一条带附件的记忆；pdf/docx 等会抽取文本辅助 AI 生成描述
- **文件调取**：对话里问"我的获奖证书原件呢"，AI 会说出文件名并在回答下方给出**可点击的文件卡片**，直达查看/下载
- **查询**：自然语言提问（"我 2024 年拿过什么奖"），DeepSeek 结合本地记忆回答，绝不编造
- **待办查询**：在对话中问“我还有哪些没完成的事”“今天要做什么”“哪些已逾期”，直接读取当前待办状态并列出结果
- **AI 热点**：独立页面查询 AIHOT 的过去 24 小时、最近 7 天、当前最热和日报，显示 AIHOT 阅读页与原文链接；匿名只读，无需 API Key
- **AI 简历**：按具体岗位分析记忆与已有素材，人工确认内容取舍后保存独立版本，支持学生/管理/技术补充板块；**多份简历**独立管理，模板市场可导入模板包或他人完整简历（AI 提取版式生成空白模板，也可在对话里附简历文件直接说"帮我生成简历模板"），AI 润色、AI 深挖、AI 模拟面试，导出 PDF 和 Word；简历数据存本机并纳入备份/恢复
- **学术PPT**：当前素材组论文/报告与可选记忆 → 原图提取或手动截图导入 → 可编辑大纲确认 → 正文证据核对 → 可编辑PPTX、预览与QA。原图和概念图共存，Auto按内容安排1–10张，原图充足时不超过3张；数字选项为固定数量，0关闭；没有含图页占比限制。失败记录具体阶段与逐页原因，下载以汇报标题命名，素材和作品按账号保存并纳入备份。
- **对话附文件**：一次选 1～10 个文件，并说“创建待办：明天提交报告，附上这份 PDF”“把文件加到提交报告的待办”或“记住：这是我的项目资料”；助手会创建带文件的待办及关联记忆块、补充已有未完成待办，或创建独立记忆块
- **本地账号**：用户名/密码直接注册，后续启动自动登录；可退出或切换，每个账号独立保存个人数据与模型配置；支持多人备份，换机先注册相同用户名和密码再恢复。

数据存本机：源码模式使用 `backend/data/`，Windows 安装版使用 `%LOCALAPPDATA%\PersonalMemory\data`，账号资料在各自`profiles/<账号ID>/`。调用文字/Embedding模型时相关文本外发，启用视觉理解或生图时相关图片/提示也会发送到所配置的服务。通过聊天新增待办或判断附文件意图时，该步骤发送消息和文件名，不发送文件正文；文档解析与简历/PPT生成是其他流程，可能发送抽取文字。

打开「AI 热点」页时，应用会向 AIHOT 发送匿名 GET 请求；不发送个人记忆、附件或模型密钥。页面数据仅在后端内存中短暂缓存，刷新按钮可重新查询。AIHOT 的个人非商业、公益非商业和组织内部使用免费；面向外部的商业用途需先取得[书面授权](https://aihot.news/terms)。

源码和 Windows 1.0.14 安装包现将 AI 简历、求职 Agent、模拟面试整合为一个 **求职工作台**：按岗位管理总览、分析、简历版本与面试，职责只填一次，素材取舍确认一次，可直接编辑空白简历、保存面试改进版、统一查看准备/练习待办；历史资料保留，对话与项目 Skill 的结果直接打开对应位置。2026-10-13 按已确认的生图参考重排布局，顶部岗位选择、两列总览/分析、简历编辑与实时预览、面试记录与草稿恢复已落地；设计记录见[界面布局](docs/design/career-layout/README.md)，使用与边界见[求职工作台说明](docs/CAREER_WORKSPACE.md)。

全站现已统一窗口适配：笔记本保持桌面分栏，大屏限制工作区宽度并居中，窄窗口纵向排列，常用按钮和长内容滚动方式同步调整，奶油猫背景装饰保留；分辨率与缩放验证范围见[全站窗口适配](docs/RESPONSIVE_LAYOUT.md)。源码页面可按 `Ctrl+F5` 加载新版样式。

这次界面优化的方法已整理为可复用 Skill：[前端布局优化](docs/skills/frontend-layout-optimizer/SKILL.md)，适用于新项目及已有页面改版，默认先用 ChatGPT 内置生图生成前端设计，展示选定后补齐图中素材、按图实现并截图对照，再验证多窗口和真实交互；本机已安装到 Codex 技能目录和项目 `.PsnMory/skills`。

源码和 Windows 1.0.14 包含 **对话 Agent 与 Skill 管理**：对话可调用简历/PPT、记忆、待办、求职和面试工具，也可查询AI热点、将通知拆成一批待办并在批准前修改；普通对话同样支持热点查询和通知待办提取。在输入框键入 `/` 选择本机技能，支持文件夹/ZIP导入、编辑与启停，以及 Python/Node.js/PowerShell 脚本。源码 Skill 位于项目 `.PsnMory/skills`，安装版位于 `%LOCALAPPDATA%/PersonalMemory/.PsnMory/skills`；两处独立，不自动复制，已有技能可导出 ZIP 再导入。每任务可选择需要批准或完全访问，简历草稿与PPT大纲始终人工确认。使用、脚本权限及备份边界见[对话 Agent 说明](docs/CONVERSATION_AGENT.md)。

## Windows 安装版

运行 `PersonalMemory-Setup-1.0.14.exe`，按中文安装向导选择位置与桌面快捷方式，首次启动注册本机账号。升级前先备份并从托盘退出旧版，沿用原安装位置；安装包不含用户账号、数据或密钥，升级和卸载不删除数据。安装完成后从桌面或开始菜单打开，系统托盘可再次打开窗口或退出。安装版自带Python、Node和PPT预览工具；电脑有Microsoft Edge时以无地址栏窗口显示，没有时使用默认浏览器。

图标采用用户提供的猫咪素材导出透明圆角，快捷方式明确引用版本化ICO；升级后自动刷新本应用已有快捷方式，避免同一路径EXE被Windows继续显示为旧图标。

各账号数据位于数据根目录的`profiles/<账号ID>/`。旧未绑定数据保留原样，可在「设置 → 备份与恢复 → 迁移旧版数据」预览目录并用当前账号密码确认导入，无需旧前端导出ZIP；原文件保留，先生成安全备份。新版账号备份含加密的哈希验证信息；换设备需先注册相同用户名和登录密码，再使用备份密码导入，旧无账号验证信息ZIP不能直接冒充账号备份。

本仓库的安装包构建命令：

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

构建要求Windows、Python 3.11、Node/npm、Inno Setup 6、LibreOffice和Poppler；输出在`dist/installer/`，生成前执行资源审计与冻结程序隔离验证。详细操作见[使用说明](docs/USER_GUIDE.md)、[开发与打包说明](docs/DEVELOPMENT.md)和[发布前检查单](docs/RELEASE_REVIEW.md)。已有账号的源码版数据通过备份恢复迁移；历史`migrate_data.py`只复制未绑定根目录，不给新账号分配数据。

完整项目源码保存于私有仓库 [123dulu123/personal-memory-assitant](https://github.com/123dulu123/personal-memory-assitant)，默认分支为 `main`。2026-10-10 经所有者授权上传当前源码快照，包含后端、主前端、Vue简历子应用、PPT渲染源码、测试、打包脚本与交接文档；不包含账号、个人资料、模型密钥、依赖目录、安装包及旧开发历史。换设备拉取源码后，按[运行手册](docs/OPERATIONS.md)安装依赖并构建前端；个人数据通过应用的备份/恢复功能迁移。上传范围与维护步骤见[GitHub说明](docs/GITHUB.md)。

历史脚本 `packaging/prepare_github.ps1` 只生成部分审核素材，不能替代完整仓库，也不要用它作为完整项目备份。

## 架构

源自 [记忆系统设计](../记忆系统设计)（Agent Memory Lab）的记忆引擎，针对个人记忆场景裁剪与增强：

| 层 | 选型 |
|---|---|
| 后端 | Python 3.10+ · FastAPI（异步），Windows发布使用3.11 |
| 前端 | 原生ES Module主应用；Vue3/TypeScript简历子应用 |
| LLM | **DeepSeek**（OpenAI 兼容协议，对话 + 记忆抽取 + 导入拆条） |
| Embedding | 任意 OpenAI 兼容服务（如硅基流动）；**未配置时自动退化为关键词检索** |
| 实时通信 | SSE（事件流：写入 / 检索 / 摘要 / 导入进度） |
| 持久化 | npy 向量 + JSONL 原文 + attachments 附件目录；求职 Agent 任务使用账号内本地 SQLite |
| 检索 | numpy 余弦相似度 + 重要度加权；类别/标签/时间过滤 |

**记忆模型**（三层）：

```
working/short   当前对话上下文（内存FIFO，写入/删除/溢出同步持久化）
episodic/mid    历史对话摘要（JSONL，每轮满阈值自动生成）
semantic/long   个人档案记忆（向量+JSONL）★ 手动录入 / 聊天抽取 / 导入都落这里
                    └ 领域字段：category 类别 / event_time 发生时间 / tags 标签 / attachments 附件
```

待办有独立的 `todos.json` 状态库；问“未完成事项”时以它为准，已完成任务不会因为旧对话摘要而重新出现。重复任务完成后，已完成记录留在历史，同时生成下一次未完成项。

待办和关联记忆块可引用同一份原文件；删除待办时会一并删除其专属关联记忆块，仅当其他待办与记忆块均未引用该文件时才删除原件。PDF、Word、TXT、Excel、PPT、ZIP/7z/RAR 等都可作为原文件保存与下载，原件上传只受本地磁盘空间约束；上传界面显示动态进度并可取消传输。每条待办或记忆块最多关联 10 个文件，满额后可取消新文件或指定一个旧文件替换，聊天给已有待办补文件时同样会弹出替换选择。文件存档会逐个上传所选原件，取消后保留已生成的草稿。文档拆条仍限 30 MB；文件存档对不超过 20 MB 的 txt/md、docx、pdf、xlsx/xlsm、csv 尽力提取正文，较大文件、PPT、压缩包和旧版 Office 文件只保存原件并根据文件名与用户描述建档。

每轮对话后的自动固化分两类：
- **fact**（姓名/职业/偏好等可变字段）→ 按 key upsert，新值覆盖旧值并记版本历史
- **archive**（荣誉/项目/经历/技能）→ 独立成条，带标题/时间/标签，同类别标题去重

## 启动

### 1. 安装依赖

```bash
cd personal-memory/backend
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. 配置 API Key

先启动并注册/登录，在「设置」中填写当前账号的模型配置；不要把模型密钥写到旧根目录`backend/data/settings.json`期待新账号自动读取。账号配置保存在`profiles/<账号ID>/settings.json`。以下为字段示意，不应提交真实密钥：

```json
{
  "llm": {
    "base_url": "https://api.deepseek.com/v1",
    "api_key": "sk-你的DeepSeek密钥",
    "model": "deepseek-chat"
  },
  "embedding": {
    "base_url": "https://api.siliconflow.cn/v1",
    "api_key": "sk-你的embedding密钥",
    "model": "Qwen/Qwen3-Embedding-4B",
    "dimension": 2560
  }
}
```

- DeepSeek API Key：https://platform.deepseek.com 申请
- embedding 部分可留空 —— 检索会退化为关键词匹配，填上后语义检索更准
- 也可以启动后在网页右上角 ⚙ 设置里填写（留空 = 保持原密钥），改完即时生效，无需重启

### 3. 启动

```bash
# 在 personal-memory 目录下（venv 已激活时）
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
# 或不激活 venv，直接用完整路径
backend\.venv\Scripts\uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

打开 http://localhost:8000 （API 文档： http://localhost:8000/docs ）

## 使用建议

1. **先喂存量资料**：到「导入」页上传简历 / 荣誉列表 / 项目文档，预览确认后入库
2. **证书原文件单独存档**：用「导入 → 文件存档」上传获奖证书、成绩单、毕业证等原文件
   （图片类文件 AI 只能凭文件名识别，建议在草稿里把标题改成正式全称并补上年份）
3. **日常闲聊补全**：对话里随口说"我上个月拿了 xx 奖"，会自动抽进记忆库
4. **重要内容手动核**：记忆库支持手动录入 + 编辑 + 挂证书照片等附件
5. **随时提问**："我拿过哪些奖""XX 项目我负责什么""我的成绩单原件在哪"——
   回答下方会出现本轮调取的存档文件卡片，点击即看原文件
6. 事件流面板能实时看到每条记忆的写入 / 召回 / 摘要过程
7. 待办可在顶部「待办事项」页管理并附最多 10 个文件，也可在对话里同时发送文字和文件；满额时可指定旧附件替换，若时间不明确，请在待办页补充准确截止日期

## 目录结构

```
personal-memory/
├── packaging/                 # 安装版入口、图标生成、Inno Setup 与 GitHub 审核包脚本
├── docs/                      # 用户说明、开发说明、发布前检查单
├── backend/
│   ├── main.py                 # FastAPI 入口 + 路由挂载
│   ├── config.py               # settings.json 加载 / 热重载
│   ├── todos.py                # 待办状态、附件字段与重复任务
│   ├── todo_chat.py            # 待办查询与纯文本聊天新增
│   ├── file_chat.py            # 附文件聊天意图识别
│   ├── todo_memory.py          # 待办关联记忆与共享文件清理
│   ├── api/
│   │   ├── chat.py             # POST /api/chat（对话 + 附文件自动写入）
│   │   ├── memory.py           # 档案 CRUD / 浏览 / 检索 / 统计
│   │   ├── todos.py            # 待办 CRUD / 完成历史
│   │   ├── attachments.py      # 附件上传 / 预览 / 引用保护
│   │   ├── importer.py         # 批量导入（解析 + 拆条 + 确认入库）
│   │   ├── settings.py         # LLM/Embedding 配置 + 连通测试
│   │   └── events.py           # SSE 事件流
│   ├── memory/                 # 三层记忆引擎 + 检索 + 固化
│   ├── llm/                    # DeepSeek 客户端 + 全部 prompt
│   ├── persistence/            # npy 向量 + JSONL
│   ├── events/                 # 内存事件总线
│   └── data/                   # 源码模式运行时数据；安装版使用 LocalAppData
└── frontend/                   # 单页应用（对话 / 记忆库 / 待办事项 / 导入）
```

## 隐私

求职材料准备后可进入「模拟面试」，结合岗位、可选简历和记忆逐题练习、获得回答反馈并保存练习待办；使用与运行边界见 [模拟面试 Agent](docs/INTERVIEW_AGENT.md)。

- 记忆原文、向量、附件只存本机数据目录；源码版为 `backend/data/`，安装版为 `%LOCALAPPDATA%\PersonalMemory\data`
- 对话、抽取、导入、简历/PPT内容生成可能外发相关文本；视觉理解与生图按启用功能发送相关图片或提示
- `settings.json` 含 API Key，已被 .gitignore 排除，不要提交或外传
