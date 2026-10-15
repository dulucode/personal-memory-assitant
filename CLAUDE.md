# CLAUDE.md · 个人记忆助手

> 2026-10-15 动态预算与记忆图谱：主对话模型自行完成，默认200步/1800秒安全网，可在设置修改；超限暂停保留检查点，手动继续刷新预算，审批等待不计时。remember_fact新增memory权限，有真实用户/附件逐字引用才自动保存，同主题聚合、保留来源/置信度/历史及待核对冲突；旧记忆批量整理先预览再确认。记忆库保留列表，新增SVG关联图谱、聚焦放大、来源编辑和历史。清单38项，capabilities version6，缓存memory1。见docs/MEMORY_EVOLUTION.md，428项测试426通过2跳过，隔离浏览器验证通过；8000源码服务已加载本轮代码，刷新生效，安装包未重新生成。以下无整体上限/全部写入审批说明为历史记录，以此条为准。

> 2026-10-15 统一工具注册表：ToolSpec(name/description/parameters/permission/handler) 驱动37项工具的模型发现、参数校验、权限与分发；新增14项联网/文件/文档/代码/日期工具。主对话「工具与目录」可查看Schema、管理账号目录授权；文件差异确认与变更冲突检查，代码逐次确认。capabilities version5，缓存tools1，见 docs/GENERAL_TOOLS.md；源码已更新，安装包未重新生成。

> 2026-10-15 源码主对话升级为默认 ReAct：原生工具调用、观察后持续规划、写入统一确认、无轮次上限，后台能力 version4。细节及测试见 docs/CONVERSATION_AGENT.md 和 backend/tests/test_react_loop.py；旧版文档中的 full/12次/100次限制不适用于当前主对话。本次未重新打包安装器。

> 给在这个项目里协作的 AI 用的项目说明。
> **完整交接文档在 [HANDOFF.md](./HANDOFF.md)**（渊源取舍 / 代码级导览 / API 清单 / 数据格式 / 踩坑记录 / 验证约定 / 路线图）。二次开发前先读它，本文件只是速查简版，两者冲突以 HANDOFF.md 为准。

## 当前交接入口（2026-10-13）

- **Windows 1.0.14安装包**：HANDOFF §65；最新对话Agent/Skill、热点/通知待办、岗位简历、统一求职与全站布局已纳入。修复样式漏打包，集中版本号及程序PE信息，Skill持久目录独立，Node/Python冻结工作进程实际执行通过；资源/图标/版本、七类备份/PPT渲染冒烟及41项冻结页面/导出检查通过。仅生成本机安装器，未替用户升级或停止旧服务，SHA与路径见[发布检查](docs/RELEASE_REVIEW.md)。

- **前端布局优化 Skill**：HANDOFF §64（§63为初版）；[源码](docs/skills/frontend-layout-optimizer/SKILL.md)已按用户纠正重写，以ChatGPT内置生图（用户称image2.5）设计为默认先行步骤，覆盖新项目、已有截图改版、预览选定、物件独立生图、按图实现/截图对照及多屏/功能验证；两处安装和ZIP同步，调用名不变。既有几何检查脚本保留，结构/引用/文件一致性/ZIP回读校验通过，本轮仅修改Skill及文档。

- **全站窗口适配**：HANDOFF §62及[布局规则与验证](docs/RESPONSIVE_LAYOUT.md)；主页面统一1680×1080 CSS像素工作区上限、侧栏/状态栏/间距、1000/760px断点和滚动规则，保留猫咪及全部背景装饰；PPT大纲按钮移至标题栏，Vue模板/深挖/编辑器同步适配。新增样式缓存pm55，10组110页面、22项子页面及18项操作、37项求职浏览器检查通过；真实服务无需重启，刷新静态页面，安装包未更新。

- **求职工作台布局落地**：HANDOFF §61及[设计记录](docs/design/career-layout/README.md)；按用户批准的四张内置生图预览重排，保留奶油猫与装饰。顶部岗位下拉，两列总览/分析，外层版本/导出工具栏，板块编辑与实时预览，面试历史进度与本机草稿；历史功能保留。pm54，379项后端378通过1跳过、37项隔离浏览器检查通过；真实8000已支持工作台并提供新静态资源，刷新即可，安装包未更新；没有实测98%相似度。

- **求职工作台整合**：HANDOFF §60及[工作台说明](docs/CAREER_WORKSPACE.md)；三侧栏入口合并为总览/岗位分析/简历/面试，岗位一次填写、一次素材确认，历史按来源ID/唯一完整JD关联，空白/复制/反馈版本，统一计划待办；对话/Skill旧结果定位兼容。工作台kind=career在原SQLite并纳入agents备份，恢复须重新分析；主缓存pm53。379项后端检查378通过1权限跳过，26项隔离浏览器通过；真实8000仍无career接口需手动重启，安装包未更新。

- **岗位简历筛选**：HANDOFF §59及[按岗位制作简历](docs/RESUME_ROLES.md)；AI简历、对话、求职Agent统一先分析素材并确认取舍，再保存独立岗位版。管理经历不套技术指标，other类素材可用；公开调查无匹配则要求补通知，不能假称官方JD。对话capabilities version3，主缓存pm52；360项后端检查359通过1权限跳过，15项隔离浏览器通过，真实8000尚无role_selection需要手动重启。

- **对话热点与通知待办**：HANDOFF §58及[对话Agent说明](docs/CONVERSATION_AGENT.md)；query_ai_news/create_todos，普通对话同样支持，批量原子保存、批准前编辑、阶段期限不编造日期。capabilities version2，缓存pm51；真实后台若仍version1需手动重启，不能把静态前端更新当作后台已加载。

- **对话 Agent 与项目 Skill**：见[使用与开发说明](docs/CONVERSATION_AGENT.md)及HANDOFF §55；项目`.PsnMory/skills`，`/`显式选择，任务级approval/full、技能快照、Python/Node/PowerShell执行、简历/PPT人工确认。测试须同时隔离`PM_DATA_DIR`和`PM_SKILLS_DIR`；不提交用户技能、任务或密钥。安装版尚未更新。

- **源码新阶段**：用户授权开展求职 Agent 第一阶段，见 [使用与开发说明](docs/JOB_AGENT.md) 和 HANDOFF §49；模型选择受限工具、本地 SQLite 任务、引文核对、补充/恢复、独立简历与待办、任务备份。已安装程序和安装包尚未更新。任务引入 SQLite 已获本轮用户授权，其余记忆文件与主前端架构沿用。

- **当前阶段**：项目学习文档整理（HANDOFF §48），[学习指南](docs/PROJECT_LEARNING_GUIDE.md)面向仅有 Python 基础的读者，按实际实现区分模型应用、工作流与 Agent，包含完整技术栈、十四个难点与三阶段练习，配套 22 页 Word。软件功能和版本未改变。§47为73.4秒动态宣传片，编辑与复现见[新版宣传片工程](frontend/promo/studio-motion-2026/README.md)；§46原60秒版独立保留。此前已完成私有GitHub上传（§45）、圆角图标与完整交接（§44）。先读HANDOFF §0与对应段落，再按需读运行、技术交接和展示说明。
- **版本**：源码与本轮生成的Windows安装包 **v1.0.14**；构建自动带入新Vue、完整布局样式及Node/LibreOffice/Poppler，不含个人数据或项目Skill定义；已安装旧程序未自动升级。
- **git**：用户已于2026-10-10授权上传完整项目到私有GitHub。`origin` = `https://github.com/123dulu123/personal-memory-assitant.git`，开发分支 `main`；本地裸备份远端 `backup` = `H:\buffer\personal-memory-backup.git`。GitHub从当前源码快照开始，旧开发历史保存在本地 `master` 及 `backup`，含旧个人样例，不向GitHub推送 `master`、`--all` 或 `--mirror`。私有仓库也不提交真实账号、数据、密钥和构建产物，维护见[GitHub说明](docs/GITHUB.md)。
- **功能全景**：主应用八选项卡（对话/记忆库/待办/统计/AI热点/导入/AI简历/设置）+ 奶油猫主题；AI 简历子应用（`resume-app/`，Vue 3）：多简历管理（§21.3）、记忆库一键初稿（第一人称文风）、模板市场（6 套内置 + 导入模板包/他人简历生成空白模板 + 通用渲染器）、AI 润色/深挖/模拟面试（走本地后端流式代理）、PDF/Word 双导出、对话附简历文件直达生成模板。
- **数据要点**：根目录`accounts.json`、`local-session.json`分别保存哈希和DPAPI保护的自动登录令牌；数据在`data/profiles/<账号ID>/`。旧目录可手动迁移，归属记录为`legacy-claims.json`；原文件仍保留。账号备份六分类并加密身份，换机先注册同名同密码；旧ZIP不能冒充账号备份。源码与安装版根目录独立，先查`/api/backup/source-info`。
- **测试**：本轮原379后端检查378通过1权限跳过，新Python工作进程3项通过；Vue类型/构建与两组输出测试通过，实际冻结页面/编辑/内嵌路由及PDF/Word导出41项通过。`build/packaged-smoke-1.0.14.json`七类备份/账号/迁移/Skill运行/PPT渲染、bundle-audit及icon-audit通过。主缓存pm55、favicon cat2；本轮未升级或停止真实程序，用户升级前应备份并退出旧版托盘。

## 1. 项目一句话

**个人记忆系统**：把用户的个人信息 / 荣誉 / 项目经历存成本地记忆库，用 DeepSeek 支持自然语言问答、聊天自动抽取、文档批量导入。

## 2. 与「记忆系统设计」的关系

本项目从 `../记忆系统设计`（Agent Memory Lab 教学项目）复制改造而来，**只保留三层记忆**：

| 原项目 | 本项目 |
|---|---|
| working/short | 保留（对话上下文 FIFO） |
| episodic/mid | 保留（对话摘要，阈值默认 6） |
| semantic/long | 保留并增强为「个人档案层」 |
| procedural/long | **删除**（无工具调用场景） |
| MCP 工具 / demo 模式 / 教学沙盒 / 动画页 | **删除** |

## 3. 技术栈（不要随意更换）

- 后端 Python 3.11+ FastAPI；前端原生 ES Module（零框架零依赖）
- **例外（2026-10-06 用户批准）**：第八选项卡「AI 简历」是 Vue 3 + Vite + Ant Design Vue 子应用（`resume-app/`），构建产物由 FastAPI 托管在 `/resume/`、iframe 懒加载；主应用本身仍是零框架零构建，不要把子应用依赖引入主前端
- LLM：DeepSeek（`https://api.deepseek.com/v1`，OpenAI 兼容）
- Embedding：任意 OpenAI 兼容服务（默认硅基流动 Qwen3-Embedding-4B）；**未配置/失败时 semantic 检索自动退化为关键词（字符 bigram）打分**
- 持久化：npy 向量 + JSONL（`data/memories.{type}.{tier}.jsonl`）+ `data/attachments/`；不引入数据库。源码运行用 `backend/data/`，安装版用 `%LOCALAPPDATA%\PersonalMemory\data`，可由 `PM_DATA_DIR` 覆盖

## 4. 领域模型

`MemoryItem` 新增字段（仅 semantic 有意义）：`category`（info/honor/project/work/skill/preference/other）、`tags`、`event_time`（自由文本）、`attachments`（Attachment 列表）。标题存 `metadata.title`，来源存 `metadata.source`（manual/chat/import）。

semantic 条目的两种写入语义（见 `summarizer.py` / `api/importer.py`）：
- **fact**：`metadata.key` 存在 → `upsert_by_key`（新值覆盖 + 版本历史）
- **archive**：荣誉/项目等独立条目 → 直接新建，入库前 `find_similar_existing` 同类别标题去重

## 5. 关键 API

```
POST /api/chat                          # 对话（自动固化，返回 consolidated 统计；recall.semantic 条目带 attachments）
GET  /api/memory/entries?category=&q=&sort=   # 档案浏览
GET  /api/memory/episodes               # 对话摘要列表
GET  /api/memory/stats                  # 分类统计
POST /api/memory/entry                  # 手动录入
PUT  /api/memory/entry/{id}             # 编辑（重算重要度 + 重新 embedding）
POST /api/memory/search                 # 语义检索
POST /api/attachments/upload            # 附件上传（返回 Attachment 元数据）
GET  /api/attachments/{file_id}         # 附件取回/预览
POST /api/import/parse                  # 模式一：上传文档 → AI 拆条草稿（不入库）
POST /api/import/files                  # 模式二：文件存档（证书/成绩单等原文件，可多选 → 每文件一条带附件的草稿）
POST /api/import/commit                 # 草稿确认入库（去重；items 可含 attachments）
GET  /api/events                        # SSE
```

## 6. 约定

- prompt 全部集中在 `backend/llm/prompts.py`；抽取输出必须是纯 JSON 数组（用正则提取，解析失败静默跳过）
- settings.json 热重载（mtime 检测）；前端密钥框留空 = 保持原值（`_preserve_secret`）
- 所有持久化写盘走 tmp + rename 原子替换
- 事件流事件类型见 `events/types.py`；导入进度用 `import.stage` 事件
- 单机多账号使用，账号中间件保护API并按ContextVar隔离个人数据；只监听127.0.0.1，跨站写入被同源检查阻止

## 7. 注意事项

- `data/settings.json` 含真实 API Key，已被 .gitignore 排除
- Windows 安装包和 GitHub 审核包见 `packaging/` 与 `docs/DEVELOPMENT.md`；审核包不含真实数据和宣传片媒体
- embedding 维度变更时 `vector_store.add()` 自动重建索引（旧向量作废）
- 扫描版 PDF（图片型）提取不到文本，parse 接口会报「未能提取到有效文本」；
  **文件存档模式（/import/files）不会报错**——图片/损坏文件一律兜底存档，AI 按文件名生成草稿
- LLM 拆条/抽取的 JSON 解析失败是**预期内静默降级**（文件存档退化为文件名启发式），不是 bug
- 检索 prompt 的档案行会携带 `📎附件文件:` 名单，ANSWER_PROMPT 要求 AI 在回答里列出文件名；
  前端 chat.js 再把 recall.semantic 里带附件的条目渲染成可点击文件卡片
