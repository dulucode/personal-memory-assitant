# HANDOFF.md · 个人记忆助手 · Agent 交接文档

> **当前入口（2026-10-16）**：先读本节及 §0，再读 §66「ReAct、统一工具与记忆演进交接」。当前源码已完成自主工具循环、38 项可发现工具、动态执行预算、带来源和置信度的自动语义记忆、记忆合并及可聚焦图谱；详细说明见 `docs/CONVERSATION_AGENT.md`、`docs/GENERAL_TOOLS.md`、`docs/MEMORY_EVOLUTION.md`。用户本次明确授权提交并同步 GitHub 的 `origin/main`；仅配置 `origin`，历史 `backup` 推送要求不适用于当前远端配置。
>
> **源码与安装包分开核对**：源码能力版本为 6，静态缓存为 `memory1`；应用版本号仍为 1.0.14。§65 的安装包生成于 2026-10-13，未包含其后这三轮功能，不能用应用版本号推断安装包已包含最新源码。以下按日期保留的旧限制、服务状态及发布授权仅供历史追溯，以本节、§66 和用户最新指令为准。

> 2026-10-15 动态执行与记忆演进（最新）：agent_safety预算默认200步/1800秒，可配置；模型自主finish/request_input，超限paused保存观察，人工continue重置预算，审批不重置、不计等待时间。remember_fact统一注册为memory权限，无逐条审批，程序核对任务中真实用户/已读附件ID和原文，正文保存引文，同主题聚合、来源/置信度/理由/历史及冲突待核对；旧聊天兼容入口同样核对用户原文。knowledge.py派生图谱，不新增图数据库；整理建议每批120条，原文与合并预览后人工apply，指纹过期拒绝，JSONL单次提交，旧条目merged_into保留历史并解析旧ID。详情支持来源时间/引文/置信度编辑及冲突核对，更新先准备副本再提交，取消不留未落盘内存修改。前端沿用原生ESM/奶油猫，图谱缩放聚焦与窄屏；清单38项、能力v6、缓存memory1。docs/MEMORY_EVOLUTION.md为完整说明，428项测试426通过2 Windows权限跳过、隔离浏览器7项数据断言与实际UI操作通过，1440/1280/390px截图已检查，模型为合成响应。真实8000已核对进程并加载新版，未改真实记忆和模型配置，安装器未重新生成；本地提交，不推origin，当前无backup远端。以下无整体上限/全部写入审批说明为历史记录。

> 2026-10-15 通用工具与统一接口：现有23项+新增14项可发现工具全部由backend/tool_registry.py的ToolSpec注册，描述/Schema/权限/处理函数共用同一清单；模型按原生tools选择，Decision不再维护工具枚举。简历/PPT两个内部提交工具也注册但不向模型暴露。前端「工具与目录」显示定义并保存当前账号agent_tools.allowed_directories；文件授权、差异确认、冲突检查、Python/PowerShell完整代码确认、文档/网页分段与日期计算已实现。capabilities version5，缓存tools1。见docs/GENERAL_TOOLS.md及backend/tests/test_general_tools.py；本次未更新安装包。

> 2026-10-15 主对话 ReAct 更新：默认自动规划，使用设置中模型的原生 tools/function calling；完整 assistant/tool 消息按调用ID配对，审批检查点后继续。查询自动执行，所有写操作含生成/导出统一批准，full不再绕过；原12次/100次限制已移除，不增加整体超时或主对话取消按钮。新增记忆/待办修改删除、待办完成、附件分段读取和简历查询。工具失败作为观察返回模型，重试写入再次确认。能力 version4/strategy=react，前端缓存react1。见 docs/CONVERSATION_AGENT.md、backend/tests/test_react_loop.py。安装包未更新。

> 最近安装包交付记录：§65「Windows安装包1.0.14」（2026-10-13）；§64为生图先行Skill，§61–62为此前前端实现。当前源码交接入口为§66。

> **本文档是后续 AI agent 的第一读物**。任何二次开发 / 完善 / 排障前，先通读本文。
> 配套文档：`README.md`（用户启动说明）· `CLAUDE.md`（速查入口）· `docs/USER_GUIDE.md` · `docs/DEVELOPMENT.md`。项目文档以本次核对的事实为准；用户当前指令及系统、开发者指令优先于本文。
> 按当前功能组织的完整交接：[`docs/OPERATIONS.md`](docs/OPERATIONS.md)（安装/源码/迁移/备份/简历/PPT/发布操作）、[`docs/PROJECT_TECHNICAL_GUIDE.md`](docs/PROJECT_TECHNICAL_GUIDE.md)（架构、实现亮点、十二类难点及验证）、[`docs/PROJECT_PRESENTATION.md`](docs/PROJECT_PRESENTATION.md)（展示、面试讲述与演示）。历史段落不再作为当前操作命令的唯一来源。
> 最后更新：2026-10-16。当前功能与验证见§66，最近安装包见§65；学习指南见§48，宣传片见§47，首次GitHub上传与历史隔离见§45，账号与打包架构见§41。历史记忆引擎的“v1.1”、能力版本和静态缓存版本不等于安装包版本。

---

## 0. 30 秒速览

- **一句话**：本地个人记忆库（DeepSeek 问答 / 聊天自动抽取 / 文档导入 / 原件存档）+ AI 简历工坊（Vue 子应用：多简历管理、记忆库一键生成初稿、模板市场与自定义模板导入、AI 润色/深挖/模拟面试、PDF/Word 双格式导出）+ 学术PPT 工坊（scholar-ppt-cn 方法论落地：论文/记忆库 → 大纲确认 → 可编辑 PPTX + 渲染预览 + 确定性 QA）。项目对用户的战略意义见 §21（求职武器 + 随身助理 + 面试讲述素材三合一）。
- **技术栈**：Python FastAPI（异步）+ 原生 ES Module 主前端 + npy 向量 / JSONL 记忆持久化；Agent 任务与求职关系使用 SQLite。Vue 3 简历子应用位于 `resume-app/`，构建后由 `/resume/` 托管；3D 背景使用 threeui vendor 包，PPT 使用 Node + PptxGenJS、LibreOffice 和 Poppler。记忆图谱由已有记忆派生，未引入图数据库。
- **当前成果**：主对话原生 ReAct 循环、统一 ToolSpec 工具发现与权限、38 项工具、动态步数/超时安全网、自动 semantic 记忆与来源校验、同主题归并/人工整理及交互图谱已完成。求职工作台、简历/PPT和原有记忆/待办/备份功能保留。最新功能及验证范围见§66。
- **运行状态**：上轮源码服务已在 `http://127.0.0.1:8000/` 加载能力版本6，应用版本1.0.14；接手时重新核对 `/health` 与能力接口，不依赖文档中历史进程号。源码由 FastAPI 同时提供主前端；Vue 简历源码变更后仍需单独构建。本轮文档与提交操作不需要重启服务。
- **git**：项目目录 `D:\codex work\personal-memory-assitant`，分支 `main`，唯一配置远端 `origin` = `https://github.com/123dulu123/personal-memory-assitant.git`。2026-10-16用户再次明确授权同步当前项目。旧47条开发历史的隔离背景见§45，历史 `backup` 远端当前未配置；仅推 `main`，不使用 `--all`/`--mirror`。同步流程见 `docs/GITHUB.md`。
- **本机环境**：2026-10-16核对源码解释器 `backend/.venv/Scripts/python.exe` 为 Python 3.13.9；后端测试使用该路径。打包使用独立 `packaging/.venv/`，下次构建前重新核对解释器及依赖，不沿用历史版本推断。

### 0.1 接手顺序与当前阶段

1. 先读本节快照和§66，再读三份功能文档；涉及旧模块时按需查阅其历史章节。
2. `git status --short` 应为空；核对 `/health` 与 `/api/backup/source-info`，确认服务与数据目录（源码 `backend/data/` 与安装版 `%LOCALAPPDATA%\PersonalMemory\data` 相互独立）。
3. **当前所处阶段**：最新 ReAct、通用工具和记忆演进源码已完成，本轮补齐交接并按用户授权同步 GitHub。现有安装包未重建；真实模型的规划和记忆语义质量尚需用户实际使用验证，已有自动化测试使用合成模型响应。
4. 提交后核对远端配置和用户授权再同步；本轮授权目标为 `origin/main`，当前没有 `backup` 远端。保留此前约定：用户每周日手动导出加密 ZIP，**2027-02 起功能 freeze 只修 bug**；范围以用户最新指令为准。

### 0.2 已完成工作与已确认需求

| 模块 | 已完成和用户已确认的行为 | 主要代码 |
| --- | --- | --- |
| 主对话 ReAct 与动态预算（§66） | 模型自主规划/调用/观察/停止；审批检查点恢复；默认最大200步、1800秒，可配置，超限暂停后手工继续 | `backend/conversation_agent.py`、`backend/agent_safety.py` |
| 统一工具（§66） | ToolSpec 统一名称、描述、参数 Schema、权限与执行器；38项可发现工具及2项内部提交工具 | `backend/tool_registry.py`、`backend/general_tools.py` |
| 记忆演进（§66） | 自动记忆须匹配真实用户/附件引文；来源/置信度/历史/冲突；人工预览合并，图谱选择聚焦和缩放 | `backend/memory/knowledge.py`、`frontend/components/memory-*.js` |
| 对话、记忆、待办、统计、导入、设置 | 既有功能保留；待办与长期档案独立，附件共享引用和最多 10 文件规则保留 | `backend/api/`、`backend/todos.py`、`frontend/components/`，细节见 §3、§14–15 |
| AI 简历 · 基础（§19） | 第八选项卡托管 Vue 子应用（奶油金换肤）；AI 走本地后端流式代理（密钥不出后端）；记忆库一键生成初稿（个人信息补空、板块追加去重） | `resume-app/`、`backend/api/resume.py`、`frontend/components/resume.js` |
| AI 简历 · 模板与导出（§20） | 模板市场导入（模板包 ZIP / 他人简历→AI 推测空白模板，内容不保留）；通用渲染器 custom 模板；内置模板 6 套；Word 导出（python-docx）+ PDF；删除「简历模板设计」「模型与数据」页；第一人称文风（初稿 AI 改写 + 润色提示词约束） | `resume-app/src/template/custom/`、`backend/llm/prompts.py` |
| AI 简历 · 多简历（§21.3） | `data/resumes/<id>.json` 多份简历独立管理；导航切换器（新建/重命名/删除）；旧单文件自动迁移；旧备份兼容恢复；对话附简历文件可直接生成模板入库 | `resume-app/src/store/useResumeMeta.ts`、`backend/api/resume.py` |
| AIHOT Skill | 本机已安装到 `C:/Users/Win11/.agents/skills/aihot/`；`.aihot-actor-id` 为 `4338746a-f3ea-4352-b19c-842fe5e63970`，是 actor 标识而非 API Key | Skill 文件在项目外；应用适配在 `backend/aihot.py` |
| AI 热点页面 | 默认过去 24 小时，可切换近一周、最热、日报；匿名 GET、无需 API Key；缓存 300 秒 | `backend/api/aihot.py`、`frontend/components/aihot.js` |
| 全站布局 | **左侧浮层侧栏**（§23）：品牌区+菜单（含分隔线与新「帮助」视图）+底部睡猫在侧栏，状态胶囊+模拟时钟+数字时间右上悬浮，主区圆角浮层卡片；10 个定制 SVG 图标在 `frontend/assets/icons/`；简历工作台窄窗适配见§40 | `frontend/index.html`、`frontend/styles.css`、`frontend/app.js` |
| 学术PPT · v1.0.7（§22） | 第九选项卡（原生 DOM 组件，非 iframe）；场景×叙事预设 + 记忆库取材 + 大纲编辑确认 + PptxGenJS 模板直出 + LibreOffice 渲染预览 + scholar-ppt-cn 确定性 QA；产物纳入备份第六分类 presentations | `backend/api/ppt.py`、`backend/pptgen/`、`backend/pptqa/`、`frontend/components/ppt.js` |
| 备份恢复 | 六个分类（memory/todos/resumes/presentations/llm_key/embedding）、两种 ZIP、预览可选、默认合并去重；resumes 类含多简历目录与自定义模板；presentations 类为整目录（跳过 _drafts/_uploads） | `backend/api/backup.py`、`frontend/components/settings.js` |
| 导出与保存 | 真实进度/速度/ETA、可取消、精确 Content-Length（v1.0.5 修复 0% 问题） | §0.3、§17–18 |
| Windows 发布 | 中文安装向导、用户级安装、托盘退出、Vue简历与Node/LO/Poppler；资源审计及冻结冒烟，图标修复见§44 | `packaging/` |

图片采用用户提供的现成素材：眼镜猫 → `cat-logo.png`，云朵睡猫 → `sleepy-cat.png`，探头迎宾猫 → `peeking-cat.png`；`memory-book.svg` 是项目中的书本装饰。主应用素材位于 `frontend/assets/`，无需重生图片。没有进行“90% 相似度”的量化测量，不应把接近参考图表述为经过测量的结论。

AIHOT 适配只请求 `https://aihot.news/api/v1`，不发送个人记忆、附件或模型密钥。读取本机 Skill actor 文件并加入 User-Agent；其他机器缺少该文件时仍能匿名查询，不要把本机 Skill 文件或 actor 文件当作已嵌入安装包的资源。当前会话已发现该 Skill；接手若列表未出现它，再核对对应 Agent 的 Skill 发现机制/新会话，应用内热点查询不依赖 Agent 会话刷新。

### 0.3 备份问题、修复与不能混淆的行为

- **分类完整性**：勾选 `memory`/`todos` 时即使为空也写入对应数据文件；记忆包括持久层及当前工作记忆快照。预览按 manifest 显示空分类；只选待办也会包含共享附件原件。先核对来源目录与数量，不能把独立目录中的空数据误当作漏导出。
- **两种格式**：默认 `encrypted`，设置密码后整包使用 AES，Windows 自带解压器不支持不等于 ZIP 损坏；`compatible` 外层为普通 ZIP，记忆/待办可直接解压，模型配置放在 AES 加密的 `settings/protected-settings.zip`。勾选密钥类时密码至少 4 位。旧整包 AES 备份仍可恢复。
- **恢复流程**：选择 ZIP → 填密码 → “开始导入”；预览非必需。默认 `merge`，按 ID 去重并保留已有数据；导入 semantic 条目不沿用来源 `vector_id`，避免指向目标库其他向量；不会在此交接轮做真实恢复测试。
- **文件错误**：明确区分 0 字节、结构/完整性异常、缺少密码、密码不匹配和解密组件问题。历史检查中曾发现一个实际 0 字节的导出文件；另存为会先创建占位文件，只有保存完成的 ZIP 才能用于恢复，不应把所有失败归因于密码。
- **性能与进度**：DEFLATE level 1；视频、图片、PDF、Office ZIP 和压缩包等跳过再次压缩，整包 AES 仍有效；附件以 1 MiB 读写并预留 ZIP64。后台扫描显示文件数，打包显示当前文件/序号、总数量、字节、ZIP 大小、最近约 5 秒速度、用时、预计时间和停滞时长；前端 350 ms 轮询。
- **取消**：后台线程按数据块检查取消事件并清理临时 ZIP；前端 `AbortController` 支持旧接口等待及保存时取消，取消文件写入不会提交完成包。浏览器原生下载阶段由下载列表管理。
- **旧后台导致的 0% 和慢保存**：2026-10-05 用户截图访问 `localhost:8000`，实际后台仍为 v1.0.0，尽管静态页面已更新。旧 `StreamingResponse(BytesIO)` 按二进制换行生成大量小块，又没有 Content-Length；前端逐块文件写入造成额外开销。v1.0.5 兼容导出改成固定 1 MiB 块并返回精确 Content-Length，任务下载也用 1 MiB；前端合并小块后写入，有长度时显示百分比，无长度时显示“总大小未知”、已接收/已写入大小。
- **历史重启**：用户明确同意中断未完成导出后，已核对 8000 的进程及其工作区 Python 父进程，只重启对应源码后台到 v1.0.5；真实小范围下载与 AES 校验成功，重启前后持久记忆/待办/配置/向量哈希一致。**这条是 10 月 5 日的记录，不表示源码后台现在仍在运行**；10 月 6 日核对为未监听。

### 0.4 验证证据与交付产物

**当前基线**：上轮全量 `backend/tests/` 共 **428 项，426通过、2项Windows权限相关跳过**，之后最新记忆专项22项通过；证据及范围见§66。运行前必须将 `PM_DATA_DIR` 和 `PM_SKILLS_DIR` 设置为绝对隔离路径，再导入应用模块。以下旧浏览器脚本及70项基线属于历史记录，不能代替当前回归结果。学术PPT 历史端到端脚本 `build/e2e_ppt.py` 会调用真实模型，执行前按用户实际授权处理。

以下为 **2026-10-05** 的历史测试记录（v1.0.5 备份专项），保留作背景：

| 验证 | 已记录结果 | 证据与范围 |
| --- | --- | --- |
| 隔离后端单测 | 27 项通过，其中 `test_backup_export.py` 有 6 项 | `backend/tests/`；验证 AES 媒体、分块进度、取消清理、旧下载长度；ZIP64 使用模拟大文件长度验证，未实际压入多 GB 文件 |
| 四类数据往返 | AES/通用 ZIP 均可导出、预览和恢复；密码校验、附件、工作记忆、合并/去重、空分类通过 | `build/backup-roundtrip-qa.py` / `.log`；独立 `PM_DATA_DIR`、合成配置/数据，浏览器验证“开始导入”可见及无需先预览 |
| 大附件与进度 | 128 MiB 合成附件：默认压缩约 4.66 秒，优化约 0.80 秒（约 5.84 倍）；真实 API 分块进度、取消后重试、保存关闭通过 | `build/backup-progress-qa.py` / `.log`；浏览器进度测试模拟慢磁盘以观察状态，速度比为本机合成附件测量，不是所有真实备份的承诺 |
| 小块保存回归 | 16,385 个输入块合成 5 次写入；逐字节一致、已知/未知长度、取消不提交半包通过 | `build/backup-save-qa.py` / `.log`；模拟文件句柄，非对用户实际保存目录的磁盘测速 |
| 打包自检 | v1.0.5 的导出、恢复、通用 ZIP、实时进度字段/取消路由、文件选择入口均通过 | `packaging/launcher.py::_smoke_backup`；结果 `%TEMP%/personal-memory-packaged-smoke.json`，该文件可能被后续构建覆盖 |
| 静态核对 | 当时 Python 编译、JS 语法检查、`git diff --check` 通过 | 新功能测试与用户大包最终验收应分开记载 |

`build/`、`dist/` 被 git 忽略：上述脚本/日志是本机验证辅助，其他机器只有源码 checkout 时可能不存在。可长期携带的回归测试在 `backend/tests/`，不要把生产数据或私密备份复制到仓库来补齐证据。

- 安装包：`H:/buffer/个人记忆助手/personal-memory/dist/installer/PersonalMemory-Setup-1.0.5.exe`，40,282,737 字节。
- SHA256：`fed097238dd65213b441a269511452776004f3d14189510c58493e4d664f0a89`，相邻 `.exe.sha256` 文件已核对。
- 历史 v1.0.0–v1.0.4 安装包仍在 `dist/installer/`；不要误交付旧版，也不要未经要求删除它们。
- 构建日志：`build/installer-build-1.0.5.log`；Python 解释器/构建方法见 §0、`docs/DEVELOPMENT.md`。`packaging/build.ps1` 的 UTF-8 BOM 必须保留，Windows PowerShell 5 曾因无 BOM 的中文脚本解析失败。

### 0.5 git 历史记录（2026-10-07；当前状态见§0及§66）

两个月累计改动已于 2026-10-06/07 模块化提交，**工作区干净**。历史即文档，`git log --oneline` 可查：

```
c0f47a6 [feat] P1 多简历支持（resumes/<id>.json + 迁移 + 切换器 + 备份适配 + 三 bug 修复）
e23aa93 [docs] 交接文档更新至 v1.0.6（§19-21）
415bd0a [feat] 融合 AIResume 简历子应用（两轮全部功能）
25cd75e [feat] AI 热点页与备份导出进度/取消优化（v1.0.5 遗留归档）
5917da0 [fix] reminders 路由路径归位（此前的最后一步）
```

- **历史备份远端**：当时 `backup` 指向 `H:\buffer\personal-memory-backup.git`。当前未配置该远端，不执行历史 `master` 推送命令。
- **授权已更新**：此处原先的“GitHub 推送未授权”已被2026-10-10首次上传授权及2026-10-16本次同步授权取代；当前按 `docs/GITHUB.md` 同步 `origin/main`。`dist/github-ready/` 是早期审核产物，不作为当前发布源。
- 密钥与数据不入库：`backend/data/*`、`resume-app/node_modules|dist`、`frontend/resume/` 均已 gitignore（`frontend/resume/` 是子应用构建产物，换机需重新构建）。

### 0.6 历史待办与限制（2026-10-07；接手先看§66）

以下是当时记录，包含后来已实现的多账号、安装包及 GitHub 同步等事项，不代表当前待办清单；涉及备份性能等旧问题应先核对源码与后续记录。

1. **行动规划 v1 进行中（§21）**：P0/P1 完成；当前等用户完成"记忆库内容重建"（目标 4 周真实条目 ≥100），之后 P2：两条线简历初稿 → 打磨 → 打包 v1.0.6 → 模拟面试 + 项目门面。用户周日的第一次加密备份是否执行，接手时可顺带确认。
2. **v1.0.6 安装包未构建**：打包前需按 §19.5 清单对齐版本号、把 `frontend/resume/` 拷入打包暂存（先跑 `resume-app` 构建），并检查 launcher 冒烟。
3. **真实大备份复测**：v1.0.5 时代的大备份最终复测始终未收到用户反馈，推广到多简历时代仍适用；用户备份时顺带收集。
4. **已有自动备份尚未统一**：`auto_backup()` 启动时后台执行，附件整体读内存、ZIP 未加密且含密钥；与手动导出不同级，未获得用户要求前不要声称已修。
5. **大型恢复的资源成本**：恢复仍整体进内存；最多 500 条缺向量记忆会调 embedding，耗时受网络影响。
6. **外部依赖**：AIHOT 需要网络；关键词搜索只是后端接口，UI 无搜索框。
7. **不要抢跑**：OCR、语义去重增强、多用户等旧路线图是建议非授权；GitHub 发布等授权；2027-02 freeze。

只读接手命令（PowerShell，在项目根目录）：

```powershell
git status --short
Invoke-RestMethod http://127.0.0.1:8000/health  # 源码未启动时连接失败属运行状态，不等于代码损坏
$pmPort = (Get-Content "$env:LOCALAPPDATA\PersonalMemory\port.json" -Raw | ConvertFrom-Json).port
Invoke-RestMethod "http://127.0.0.1:$pmPort/health"
Invoke-RestMethod "http://127.0.0.1:$pmPort/api/backup/source-info"
```

如后续需要回归测试，必须先显式隔离数据再导入应用模块：

```powershell
$env:PM_DATA_DIR = Join-Path $PWD 'build\handoff-test-data'
backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
Remove-Item Env:PM_DATA_DIR
```

这些测试命令仅用于后续经任务需要的验证，本次交接更新未执行它们；勿设置真实目录后运行恢复/删除测试。

---

## 1. 铁律（违反必出事故，先读这节）

1. **用户真实数据不可污染**。源码 `backend/data/` 与安装版 `%LOCALAPPDATA%/PersonalMemory/data` 都可能是真实数据。测试写入必须用临时 `PM_DATA_DIR`、临时存储或 mock（见 §8）；不能以“先建再删”或“测试后还原”为理由直接测试生产库。用户实际迁移/恢复按任务授权执行，并先保留可恢复的备份。
2. **密钥保密**。`backend/data/settings.json` 含真实 DeepSeek / 硅基流动 API Key：不打印、不复制进对话、不提交 git（已被 .gitignore 排除）。
3. **前端架构：主应用零框架、零构建**（原生 ES Module；不引 React/Vue 到主应用、不加打包步骤）。
   **例外（2026-10-03 用户批准）**：3D 背景通过 importmap + esm.sh 运行时引入 React@18 / three@0.165 /
   threeui 官方组件（NebulaBackground），vendor 包自托管在 `frontend/assets/vendor/threeui.mjs`（MIT）。
   three-bg.js 全链路降级：reduced-motion / WebGL 不可用 / CDN 失败 / 渲染验证失败 → 隐藏容器回退 CSS 背景。
   ES Module 特性不变：**任何一个导入失败，整条模块链瘫痪**（真实踩过，见 §9）。
4. **所有 LLM 调用必须 try + 静默降级**。抽取/拆条 JSON 解析失败、网络抖动都是预期内情况，绝不能让一个 LLM 失败炸掉整个请求。
5. **Prompt 只写在 `backend/llm/prompts.py`**。LLM 输出 JSON 时必须捕获解析错误并校验字段；既有抽取器用正则提取 JSON，`file_chat.py` 只接受纯 JSON 或完整代码围栏，避免从混杂文本中猜测意图。
6. **单用户单机设计**。无鉴权、只监听 127.0.0.1；没有开放 CORS 中间件，带 Origin 的写请求由 `backend/main.py` 同源检查拦截跨站写入。它不等于用户鉴权，不可直接上云。
7. **语义检索可降级**。embedding 未配置/失败时自动退化为关键词检索（`semantic._read_keyword`），系统只靠 DeepSeek 一个 key 也能跑。别破坏这个降级链。

---

## 2. 项目渊源与取舍（从哪来，为什么长这样）

本项目由同目录的 `../记忆系统设计`（Agent Memory Lab，一个 90 分钟教学演示平台）**复制改造**而来，记忆引擎核心沿用，产品形态完全重做。

| 原项目资产 | 本项目处理 | 理由 |
|---|---|---|
| working/short（对话 FIFO） | **保留** | 会话上下文必需 |
| episodic/mid（对话摘要） | **保留**（晋升阈值改 6） | "我们之前聊过…" |
| semantic/long（持久事实+向量） | **保留并增强为"个人档案层"** | 核心数据层，加了领域字段 |
| procedural/long（工具技能） | **删除** | 无工具调用场景，删除后引擎更简单 |
| MCP 工具链（client/settings/工具循环） | **删除** | 个人记忆不需要外部工具 |
| demo/chat 双系统模式、教学沙盒、场景剧本、动画页、KPI 带、4×3 矩阵 | **删除** | 教学专用 |
| SSE 事件流、事件详情面板 | **保留** | 让用户看见"记了什么" |
| npy+JSONL 持久化、numpy 余弦检索、原子写盘 | **保留** | 本地零依赖设计成立 |
| 奶白粉设计系统（styles.css 前 1409 行） | **保留结构，2026-10 整体换肤为暖黄奶油 v6**（--rose-→--gold-、--lav-→--tea-） | 用户偏好暖黄；色值映射见 styles.css 头部注释 |
| OpenAI 兼容客户端 | **改造**：LLM→DeepSeek；embed 失败返回 `(None,0)`（原为 mock 向量） | 支持单 key 降级 |

**新增**（原项目没有的）：档案领域字段、三种录入通道（手动表单 / 聊天抽取 / 文档拆条 / 文件存档）、附件系统、重要度按档案类别重算、中文 bigram 关键词兜底检索。

---

## 3. 核心数据流（理解这些才能动手）

### 3.1 三层记忆

```
working/short   当前对话消息 FIFO（内存，重启即清——设计如此，长期内容都沉淀在下两层）
episodic/mid    对话摘要（JSONL，每累积 promotion_threshold=6 条 working 消息写一条）
semantic/long   ★个人档案（向量+JSONL），所有持久记忆的唯一归宿
```

### 3.2 每轮对话流水线（`api/chat.py`）

```
用户输入 → 写 working/short
        → retriever.recall()：working 最近8条 + episodic 关键词 + semantic 向量(或关键词兜底)；
        列举类问题（"哪些/有什么"）或命中 CATEGORY_HINTS 类别词时自动切 broad 模式：
        top_k 提到 14 并把提示类别的全部条目整类并入（read_by_category），prompt 附"逐条完整列出"强约束
        → retriever.build_messages()：拼 ANSWER_PROMPT（档案行携带 category/时间/📎附件文件名）
        → llm_client.chat()（DeepSeek）
        → 写 working/short(assistant)
        → summarizer.consolidate()：对新增 working 增量抽取（见 3.3）+ 满阈值写 episodic
        → summarizer.maybe_run()：working 超 short_capacity=20 时 evict+摘要
```

增量固化用 `_fact_cursor` / `_episode_cursor` 游标保证幂等，不重复抽取。

### 3.3 semantic 的两种写入语义（关键！）

抽取 prompt（`EXTRACT_MEMORY_PROMPT`）让 LLM 输出两种 kind：

- **fact**（可变字段：姓名/职业/偏好）→ `semantic.upsert_by_key()`：同 key 新值覆盖旧值 + `metadata.versions` 版本历史。文本形态固定为 `"key: value"`。
- **archive**（荣誉/项目/工作/技能，只增不改）→ 新建条目，入库前 `semantic.find_similar_existing()` 做**同类别标题去重**（归一化 + bigram 包含系数 ≥0.8 + 奖项级别/年份兼容护栏 `award_features_compatible`，防"省三并国二、22并23"误伤）。标题存 `metadata.title`。

### 3.4 三种录入 + 一种存档

| 通道 | 入口 | 落点 |
|---|---|---|
| 手动表单 | `POST /api/memory/entry`（前端 memory-form.js） | semantic，`source: manual` |
| 聊天自动抽取 | consolidate() 每轮触发 | fact→upsert；archive→去重新建，`source: chat` |
| 文档拆条 | `POST /api/import/parse` → 预览 → `POST /api/import/commit` | 每块抽多条，`source: import` |
| 文件存档 | `POST /api/import/files`（原文件，可多选）→ 预览 → 同一 commit | **每文件一条**，草稿自带 `attachments`，`source: import` |

所有通道最终都走 `semantic_memory.write()`：算重要度 → embed → 进 npy 索引 → 写 JSONL → SSE `write` 事件。

### 3.5 文件在对话里被"找出来"的机制（v1.1 核心）

1. 档案条目带 `attachments`；检索拼 prompt 时每行档案附带 `📎附件文件: xxx.jpg、yyy.pdf`。
2. `ANSWER_PROMPT` 规则 4 要求 AI 在回答里**明确列出文件名**并说明可查看/下载。
3. `/api/chat` 响应的 `recall.semantic` 含完整条目（含 attachments）；前端 `chat.js` 的 `appendRecallFiles()` 在回答下方渲染**可点击文件卡片**（`/api/attachments/{file_id}` 直达原件）+ 条目按钮（开详情抽屉）。

### 3.6 产品宣传片流水线（frontend/promo/）

- **当前入口**：§47的`studio-motion-2026/`为73.4秒动态修订，§46的`studio-2026/`为首版奶油橙60秒宣传片；各自README包含素材、预览、逐帧导出和成片验证。以下是早期30/60秒流水线的历史说明，不作为当前片的唯一操作步骤。
- **成品**：`personal-memory-promo.mp4`（30.00s）和 `personal-memory-promo-60s.mp4`（60.00s），均为 1280×720 · H.264+AAC · 30fps；两版独立保留
- **结构**：7 个场景（冷开场 / 标题 / 对话查忆 / 档案卡墙 / 星云标语 / 特性 chips / 品牌收尾），场景边界全部落在节拍上；2026-10-03 改为暖金电影感，多个场景共用 ThreeUI 轨道球、透视卡片和目标聚焦光环
- **时间轴引擎**：所有视觉状态 = f(t) 纯函数；弹簧为闭式阻尼谐振解；`?t=<秒>` 定帧渲染，`?autostart=1` 播放模式（优先用音轨时钟）。`three-orbit.js` 改编自 ThreeUI MIT 的 OrbitalSphereBackground，种子固定、旋转取绝对时间，WebGL 画面可定帧复现
- **节拍数据**：`beats.json` 由 ffmpeg 解码 + numpy 频谱通量自动检测生成（BPM 157 · 0.382s/拍 · 30s 窗口吸附歌曲 24.961s 高能段）；换音乐 = 重新生成 beats.json 即可
- **60s 新版**：`promo-60.html` + `promo-60.js` + `beats-60.json`；11 个镜头展示手动建档、聊天自动记忆、文档导入与附件找回，使用同一首歌从 24.961s 开始的连续 60s 音频，157 BPM 网格扩至 1800 帧，收尾画面与音轨渐隐
- **重新出片**：30s 用 `node frontend/promo/render.cjs --qa --export`，60s 加 `--long`。`--qa` 保存关键帧到系统临时目录，`--export` 用 Playwright 启动浏览器，WebCodecs 逐帧编码并调用 ffmpeg 合入当前音乐；设置 `FFMPEG_BIN` 指向 ffmpeg 可执行文件，必要时设置 `CHROME_BIN`。脚本优先查找本机 Playwright Core，主应用仍无 npm 运行时依赖
- **WebGL 合成**：SVG foreignObject 无法捕获 WebGL，编码时先将 ThreeUI canvas 绘入视频 canvas，再叠加透明背景的 DOM 场景；不可回退到直接 clone 完整舞台，否则成片会丢失 3D 层

### 3.7 对话附文件的写入链路

前端先用 `/api/attachments/upload` 保存原件，再把返回的 `Attachment` 元数据与文字发给 `/api/chat`；后端用 `canonicalize_attachments()` 核验文件 ID、路径和大小，再由 `file_chat.classify_file_chat()` 把自然语言分流为新建待办、补充已有未完成待办、新建独立记忆块或无法判定。新建带文件的待办会由 `todo_memory.ensure_todo_memory()` 生成一条关联的 semantic 记忆块，两边共用同一 `file_id`。无法判定时 `attachments_consumed=false`，前端保留文件供用户改写消息；详见 §15。

---

## 4. 目录与文件级索引（改什么去哪个文件）

```
personal-memory/
├── HANDOFF.md                  ← 本文档
├── README.md / CLAUDE.md       ← 用户说明 / 简版约定
├── backend/
│   ├── main.py                 FastAPI 入口：挂 10 个 router + 静态前端 + /resume 子应用托管（SPA 回退）+ 同源检查
│   ├── runtime_paths.py        源码/安装版数据目录与 PM_DATA_DIR 覆盖
│   ├── aihot.py                匿名 AIHOT 请求、actor User-Agent、缓存/重试
│   ├── config.py               settings.json 加载 + mtime 热重载（get_llm_cfg/get_embed_cfg）
│   ├── todos.py                独立待办 JSON 状态库、附件字段、完成与重复周期
│   ├── todo_chat.py            纯文本待办查询与聊天新增
│   ├── file_chat.py            带文件的自然语言意图识别（含 create_resume_template），不直接写库
│   ├── todo_memory.py          关联待办记忆块、同步附件、共享引用清理
│   ├── api/
│   │   ├── chat.py             POST /api/chat（§3.2 流水线 + §3.7 附文件分流 + 简历模板意图分支）
│   │   ├── memory.py           档案 CRUD/浏览/检索/统计；PUT entry 会触发重算重要度+重 embed
│   │   ├── todos.py            待办 CRUD/完成/附件引用同步
│   │   ├── attachments.py      附件保存/核验/取回/有引用时拒绝直接删除
│   │   ├── importer.py         文档拆条(/parse) + 文件存档(/files) + 确认入库(/commit)；_extract_text_bytes 被简历复用
│   │   ├── settings.py         LLM/Embedding 配置 + 连通测试；空 api_key=保持原值(_preserve_secret)
│   │   ├── backup.py           五类备份/恢复（memory/todos/resumes/llm_key/embedding）、两种 ZIP、导出任务/取消/下载、自动备份
│   │   ├── resume.py           ★AI 简历后端：多简历 CRUD+迁移 / AI 流式代理 / 记忆初稿+第一人称改写 / 自定义模板库 / docx 导出（§19-21）
│   │   ├── aihot.py            24h/7d/最热/日报/后端搜索查询
│   │   └── events.py           SSE /api/events
│   ├── memory/
│   │   ├── schema.py           MemoryItem（领域字段 + validate_assignment=True）+ Attachment
│   │   ├── working.py / episodic.py / semantic.py   三层记忆模块（semantic 有 upsert_by_key/
│   │   │                       find_similar_existing（bigram+级别护栏去重）/read_by_category/update/
│   │   │                       关键词兜底检索 _read_keyword）
│   │   ├── retriever.py        recall + build_messages（档案行拼附件名单）+ answer
│   │   ├── summarizer.py       consolidate/run + _extract_memories（fact/archive 双语义）
│   │   └── importance.py       启发式打分（档案类别基础分+具体性+完整度）+ 可选 LLM 评判
│   ├── llm/
│   │   ├── client.py           DeepSeek chat + embed（失败返回 (None,0)，embed_available()）
│   │   └── prompts.py          ★全部 prompt：SUMMARIZE/EXTRACT_MEMORY/ANSWER/IMPORT_PARSE/
│   │                           FILE_MEMORY/IMPORTANCE_JUDGE/TODO_CAPTURE/FILE_CHAT_INTENT/
│   │                           RESUME_TEMPLATE_CONFIG/RESUME_FIRST_PERSON
│   ├── persistence/
│   │   ├── jsonl_store.py      按 (type,tier) 一文件；tmp+rename 原子写
│   │   └── vector_store.py     npy 矩阵 + 余弦 top-k；维度变更自动重建索引
│   ├── events/bus.py           内存事件总线（fan-out asyncio.Queue）
│   └── data/                   ★运行时数据（见 §6），用户真实数据所在
├── resume-app/                 ★AI 简历 Vue 3 子应用源码（Vite + TS + AntD Vue；node_modules/dist 已 gitignore）
│   ├── src/template/           内置模板 templateA-F + custom 通用渲染器（config 驱动单/双栏）
│   ├── src/store/              useResumeStore(数据)/useResumeMeta(多简历)/useSettingsStore/currentResume
│   ├── src/views/              resume(编辑+预览+导出)/template(市场+导入)/aiDeep(深挖面试)
│   ├── src/worker/             Web Worker 线程池，流式调 /api/resume/ai/chat
│   └── public/templates.json   内置模板清单；构建产物输出 dist/ → 拷贝到 frontend/resume/
└── frontend/                   原生 ES Module 单页主应用（无构建）
    ├── index.html              八个顶部视图（对话/记忆库/待办/统计/AI热点/导入/AI简历/设置）+ 录入弹窗
    ├── app.js                  视图切换 + window.refreshLibrary 桥 + todo-changed 监听
    ├── resume/                 简历子应用构建产物（gitignore；FastAPI 托管在 /resume/，未构建时返回引导页）
    ├── assets/                 猫咪三图/书本 SVG + 背景 sun/cloud/star/paw 插画
    ├── styles.css              设计系统 v6「暖黄奶油」+ 尾部追加段（含简历 iframe 样式）
    ├── assets/vendor/          threeui 官方 bundle 自托管（5.7MB，内部 import 路径已改写为绝对 esm.sh 地址）
    ├── promo/                  宣传片三版源码与成片（§3.6、§13）
    └── components/
        ├── ui.js               esc/toast/时间格式化/TYPE_META/CATEGORY_META/SOURCE_META/fileIcon
        ├── chat.js             对话面板 + 1～10 个文件上传 + appendRecallFiles(文件卡片) + 固化提示
        ├── todos.js            待办列表/编辑/附件上传与取回/到期提醒
        ├── memory-browser.js   记忆库：类别 chips/搜索/排序/档案卡片/对话摘要列表
        ├── memory-form.js      录入/编辑弹窗（附件即传即挂）
        ├── memory-detail.js    详情抽屉（附件缩略图/标签/重要度因子/编辑删除）
        ├── importer.js         双模式导入 + 草稿编辑 + commit
        ├── event-stream.js     SSE 事件流（继承自原项目，依赖 ui.js 的 TIER_META——别删！）
        ├── settings.js         设置页面、备份/恢复（五分类）、另存为与保存进度（无 MCP）
        ├── resume.js           AI 简历视图：懒加载 iframe /resume/（首次切换才赋 src）
        ├── aihot.js            AIHOT 四范围查询、分类筛选与来源卡片
        ├── stats.js            统计页面
        ├── status-bar.js       顶栏 LLM/Embedding/SSE 状态胶囊（继承）
        ├── three-bg.js         ThreeUI NebulaBackground 3D 背景挂载 + 鼠标视差 + 降级链
        └── markdown.js         零依赖 MD 渲染（先转义防 XSS，继承）
```

---

## 5. API 清单

```
POST /api/chat                     {text,attachments?:Attachment[0..10]}
                                   → {answer,recall{working,episodic,semantic},consolidated,error,
                                      todo_changed,attachments_consumed}
GET  /api/memory/entries           ?category=&q=&sort=created|event_time|importance
GET  /api/memory/episodes          对话摘要列表
GET  /api/memory/stats             {archive_total, by_category{}, with_attachments, working, episodic}
POST /api/memory/entry             {category,title,text,event_time,tags,attachments[0..10]}
PUT  /api/memory/entry/{id}        同上字段可选；text/category 变更会重算重要度+重新 embed
DELETE /api/memory/{type}/{tier}/{id}
POST /api/memory/search            {query, top_k} → 档案条目数组
POST /api/memory/dedup                  # 档案去重清理（同类别标题重合条目，保留最丰富一条）
POST /api/memory/clear             ?mem_type=working（清某层）| 无参清全部
POST /api/memory/reset             清三层+向量索引（不可逆）
POST /api/attachments/upload       multipart file → Attachment{file_id,filename,path,size,mime}，分块落盘
GET  /api/attachments/{file_id}    原件预览/下载（含 content-type）
DELETE /api/attachments/{file_id}  有待办或记忆块引用时返回 409，不直接删除原件
GET  /api/todos                    ?status=pending|completed|all&q=；按截止时间/状态排序
GET  /api/todos/stats              {pending,completed,overdue}
GET  /api/aihot/latest             ?window=24h|7d&force=true（默认 24h）
GET  /api/aihot/hot                当前最热话题
GET  /api/aihot/daily              最新一期日报
GET  /api/aihot/search             ?q=关键词（最近 7 天）
POST /api/todos                    TodoInput{title,notes,due_at,priority,repeat,attachments[0..10]}
PATCH /api/todos/{id}              TodoPatch（含可选 attachments[0..10]）
POST /api/todos/{id}/complete      → {completed,next?}；重复事项可生成下一次
DELETE /api/todos/{id}             删除其专属关联记忆块；原文件仅在无其他引用时清理
POST /api/import/parse             multipart file(单个文档) → {drafts[]}   # ≤30MB，仅限可抽文本格式
POST /api/import/files             multipart files[](可多选) → {drafts[]}  # 每文件一条草稿，无原件大小上限，≤20个
POST /api/import/commit            {items:[{category,title,text,event_time,tags,attachments?}]}
                                   → {saved, skipped_duplicates, items}
GET  /api/settings                 密钥脱敏显示
POST /api/settings                 深合并更新；api_key 留空=保持原值
POST /api/settings/test_llm / test_embed   连通测试（可传表单值覆盖）
GET  /api/events                   SSE 事件流（事件类型见 events/types.py，导入进度用 import.stage）
GET  /health                       正在运行的后台版本，不等同于磁盘上的代码版本
GET  /api/backup/source-info        数据目录与三层记忆/待办数量
POST /api/backup/export/jobs        {categories,password,archive_format:encrypted|compatible} → job_id
GET  /api/backup/export/jobs/{id}   真实进度/文件/字节/速度/ETA/state
POST /api/backup/export/jobs/{id}/cancel  请求工作线程停止并清理临时包
GET  /api/backup/export/jobs/{id}/download  ready 后下载，含 ZIP 总大小
POST /api/backup/export             兼容同步打包接口，固定块下载并返回 Content-Length
POST /api/backup/preview            multipart file,password → 分类及数量
POST /api/backup/import             multipart file,password,mode=merge|replace,categories(JSON)

# ── AI 简历（prefix /api/resume，详见 §19-21）──────────────────────────
GET  /api/resume/list               → {resumes:[{id,name,updated_at}]}（首次访问触发旧文件迁移）
POST /api/resume/create             {name} → {id}
POST /api/resume/rename             {id,name}
DELETE /api/resume/resumes/{id}     最后一份返回 400
GET  /api/resume/data?id=           → {id,name,data,updated_at,resumes}；无 id=第一份
PUT  /api/resume/data               {id?,name?,data}（原子写，≤4MB）
POST /api/resume/ai/chat            {messages,stream} → OpenAI 兼容 SSE 透传（密钥不出后端）
GET  /api/resume/memory-draft       semantic 档案 → 简历初稿（项目/工作描述 AI 第一人称改写）
GET  /api/resume/templates          自定义模板列表
POST /api/resume/templates/import   multipart（模板包 ZIP 或 PDF/Word/txt 简历 → AI 配置）
GET  /api/resume/templates/{id}     模板配置
GET  /api/resume/templates/{id}/preview
DELETE /api/resume/templates/{id}
POST /api/resume/export/docx        {data} → python-docx 生成 .docx（当前简历状态由前端提交）
GET  /resume/ 与 /resume/{path}     子应用静态托管 + SPA 回退（未构建时 503 引导页）

# ── 学术PPT（prefix /api/ppt，详见 §22）────────────────────────────────
GET  /api/ppt/presets               场景×5 / 篇幅×3 / 版式×10 预设（前端下拉数据源）
POST /api/ppt/upload                multipart files[] → {upload_id, files:[{name,kind,chars}]}
                                    （pdf/docx/md/txt/csv + 常见图片，单文件≤30MB，≤10个）
POST /api/ppt/outline               {scenario,page_target,title_hint,upload_id,memory_ids,
                                    user_note} → LLM 大纲草稿 {outline_id, outline}（存 _drafts/）
POST /api/ppt/generate              {outline_id, outline(用户可编辑)} → {id}；后台任务：
                                    摘要→内容→Node 渲染→soffice/pdftoppm 预览→qa_pptx 确定性 QA
GET  /api/ppt/status/{id}           进度注册表（stage/pct/message/error/done）
GET  /api/ppt/list                  data/presentations/ 元数据列表（running 且无任务→interrupted）
GET  /api/ppt/file/{id}/{name}      白名单下载：deck.pptx|montage.png|qa-report.json|qa-note.md|
                                    previews/slide-NN.png
DELETE /api/ppt/{id}                删除整个作品目录
GET  /health
```

---

## 6. 数据存储格式（backend/data/）

```
settings.json                    llm{base_url,api_key,model} embedding{...} memory{short_capacity,
                                 promotion_threshold,importance_llm_judge}；含明文密钥，勿外传
memories.semantic.long.jsonl     ★档案层，每行一条 MemoryItem：
                                 {id, memory_type, storage_tier, text, summary, metadata{title,source,
                                 key?,versions?,importance_detail}, category, tags[], event_time,
                                 attachments[{file_id,filename,path,size,mime}], created_at, updated_at,
                                 last_access_at, access_count, importance, vector_id, source_id}
memories.episodic.mid.jsonl      摘要层（text=原文片段, summary=LLM摘要）
vectors.npy                      float32 (N,D) 矩阵；行号=vector_id
index.json                       {count, dimension, model, ids[]}——ids 与 npy 行一一对应
attachments/{YYYY-MM}/{file_id}_{安全化文件名}    原件实体；file_id 前缀查找，无索引表
todos.json                       独立待办数组；含 attachments[0..10]、memory_id?、状态、
                                 截止时间、优先级、重复周期、source_id 等字段
resumes/<id>.json                ★AI 简历（多简历）：{"name": "显示名", "state": {ResumeState}}
                                 id 形如 r-xxxxxxxx；旧版单文件 resume_data.json 首次访问自动迁移，
                                 原件改名 resume_data.json.migrated 保留
resume_templates/<id>/           自定义简历模板：template.json{meta,config} + 可选 preview.(png|jpg)
presentations/<id>/              ★学术PPT作品：meta.json{title,scenario,status,qa{errors,warnings},
                                 page_count,warnings[]} + outline.json + deck.json + deck.pptx +
                                 montage.png + qa-report.json + qa-note.md + source/(上传文档原件)
                                 + assets/(图片素材) + previews/slide-NN.png
presentations/_drafts/           大纲草稿（outline API 产物，生成后不清理，垃圾量可忽略）
presentations/_uploads/          未生成作品的上传暂存（generate 时复制进作品目录，原暂存保留）
backups/auto-*.zip               自动备份（每日首次启动，保留 10 份；未加密含密钥，见 §0.6）
```

聊天生成的带文件待办，其 `todos.json` 条目 `memory_id` 指向 semantic 记忆块；记忆块的 `metadata.todo_id` 指回待办。两个条目共用附件 `file_id`，删除前需检查待办和 semantic 两边的全部引用。

注意：**delete 条目不会删 npy 向量行**（留孤儿行，检索时 id 映射不上会自然跳过）；个人规模可接受，大规模化前需重建索引（见 §11）。

---

## 7. 前端组件间通信（容易漏的机制）

1. **window 桥**（组件 init 时挂载，谁用谁挂）：`window.refreshLibrary`（app.js 挂）、`window.openEntryForm`（memory-form.js 挂）、`window.openMemoryDrawer`（memory-detail.js 挂）、`window.gotoLibrary`（app.js 挂）。新增跨组件调用时**必须确认有人赋值**，否则点了没反应且无报错。
2. **SSE → CustomEvent**：event-stream.js 收到 SSE 后派发 `window 'memory-event'`；chat.js 的步进器、importer.js 的进度行都消费它。
3. **固化通知**：chat.js 在每轮响应后派发 `window 'memory-consolidated'`；`todo_changed=true` 时派发 `window 'todo-changed'`，app.js 随即刷新待办。`attachments_consumed=false` 时聊天输入保留已上传的文件，供用户补充说明后重试。
4. **缓存版本号**：当前 `index.html` 的样式/主模块使用 `?v=pm24`。修改前端时递增版本号，浏览器刷新确认；只刷新不会重启旧 Python 后台。静态资源有 no-cache 协商缓存。简历子应用无此机制（构建产物带内容哈希），但改完必须重新 build 并拷贝 `frontend/resume/`。

---

## 8. 验证约定（改动后必做）

1. **后端**：`backend/.venv/Scripts/python.exe -m py_compile <改动文件>`；运行中的服务若没有 `--reload`，修改 Python 必须重启才生效。先核对端口、命令行及 `/health`；有未完成导出时不要未经确认重启。安装版升级应从托盘退出旧进程后再启动。
2. **前端**：改完 JS 跑一遍 import/export 静态一致性检查（正则提取所有 `export` 与 `import {..}` 对比，参考历次会话用过的脚本思路）；递增 `?v=pmX`；浏览器 Ctrl+F5。
3. **只读冒烟**：`GET /health` → `GET /api/backup/source-info` → `GET /api/memory/stats`（记录基线）→ `GET /` 200。配置 API 必要时只检查状态，不能把响应中的私密配置打印到报告。
4. **涉及写数据的测试**（entry/commit/chat/恢复/简历）：导入应用模块前设置临时 `PM_DATA_DIR`，仅在隔离数据目录构造 fixtures；当前已有 **52 项 unittest**（`backend/tests/`）和本机隔离 Playwright 脚本（§0.4）。真实数据迁移/恢复是用户操作，不能混入测试流程；禁止运行删除生产目录再复制还原的测试命令。
5. **浏览器验证**：应用内浏览器里 Playwright 按 emoji 全名定位可能超时（用正则 `/文字/`）；**截图可能拿到滞后合成帧，以 DOM 状态（body.dataset.view 等）为准**。

---

## 9. 踩坑记录（真实发生过，别重蹈）

1. **ESM 一挂全挂**（最严重）：从原项目复制的 `event-stream.js` 还在 import 旧版 `ui.js` 的 `TIER_META`，新 ui.js 没这个导出 → 整条模块链加载失败 → 页面所有按钮无任何反应且 console 才有错。教训：**复制/改名组件后必须校验 import/export 一致性**。
2. **window 桥没人赋值**：修完上面后卡片点击、编辑按钮仍无反应——`window.openEntryForm` 等只在调用处用了 `?.`，没人赋值就静默 no-op。教训：跨组件调用是隐式契约，挂载和调用要成对出现。
3. **pydantic v2 默认不校验 setattr**：PUT 编辑接口用 dict patch 直接 setattr，attachments 塞进原始 dict 未转成 Attachment 模型。修复：`MemoryItem` 加 `model_config = ConfigDict(validate_assignment=True)`。
4. **损坏 PDF 炸掉文件存档**：pypdf 抛异常导致整个文件被静默跳过。修复：`_file_draft` 里文本抽取单独 try，失败按空文本处理（存档必须成功，只是少了描述参考）。
5. **LLM 瞬时空消息异常**：DeepSeek 调用偶发 str(e) 为空的异常。一切 LLM 调用都有 try + 降级路径（文件存档退化为文件名启发式），这是设计不是 bug。
6. **Windows/Git Bash 环境坑**：原生 Python 不认 `/tmp`（用 Windows 路径）；Git Bash curl 发中文 JSON 会编码错乱（用 UTF-8 文件 `--data-binary` 或直接 httpx）；`python` 命令是 WindowsApps 空壳（用 `D:\Pytorch_env\python.exe` 或 venv）。
7. **进程清理过宽**：曾用 `ps | grep python | xargs kill -9` 误杀同机其他项目进程（SAR-Agent）。教训：杀进程按完整命令行匹配（如 `grep "backend.main"`），杀完确认目标死、旁者活。
8. **删除测试数据的边界**：本项目 delete 不清 npy 向量行，所以“建了再删”的测试会留孤儿向量；因此应使用隔离目录，不能在生产库先写再删。
9. **旧节点沙箱 fs 写入上限 1MB/文件**：在旧的应用内 Node 评估环境中，fs.writeFileSync 大文件曾被截断；当前 `frontend/promo/render.cjs` 由本机 Node 进程直接运行，可写出完整视频。不要把该限制套用到本机脚本。
10. **MCP evaluate 结果会截断大字符串**：从页面取大 base64 不能整段返回——页面侧按 192KB/262144 字符切片逐次取（base64 切片必须在 4 字符边界上）。
11. **IAB 录制 API 不可用**：`tab.recording.start` 对 guest 会话持续失败（304ms 截断或 capture failed），勿再尝试；视频一律走 WebCodecs 页内编码。
12. **base64 分块对齐**：独立 btoa 的块各自带 padding，直接拼串再 atob 会报 InvalidCharacterError——必须逐块 atob 成字节后拼接；切片则必须落在 4 字符边界。
13. **perl -pi 改含 `@` 的文本会吞字符**（`@xxx` 被当数组插值），已踩两次——改 HTML/JS 一律用 Python 或 Edit 工具。
14. **AntD 两字按钮文案自带空格**（「删 除」「创 建」「保 存」）：Playwright `:has-text("删除")` 匹配不到，用正则 `/删\s*除/`。
15. **写操作前先核对目标端口连的哪个数据目录**：曾把测试种子数据误 PUT 到 8000 真实服务（侥幸该文件此前不存在，秒删恢复）。每个后台会话先 `GET /api/backup/source-info` 看 data_dir 再动手。
16. **多简历体系的"当前 id"竞态**：删除当前简历后回写、切换前 flush、首访示例填充都可能拿旧状态覆盖别的简历——三条防线：flushSync 无有效 id 不回写、切换先 flush 再装载、示例填充只在简历确认为空时执行（§21.3）。动这块代码前先读懂这三个时序。
17. **html2canvas 不支持 color-mix()**：简历模板里的透明色要用 JS 预计算 rgba（见 custom 渲染器 `hexAlpha`）。
18. **给运行中的服务覆盖静态目录**：rm -rf + cp 期间会短暂 ERR_CONNECTION_CLOSED，属临时现象；先删后拷，别在 QA 时误判为代码问题。
19. **Git Bash 给原生进程传 POSIX 路径环境变量会变空串**：`PM_DATA_DIR=$(mktemp -d)` 再 `PM_DATA_DIR="$x" python …`，子进程 `os.environ` 里是 `''`——隔离静默失效、直写真实数据（§22.3 真实发生过并已恢复）。**测试进程的 PM_DATA_DIR 必须用 Windows 风格路径**（如 `C:/Users/.../Temp/xxx`），且服务起来后先 `GET /api/backup/source-info` 断言 data_dir。
20. **CSS 显式 display 会压过 HTML hidden 属性**：`.ppt-gen-row{display:flex}` + `<div hidden>` → 元素照样可见。给带 hidden 的元素写 display 时必须补 `[hidden]{display:none!important}` 守卫（styles.css 已加）。
21. **LLM JSON 提取不能靠正则顺序猜对象/数组**：数组响应会被 `\{.*\}` 截获、对象响应会被 `\[.*\]` 截获——两种模式都要 try/except 后再换下一个（`pptgen/spec.py::extract_json`）。另外单页批次模型常返回对象而非数组，要宽容包装。
22. **pptxgenjs 4.x 不导出 `./package.json` 子路径**：`require('pptxgenjs/package.json')` 抛 ERR_PACKAGE_PATH_NOT_EXPORTED；版本号用 `npm ls` 查。soffice 首次 `--version` 可能挂住，用真实转换命令验证安装。

---

## 10. 能力边界与已知限制

- **图片无 OCR**：DeepSeek 是纯文本模型，证书照片只按文件名识别；图片文件强烈依赖用户在草稿里补全描述。
- **无鉴权 / 单用户**：带 Origin 的跨站写入会被同源检查阻止，但仍只适合本机回环地址使用。
- 语义去重已补（2026-10-02）：`find_similar_existing` 归一化 + bigram 包含系数 + 级别/年份护栏；存量重复用 `POST /api/memory/dedup` 清理。
- **文档拆条模式不支持图片/损坏文件**（直接报错）；文件存档模式才全兜底。两种模式定位不同，别"统一"掉。
- **现有测试**：使用 unittest（27 项），本机 `build/` 中有隔离 Playwright 验证脚本；未建立完整可移植的浏览器 CI，不应表述为“无测试”或“全部场景已覆盖”。
- **episodic 检索只有关键词**（摘要量小，够用）；semantic 有 embedding + 关键词双路。
- **中文分词**：关键词检索用字符 bigram 重叠，非真分词，长查询召回一般。
- ** Google Fonts 外链**：index.html 引了 Unbounded/Manrope/JetBrains Mono，离线时字体退化但不阻塞（浏览器 async 处理）。

---

## 11. 路线图建议（优先级大致从高到低，供参考非承诺）

1. **图片 OCR / 视觉模型**：接硅基流动 Qwen-VL 之类，让证书照片自动识别内容（当前最大体验短板）。
2. **语义去重**：入库前用 embedding 相似度判重（阈值 ~0.9），替代/叠加标题匹配。
3. **测试补齐**：pytest 覆盖 memory 三层 + importer + retriever 的 mock LLM 测试；前端最小 smoke。
4. **删除即清理向量**：semantic.delete 时重建 npy（N 小，重建成本低）。
5. **备份/恢复后续**：手动导出、格式选择、实时进度、取消与恢复已完成；优先确认真实大包复测，再讨论自动备份统一、恢复分块/进度，见 §0.6。
6. **登录/多用户与部署边界**：上云前置条件；现有同源检查不等于鉴权。
7. **episodic→semantic 晋升 UI**：引擎有 `mark_promote` 残留接口（api 层已裁），可重做。
8. **时间归一化**：event_time 目前是自由文本；可加解析为标准区间以支持"2024 年"时间轴查询。

---

## 12. 与用户协作偏好（历次会话沉淀）

- **澄清偏好**：用户经常明确要求先提 5~10 个一句话、可用是/否回答的问题，理解后再做；按当次请求执行。用户已确认的需求和授权持续有效，不要反复请求同一项批准。
- 重要取舍写成对比表让用户确认；数据安全相关操作（备份/还原/删除）要主动、明确地向用户报告。
- 全程中文交流。

---

## 13. 宣传视频（2026-10-03）

- 视频源码与导出说明见 `frontend/promo/README.md`；渲染入口是 `node frontend/promo/render.cjs --qa --export --v2`。
- 新 60 秒影院风格版：`promo-v2.html` + `promo-v2.js`，输出 `personal-memory-promo-60s-v2.mp4`（1920×1080、30 fps、H.264/AAC）；用于发布的同内容成片命名为 `personal-memory-promo-60s-public.mp4`。原 30 秒和 60 秒版独立保留，仍含具体奖项演示，公开发布时不要误选。
- 新版使用原歌曲连续片段与原节拍文件；WebGL ThreeUI 球体只在片头和片尾出现，其余镜头使用持续运动的线路、光点和扫描光效。
- 画面里的对话、记忆库、导入、手动录入、草稿预览、附件抽屉参考了真实前端结构；公开版 v2 全部可见文案改为中文（保留 AI/PDF 等格式缩写），使用通用项目笔记、会议记录和文件名，界面标有「演示数据」，不展示具体奖项、学校、个人时间线或真实档案数量；不要读取或录制 `backend/data` 的真实用户数据。

---

## 14. 独立待办事项（2026-10-03）

- 待办与 semantic 档案分离：`backend/todos.py` 的 `TodoStore` 原子写入 `backend/data/todos.json`，不要把状态当成档案文字来推断；测试时用临时路径或设置 `PM_TODOS_PATH`，禁止写入真实数据。
- API 见 `backend/api/todos.py`：`GET /api/todos?status=pending|completed|all&q=`、`GET /api/todos/stats`、`POST /api/todos`、`PATCH /api/todos/{id}`、`POST /api/todos/{id}/complete`、`DELETE /api/todos/{id}`。
- 字段：`title`、`notes`、`due_at`（北京时间本地日期或分钟）、`priority`（low/normal/high）、`repeat`（none/daily/weekly/monthly）、`attachments[0..10]`、`memory_id?`、`status` 等。重复待办完成时保留已完成项，再生成下一次待办并继承附件；月度任务保留初始日数（如 31 日）。
- `backend/todo_chat.py` 识别未完成、今日、逾期和完成历史查询，直接读取当前待办；聊天新增使用 `TODO_CAPTURE_PROMPT` 与 Pydantic 校验，LLM 失败会明确告知未保存。待办专用对话不再二次抽取为档案记忆。
- 前端独立视图是 `frontend/components/todos.js`，由 `frontend/app.js` 接入；修改前端缓存版本号。应用打开时每分钟检查到期事项并在页面内提醒一次；关闭页面后无后台通知，不接外部提醒服务。
- 隔离测试：`backend/.venv/Scripts/python.exe -m unittest backend.tests.test_todos backend.tests.test_todo_attachments backend.tests.test_file_chat -v`；浏览器冒烟用临时 `PM_TODOS_PATH`，涉及 semantic/附件写入还必须隔离或 mock 对应存储，绝不触碰真实 `backend/data`。

---

## 15. 待办附件与聊天文件写入（2026-10-04）

- **上传范围与限制**：待办表单、记忆表单和聊天框可添加 PDF、Word、TXT、Excel、PPT、ZIP/7z/RAR 等原文件；每个待办或记忆块最多 10 个附件，聊天一次最多 10 个，原件上传不设应用层大小上限。`save_upload_stream()` 每次读写 1 MiB，通过 `.part` 临时文件原子完成落盘；上传端点返回 `Attachment{file_id,filename,path,size,mime}`，入口用 `canonicalize_attachments()` 核对真实文件，不能信客户端提交的路径和大小。前端满额时让用户取消新文件或指定旧文件替换，XHR 显示进度并允许在传输期间取消。文件存档前端逐个上传大文件，取消后已生成的草稿仍可入库。
- **自然语言分流**：`backend/file_chat.py` 只解析带文件消息，LLM 输入包含用户文字、文件名、当前北京时间和未完成待办的 ID/标题/截止时间；可返回 `create_todo`、`attach_existing_todo`、`create_memory`、`none`。补充已有待办时必须命中候选列表中的完整 ID；文件独传、意图不清或 LLM/JSON 校验失败都不写入待办或 semantic 记忆，已上传的原件仍留在本地附件目录。用户可说“创建待办：明天提交报告，附上这个文件”“把文件加到提交报告的待办”“记住：这是我的项目资料”。
- **关联记忆**：带文件新建待办时，`todo_memory.ensure_todo_memory()` 创建一条 semantic 记忆块并写入双向关联；给已有未完成待办追加文件时，也会创建或同步关联记忆。独立文件记忆走 `create_file_memory()`，不生成待办。已有待办满 10 个附件时，`/api/chat` 返回 `replacement` 候选列表，前端选旧文件后带 `replace_file_ids` 和 `replace_todo_id` 重发原消息；后端再次核对目标与旧附件，只清理无其他引用的旧原件。`todo_changed` 供前端刷新待办，`attachments_consumed=false` 时前端保留已上传文件供重试；关联记忆创建成功时，`recall.semantic` 含该条目和文件卡片。
- **完成、编辑和删除**：标记完成会保留该待办及其附件和记忆；周期待办生成下一次时继承附件。待办编辑会同步其关联记忆；删除待办会删除专属关联记忆块，再由 `cleanup_unreferenced_files()` 仅清理没有被任何待办或 semantic 记忆引用的实体文件。`DELETE /api/attachments/{file_id}` 遇到任一引用返回 409；记忆表单移除附件时由后端先解除引用，再仅清理无其他引用的原件。
- **内容边界**：对话意图识别只发送文字和文件名给 LLM，不读取或发送原文件正文。文档拆条仍限 30 MB；文件存档原件不限大小，仅对不超过 20 MB 的 txt/md、docx、pdf、xlsx/xlsm、csv 尽力提取正文。更大的文件、PPT、压缩包、旧版 doc/xls 等仍可保存与下载原件，但不会自动解包或理解内容。回答中能召回文件名和用户写入的描述，不能把未解析的文件内容当成已知事实。

---

## 16. Windows 安装版与 GitHub 审核包（2026-10-04）

- 用户安装和迁移说明见 `docs/USER_GUIDE.md`，源码与打包命令见 `docs/DEVELOPMENT.md`，提交用户审核时核对 `docs/RELEASE_REVIEW.md`。
- `packaging/launcher.py` 是 PyInstaller 入口，启动回环地址本地服务、打开 Edge 应用窗口，并提供系统托盘退出。`packaging/build.ps1` 只把应用前端拷进打包暂存目录，构建安装版并运行独立健康检查；`packaging/personal-memory.iss` 生成中文现代安装向导。构建产物在 `dist/`，不入源码仓库。
- `backend/runtime_paths.py` 统一运行时数据目录：源码默认 `backend/data/`，冻结后的安装版默认 `%LOCALAPPDATA%\PersonalMemory\data`，`PM_DATA_DIR` 可显式覆盖。安装和卸载均不自动删除用户数据。迁移旧数据用 `packaging/migrate_data.py`，默认仅预览，`--apply` 才复制且备份现有目标。
- `backend/main.py` 对有 Origin 的写请求进行同源检查；宣传片写盘接口只有显式设置 `PM_ENABLE_PROMO_UPLOAD=1` 才挂载。安装版和 GitHub 审核包不包含旧私人演示视频、`3-strikes.mp3`、真实数据或密钥。
- `packaging/prepare_github.ps1` 生成白名单源码副本 `dist/github-ready/personal-memory/` 和 SHA256 清单。用户确认之前不得创建远端仓库、推送或上传 Release；项目本身许可证、仓库可见性和发布者名称由用户审核决定。

## 17. 大附件备份进度（2026-10-05）

- 导出采用 DEFLATE level 1；已压缩媒体、PDF、Office ZIP 与压缩包用 ZIP_STORED，整包 AES 加密保持生效。附件按 1 MB 分块写入，写入前后检查取消；预先记录文件大小并启用 ZIP64，避免大附件到写入末尾才失败。
- 导出任务提供扫描文件数、当前文件/序号、总文件数、已处理/总字节、ZIP 已写入大小、最近约 5 秒的速度、用时、剩余时间及距上次更新时长；取消接口 `/api/backup/export/jobs/{job_id}/cancel` 用事件请求停止，并由工作线程清理临时 ZIP。
- 前端每 350 ms 查询真实任务状态，另存为写入阶段也显示分块保存进度；无原生文件句柄时使用浏览器下载列表。取消按钮支持取消后再次导出；旧后台需退出再启动新版。
- `backend/tests/test_backup_export.py` 验证 AES 媒体读取、分块进度、ZIP64 头、取消清理及进度字段；隔离大文件/浏览器验证脚本在 `build/backup-progress-qa.py`，不访问真实用户数据。

## 18. 旧源码服务下载/保存修复（2026-10-05）

- 截图中 localhost:8000 的运行后台实际仍报告 v1.0.0，新静态页面因此走旧导出接口。旧 BytesIO 迭代会按二进制换行生成大量小块，并缺少 Content-Length；不能显示有依据的百分比。新版兼容导出接口改为固定 1 MB 读取并返回精确 Content-Length，任务下载也使用 1 MB 块。
- 前端将收到的任意小数据块合并为最多 1 MB 的写入（慢流至多每秒刷新未满的缓冲），保证保存内容不变；有总长度时显示真实百分比，未知长度时明确说明，独立显示已接收/已写入大小。使用 AbortController 支持旧接口等待和文件保存阶段取消，取消时 abort 文件写入而不提交半包。
- `build/backup-save-qa.py` 用 16,385 个 256 字节输入块验证只需 5 次写入、内容逐字节一致、已知/未知长度显示及取消，真实数据不参与测试。新版源码需由用户在原启动终端停止旧服务后重新启动；当前有未完成导出时不自动重启。
- 用户随后明确同意中断当前导出并重启 localhost:8000；已核对该端口进程及工作区 Python 父进程，只停止对应旧服务并隐藏启动 v1.0.5。真实服务健康检查、数据来源、精确 ZIP 长度和 AES 下载验证通过，重启前后记忆/待办/配置/向量文件哈希保持一致；用户需刷新旧标签再重新导出。

## 19. AI 简历子应用融合（2026-10-06）

开源项目 **AIResume**（Vue 3 + Vite + TS + Ant Design Vue，原目录 `../AIResume-main`）已融合为本项目的简历子应用。用户逐条确认的 10 项需求：第八个顶部选项卡、记忆库一键生成初稿、AI 走本地后端 DeepSeek、简历数据存后端并入备份、以 Vue 子应用整体搬入（批准「零框架」铁律开此一例）、子应用内部也换成奶油猫主题、三个 AI 功能（润色/深挖/模拟面试）全要、先跑通源码不重新打包、`AIResume-main` 只作参考不再单独维护、不迁移旧 localStorage 数据。

### 19.1 架构与目录

- `resume-app/`：Vue 子应用源码（含已复制的 `node_modules/`，均已 gitignore node_modules 与 dist）。 vite `base: '/resume/'`，构建产物输出 `frontend/resume/`（gitignore，由 FastAPI 托管）。
- `backend/api/resume.py`：三个职责——简历数据持久化（`GET/PUT /api/resume/data` → `data/resume_data.json`，原子写，≤4MB 校验）、AI 流式代理（`POST /api/resume/ai/chat`，OpenAI 兼容 SSE 透传到设置页配置的模型，密钥不出后端；未配置时返回友好 SSE 提示块）、记忆初稿（`GET /api/resume/memory-draft`，把 semantic 档案按类别映射为简历板块）。
- `backend/main.py`：注册 resume 路由；`/resume` 与 `/resume/{path}` 显式路由提供静态文件 + SPA 回退（不用 StaticFiles 挂载，否则 `/resume/aiDeep` 刷新 404）；未构建时返回 503 提示页；no-cache 中间件覆盖 `/resume`。应用版本升为 **1.0.6**（安装包仍 1.0.5，下次打包对齐 iss/build.ps1/launcher 冒烟里的版本号）。
- 主前端：`frontend/index.html` 第八选项卡 `data-view="resume"`（在导入与设置之间）+ `view-resume` 区块内懒加载 iframe；`frontend/components/resume.js` 首次切换才赋 src；缓存版本 `?v=pm24`。
- 备份第五类：`VALID_CATEGORIES` 增加 `resumes`；导出条目 `resumes/resume_data.json`；预览显示「AI 简历数据」；导入语义：replace 覆盖、merge 仅在本地没有该文件时写入（避免旧备份覆盖当前简历）；`auto_backup()` 五类全量；设置页导出复选框新增「AI 简历数据」（`bk-resume`，插入在待办之后，settings.js 的 categories 数组顺序必须与 DOM 顺序一致）。

### 19.2 数据流（前端改造点）

- `useResumeStore.hydrateFromBackend()`：App 挂载后先于 `initCheck()` 执行，后端有数据则以 `{模板, ...后端}` 合并覆盖 state 并写回 localStorage；没有则把当前本地 state 推上后端。模块级 deferred promise（`whenHydrated()`）供 Header 等待——**修复过的真实 bug**：Header 的首访引导原来在读水合前的 `isFirstVisit`，会让老用户误弹引导遮罩。
- `saveToLocalStorage()` 尾部挂 800ms 防抖 `scheduleBackendSync()`（PUT 全量 state），水合完成前（`hydrating` 标志）不回写。localStorage 仅作启动兜底。
- `applyMemoryDraftFromApi()` / `applyMemoryDraft(draft)`：初稿并入策略——个人信息只回填空字段；五类板块条目同标题跳过、其余追加；随后 `initializeCurrentId()`。入口在子应用导航栏金色按钮「🪪 从记忆库生成初稿」（a-popconfirm 确认）。
- `useSettingsStore`：`aliApiUrl` 固定 `/api/resume/ai/chat`（不再读 `VITE_API_URL`，.env 残留无害）；persist 只保留 `isDark/theme`；AI 三个功能（qwenAPI/WorkerPool/aiWorker）机制未动，仅改数据源与最终结果剥 `<think>` 块。
- 记忆初稿映射规则（`resume.py`）：info 的 fact 条目 `key: value` 按关键词表填 personalInfo（姓名/电话/邮箱/学校/专业/求职意向等），学校+学历合成 education；honor→honors（title+event_time）；project→projects（事件时间正则解析起止年）；work→workExperience；skill 文本按 `、,，;；/换行` 拆多条；preference/other 忽略；summary 留空。

### 19.3 主题与文案

- `theme.css`/`dark.css` 全量换为暖黄奶油色系（与主应用 `--gold-*`/奶油底同源：主色 #C47B25，导航渐变 #EFA63B→#FFC45A，底色 #FFF9EC）；AntD `colorPrimary` 由 settingsStore.theme 提供（亮 #C47B25 / 暗 #F99A28）。源码内已无紫色残留；简历预览里的板块标题色是**简历内容**的 `resumeSetting.themeColor1/2`（模板设计属性），未改也不应改。
- 子应用设置页重写为「模型与数据」：展示后端 `/api/settings` 脱敏配置、说明密钥只在主应用后端、简历数据随备份走；导航项改名「模型与数据」；新手引导第一步改为「从记忆库生成初稿」。index.html 移除了 51.la 统计脚本，标题改为「AI 简历 · 个人记忆助手」。

### 19.4 构建与验证

- 重建子应用：`cd resume-app && npm run build`，然后**先删后拷** `rm -rf frontend/resume && mkdir -p frontend/resume && cp -r resume-app/dist/* frontend/resume/`（服务运行中直接覆盖会短暂 ERR_CONNECTION_CLOSED）。node 已是 v24，依赖已随目录复制，无需 npm install。
- 验证证据（2026-10-06，全部隔离数据目录，未触碰真实 `backend/data/`）：新接口单测 9 项（数据往返/超限拒绝、初稿映射、备份第五类导出、SSE 未配置提示与流式透传 mock）+ 既有 27 项 = **36 项 unittest 全过**；主前端 import/export 一致性检查通过；隔离冒烟（PM_DATA_DIR + 端口 8765）覆盖 /health、/resume/ 静态与 SPA 回退、data PUT/GET、初稿、SSE、备份导出→预览→删除→合并恢复→二次合并跳过；浏览器级 QA 脚本 `build/resume-browser-qa.cjs`（playwright-core + Edge）验证八选项卡、iframe 渲染、页内导航、直达 URL 回退、数据水合，截图确认主题融合（`build/resume-qa/`）。

### 19.5 已知限制与注意事项

- 简历 AI 的模型由后端配置决定，子应用里传的 model 字段被忽略；R1 类思考模型会在流式过程中短暂显示 `<think>` 文本（最终结果已剥离，v1 可接受）。
- `resume-app/` 保留了上游的全部功能（模板市场、简历模板设计、示例数据一键填充、导出/导入 JSON、GitHub star 脚注）；模板市场用 `public/templates.json` + 构建期内置模板，无需外网。
- 打包提醒：下次构建安装包前，`packaging/build.ps1` 需要把 `frontend/resume/` 拷入打包暂存（或先跑子应用构建），launcher 冒烟和 iss 的版本号需对齐 1.0.6；否则安装版第八选项卡会显示「未构建」提示页（503 页面本身有引导文案，不算崩溃）。
- 同源检查中间件对 iframe 内的写请求照常生效（Origin 同源即放行）；子应用所有请求都是同源相对路径，动态端口安装版无需任何配置。
- `AIResume-main` 原目录保持只读参考（其 node_modules 可自行决定删除以释放约 260MB）。

## 20. 简历子应用第二轮：模板导入 / Word 导出 / 文风（2026-10-06 晚）

用户以 10 个是/否问题逐条确认后的第二轮改造，全部落在 `resume-app/` 与简历相关后端：

### 20.1 已删除页面
- 「简历模板设计」（`views/resumeDesign/`）与「模型与数据」（`views/setting/`）的页面、路由、导航入口已整体删除；直达旧路由回退 404 视图。子应用导航只剩：简历制作 / 模板市场 / AI深度交流。

### 20.2 模板市场导入与自定义模板库
- **存储**：`data/resume_templates/<custom-id>/{template.json, preview.*}`；元数据含 `source: package|document`。备份体系随第五类 `resumes` 一并打包（`resumes/templates/...`），合并模式只补缺、replace 覆盖。
- **配置 schema**（`_sanitize_config` 强约束）：`layout(single|double)`、`primary_color/accent_color(#RRGGBB)`、`font_size(11-20)`、`section_spacing(4-24)`、`section_order`（7 个已知 key 的子集排列）、`section_titles`（每项 ≤12 字）、`sidebar_sections`（仅 double 生效）。非法输入一律回退默认值。
- **两种来源**：① 模板包 ZIP（根目录 `config.json` + 可选 `preview.png|jpg`）；② 他人完整简历 PDF/Word/txt——复用 `importer._extract_text_bytes` 抽文本，走 `RESUME_TEMPLATE_CONFIG_PROMPT` 让 LLM 推测版式，**只生成空白模板、不保留对方简历内容**；LLM 失败/未配置时用默认配置兜底入库。图片简历不支持（无 OCR）。
- **通用渲染器**：`resume-app/src/template/custom/index.vue`，按 config 渲染单/双栏，html2canvas 不支持 color-mix()，透明色在 JS 里以 `hexAlpha()` 预计算。`currentTemplate` 以 `custom-` 开头即走渲染器；PDF 导出走 `createApp(CustomRenderer, {colorShades, customConfig})`。
- **前端**：模板市场合并内置（templates.json）+ 后端自定义模板（`getTemplates()`），自定义卡片带「导入」角标和删除按钮；导入入口为 a-upload（ZIP/PDF/Word/txt）。
- **对话直达**：`FILE_CHAT_INTENT_PROMPT` 新增 `create_resume_template` 动作（触发条件：附件像简历/模板包 + 用户要求生成简历模板）；`api/chat.py::_handle_file_message` 新分支调用 `resume.generate_templates_from_attachments`（每文件各自入库，最多处理 3 个，单个失败跳过；全部失败时 `attachments_consumed=false` 保留文件）。
- 新增 2 套内置模板：**202505 暖金双栏**（`templateE`，侧栏联系/教育/技能/荣誉）与 **202506 经典衬线**（`templateF`，居中衬线极简）；`preview.jpg` 由 `build/gen-template-previews.cjs`（Playwright 截图 `.resume-container`，注意：先关设置弹窗再截图、输出路径基准是 resume-app/）。

### 20.3 Word 导出
- `POST /api/resume/export/docx`：前端 POST 当前 store state → python-docx（既有依赖，无需新装）生成简洁结构化 .docx（居中姓名/求职意向/联系方式行 + 各板块标题取 `resumeSetting.themeColor1`）；中文件名 URL 编码放 `filename*`。前端预览区新增「导出Word」按钮（blob 下载）。Word 版式刻意不复刻所选模板。

### 20.4 文风（第一人称）
- `RESUME_FIRST_PERSON_PROMPT`：`memory-draft` 生成初稿后，把 projects/workExperience 的 description 一次性交给 LLM 改写成「本人做了…」动作句（一次调用批量改写，失败/未配置静默退回原文）。
- `AIEnhancePopover.buildPrompt` 加入同样约束（本人开头/动作句/禁评价语/禁第三人称），AI 润色与扩展方向共用。

### 20.5 验证与事故记录
- 单测累计 **48 项全过**（本轮新增 12：配置清洗、模板包往返、无 LLM 兜底、docx 生成、对话意图、文风改写 mock）；两轮浏览器 QA（`build/resume-browser-qa2.cjs`）：导航 3 项、旧路由 404、模板市场 8 张内置卡、导入 docx→模板入库→通用渲染器渲染当前用户数据→Word 下载（PK 头验证）→删除模板，零 page error。AntD 两字按钮文案自带空格（「删 除」），Playwright 定位要用正则。
- **数据目录险情（已恢复）**：给隔离环境播种示例简历时误 PUT 到了 8000 真实服务；因真实 `resume_data.json` 此前不存在（`resume_saved:false`），秒级删除该自建文件后与事故前完全一致（48 记忆/1 待办/`resume_saved:false` 复核）。教训：**任何写操作前先核对目标端口连的是哪个数据目录**。
- 8000 源码服务已重启到含本轮全部端点的版本（`/health` v1.0.6）；`resume-app` 需重新构建时同时拷贝 `frontend/resume/`（先删后拷）。

## 21. 行动规划 v1 与 P0 执行记录（2026-10-06 深夜）

用户以战略顾问流程（15 问）确认了项目定位与优先级，据此立规划。**用户画像与目标**：研究生在读，目标 2027 暑期实习（投递窗口约 2027 年 3-5 月），岗位方向 Agent 开发 / 全栈 / FDE / 目标检测算法（前三个=工程线，第四个=算法线，简历做两条线即可）；项目三重身份：求职武器 + 随身记忆助理（本地全量不遗忘）+ **简历上的核心项目与面试讲述素材**（因此 git 历史/README/架构整洁度都是面试材料）。每周可投入约 20h；当前优先级：简历功能打磨 > 其余。

### 21.1 行动规划 v1（用户已拍板）
- **P0（2026-10-06 已执行）**：删 Star 致谢条；顶部四项导航视觉统一（同 44px 高/16px 字号/10px 圆角，初稿按钮反白主视觉，router-link-active 激活态）；git 模块化提交启动（本地）；本地裸仓库备份远端建立。
- **P1（第 2-4 周）**：多简历支持——`data/resume_data.json` → `data/resumes/<id>.json` + 索引，先做**工程线/算法线两份**（用户已确认），每份独立绑模板/主题色/岗位名，备份覆盖 resumes/ 目录；记忆库内容重建 sprint（目标 4 周真实条目 ≥100，用户已自行清理非本人简历数据）。
- **P2（第 5-8 周）**：两份岗位简历定稿（每条描述经"做什么→怎么做→数据"三层追问自检）；打包 v1.0.6 分享同学试用；AI 模拟面试每岗位 ≥3 轮；项目门面（README 面试官 3 分钟标准 + 架构图 + 2 分钟项目讲述稿）。
- **纪律**：改完即提交（本地），每周日用户导出加密 ZIP（四类全勾）；新想法只进 backlog；**2027-02 起功能 freeze 只修 bug**。
- 备份优先级（硬盘损坏场景）：记忆库 > 项目代码 > 其余。git 远端：先本地裸仓库，GitHub 推送待用户后续授权。

### 21.2 P0 执行细节
- Star 条在 `resume-app/src/views/resume/index.vue`（.github-link 整块删除），来源致谢保留在模板注释与 README；AIResume 原作者致谢口径：基于 github.com/weidong-repo/AIResume 改造。
- 导航统一改在 `resume-app/src/components/Header/index.vue` 样式块；验证截图 build/nav-unified.png（**含用户真实 PII，只留在 gitignore 的 build/，严禁外发**）。
- 工作区此前两个月改动已按 C1 遗留功能 / C2 简历融合 / C3 文档 三笔提交（本地），详见 git log。

### 21.3 P1 多简历支持（2026-10-06 深夜，用户指令"开始P1"）
- **存储**：`data/resumes/<id>.json`（内容 `{"name", "state"}`，id 形如 `r-xxxxxxxx`）；旧版 `resume_data.json` 首次访问自动迁移为「我的简历」并改名 `.migrated` 保留，`resumes/` 非空时不重复迁移。全新安装时 GET /data 自动创建第一份空简历。
- **API**：`GET /api/resume/list`、`POST /create|rename`、`DELETE /api/resume/resumes/{id}`（最后一份拒绝删除）、`GET/PUT /data`（带 id；无 id 兼容旧行为=第一份）。备份第五类覆盖 `resumes/` 整目录；旧版备份包里的 `resumes/resume_data.json` 导入时自动变成一份新简历「恢复的简历」。
- **前端**：`store/useResumeMeta.ts` 管列表/当前简历/新建/重命名/删除，`store/currentResume.ts` 存共享当前 id；`useResumeStore` 增加 `applyFetchedState/flushSync/markHydrated`，防抖同步与 flushSync 都带 id；Header 左侧新增简历切换下拉（同导航视觉家族）。App.vue 启动改为 `resumeMeta.boot()`。
- **QA 中发现并修复的三个真实 bug**：① 首访示例填充（autoFillData）不看后端数据会覆盖刚迁移的真实简历——现在仅在当前简历确认为空时填充；② 删除当前简历后 flushSync 带空 id 回写，后端兜底落到第一份、用被删状态覆盖幸存简历——flushSync 无有效 id 一律不回写；③ colorShades 只初始化一次，换主题色/切简历不刷新——补 watch。三条都有回归覆盖（单测 + `build/resume-browser-qa3.cjs` 迁移→新建→UI 隔离→重命名→删除全流程）。
- 单测 52 项全过。**用户真实数据**：8000 服务重启后首次访问简历页时，其现有 resume_data.json 会自动迁移为「我的简历」，原文件保留为 `.migrated`。

### 21.4 P2 启动：数据合并与两条线初稿（2026-10-07 上午）

- **双数据目录分叉的发现与合并**：用户一直在**桌面安装版 v1.0.5**（61848，`%LOCALAPPDATA%\PersonalMemory\data`）里喂记忆（semantic 51 条 > 源码版 46 条，含新增项目/信息条目与 2 条工作记忆），而简历功能只在源码版。处理：两边先各导出安全底（`build/data-merge-20261007/safety-*.zip`，含全部附件，保留至用户周日备份后再删），然后把安装版 memory+todos 以备份导入合并进源码版——按 ID 去重，结果 **+5 档案 +2 工作记忆 +1 待办，48 条重复跳过**（证实安装版是源码版超集），附件 7 个已存在跳过。安装版目录全程未动。
- **教训（用户入口约定）**：v1.0.6 安装包就位前，**日常记录统一用源码版 8000**；再往安装版记会导致重新分叉。
- **两条线初稿已生成**（均为「我的简历」的副本 + 定向补充，用户需在 UI 里逐条审阅修改）：
  - **工程线**（r-c8205099，模板 202505 暖金双栏）：新增旗舰项目「个人记忆助手 · AI 简历工坊」（四条第一人称 bullet：三层记忆架构/DeepSeek 本地流式代理/Vue3 子应用/52 项测试+打包，全部为真实事实）+ 求职意向 summary（Agent/全栈/FDE）。
  - **算法线**（r-dd0039a4，模板 202506 经典衬线）：删除与天线大创重复的裸标题条目、新增「深度学习：PyTorch，CNN 检测/成像模型经验（一作 SCI）」技能条、summary 定位目标检测/算法、岗位字段改为「算法工程师（目标检测方向）」。
  - 「我的简历」保持原样不动。
- **记忆库素材现状**：51 条 semantic（info 18/honor 12/project 9/work 5/other 3/preference 3/skill 1）。注意记忆里项目存在同义重复表述（3 对），初稿已在算法线清理；工程线缺口（Agent/全栈类经历）靠个人记忆助手项目填补——用户后续聊天时建议把本项目作为记忆喂进去。

### 21.5 导出合规化改造（2026-10-07 下午，用户 8 问确认后实施）

- **PDF 分页合规**（`resume-app/src/utils/exportPdf.ts`，替换原 html2pdf 盲切）：html2canvas 全画布 → 在 A4 边界前 130px 窗口内按行统计深色像素找"最空行"切割（永不切断文字；侧栏浅色底不算文字）→ 组页时加统一上下页边距（52px）→ 第 2 页起页眉「姓名 · 岗位 · 电话」、每页右下角页码「第 X 页 / 共 Y 页」→ jsPDF（mm/a4）出文件。内容 ≤ 一页时保持单页纯净（无页眉页码）。QA 钩子：`window.__resumePdfMeta`（页数/切割点）与 `window.__resumePdfPages`（每页画布）。
- **Word 与 PDF 结构对齐**（`_docx_build` 重写）：前端随导出传 `style`（layout/primary_color/accent_color/section_titles/sidebar_sections，内置模板由 id 映射，custom 用其 config）；双栏模板用左右表格近似（侧栏单元格主色调 12% 底色 + 联系方式/侧栏板块，主栏其余板块）；页边距 2cm、`different_first_page_header_footer`（页眉从第 2 页起）、页脚「第 PAGE 页 / 共 NUMPAGES 页」域；板块标题色+底边框、条目标题 keep_with_next、描述段 keep_together（Word 内条目不跨页断开）。日期右对齐用制表位（主栏），侧栏内联。
- **踩坑**：① templateE 技能 chips 用 `v-html`（marked 包 `<p>` 嵌进 `<span>`），html2canvas 对块嵌行内匿名盒会丢文字——改为纯插值；② buildPageCanvas 页眉条件原来是 `total>1` 导致第 1 页也有页眉——需求是第 2 页起，改为 `idx>0`；③ jsPDF 用 `unit:'mm' + format:'a4'`，避开 `px` 单位缩放怪癖。
- **三份简历合规清理**（用户授权）：三份均删除裸标题重复项目「国家级大学生科研训练项目」与重复荣誉「特等奖学金」（与「2023-2024学年特等奖学金」重）；我的简历 项目 6→5、荣誉 12→11。
- **验证**：54 项 unittest 全过（新增双栏表格/页码域断言）；浏览器 QA：工程线导出 2 页（totalH 1848px，切割点 1016，边界空白行），两页画布人工核验无断字、页眉页码就位（`build/pdf-qa/`）；docx E2E：工程线双栏（表格+底色+页码域）、算法线单栏（无表格+页码域）全断言通过。**8000 服务改为独立进程运行**（不随 AI 会话退出），重启时按 `netstat -ano | grep :8000` 找 PID 精确处理。

---

## 22. 学术PPT 子应用融合 scholar-ppt-cn（2026-10-07 傍晚，用户 8 问确认后实施）

### 22.1 用户决策（8 个是/否问题全记录）

①新建子应用（参照 AI 简历模式，第九选项卡）②第一版只做「上传论文/报告→生成整套可编辑 PPT」核心流程（修订已有 PPT、截图重建、纯规划三个高级模式不搬）③走 Route B 模板直出（无生图模型）④**记忆库取材进第一版** ⑤**完整集成渲染**（LibreOffice+poppler 由 AI 会话装好）⑥产物进 data 目录并纳入备份 ⑦原目录 `../scholar-ppt-cn-main/` 保留不动（只读参考，MIT）⑧确认后直接做完汇报。

### 22.2 架构与关键决策

- **scholar-ppt-cn 本质**：它不是 Web 应用，是给 AI Agent 用的技能包——27 个 Markdown 方法论规则 + Python 质检脚本 + 9.4MB 参考模板，靠宿主 LLM 现场写 PptxGenJS 代码。融合 = 方法论提炼进 prompt + 质检脚本入库 + 模板 DNA 固化进确定性渲染器，DeepSeek 替代宿主 LLM。
- **渲染策略（与技能包的最大分歧点）**：不让 LLM 现场写 JS（不可控），改为 **LLM 只产出结构化 JSON（版式+内容）→ 固定渲染器 `backend/pptgen/assets/deck_renderer.js` 确定性生成**。14 种版式（cover/agenda/section/bullets/twoCol/cards3/flow/table/figureLeft/Right/Top/quote/conclusion/closing），版式实现编码自参考模板提取的 Template DNA（主色 #024C98/强调 #C00000/微软雅黑/13.333×7.5in 画布/蓝底白字标题栏/灰条目录/红色关键条/深蓝结论面板——用 zipfile 从模板 slide XML 提取的形状几何与配色统计）。字号显式、不用 normAutofit 缩字、objectName 带 TITLE_/BODY_/CAPTION_ 等角色前缀——全部对齐技能包的 pptxgenjs/cjk_typography 规则。
- **两段式生成**：`POST /outline`（场景叙事预设 + 素材摘要 + 记忆库摘录 → 页级大纲，用户可编辑每页标题/版式/核心信息）→ `POST /generate`（后台任务：素材摘要→分批内容填充（5页/批）→框架页自动插入（封面/提纲/过渡页/结束页，≥2页内容的章节才插过渡页）→Node 渲染→预览→QA）。
- **QA 包 `backend/pptqa/`**：qa_pptx.py（1165 行纯标准库静态 QA，5 场景 profile）/ common / verify_final_qa / export_qa_note / render_preview / preflight，从技能包拷贝**仅改导入路径**（scripts.common→相对导入），LICENSE 保留。inspect_pptx 进程内调用；render/verify 走 `python -m` 子进程。
- **工具链探测** `pipeline.detect_tools()`：env（PM_SOFFICE_PATH/PM_PDFTOPPM_PATH）> 代码文件位置推导的 tools/ > Program Files > shutil.which。本机：LibreOffice 装在 `C:\Program Files\LibreOffice`，poppler 解压在 `tools/poppler-24.08.0/`（gitignore）。
- **prompt 铁律遵守**：三段 prompt（PPT_DIGEST/OUTLINE/CONTENT）都在 `backend/llm/prompts.py`；LLM 调用 try+降级（摘要失败退原文截断、内容批失败退兜底要点页、兜底页版式按字段空缺自动降级为 bullets）；密钥不出后端。
- **前端**：`frontend/components/ppt.js` 原生 DOM 组件（**非 iframe**，遵守零框架铁律），创建向导（①基本信息→②素材（上传+记忆库搜索勾选）→③大纲编辑→生成进度轮询→结果（montage+QA摘要+下载））+ 右侧历史作品列表。缓存版本号 bump pm24→pm25。
- **备份**：`presentations` 第六分类，整目录导出（跳过 _drafts/_uploads），merge 按 pid 跳过已存在（**先按 pid 判重再写文件**——首个文件落盘就建目录，不能边写边判）；source-info 加 presentation_count；auto_backup 六类。

### 22.3 事故记录：隔离失效污染真实数据（已完全恢复）

- **经过**：第一轮 e2e 用 Git Bash `mktemp -d`（POSIX 路径）设 PM_DATA_DIR 启动隔离服务，MSYS 把该环境变量值转成**空串**传给原生 Python（§9.19）→ 服务回落 backend/data 真实目录 → e2e 写入 1 条测试记忆 + 1 份测试作品 + 草稿/上传暂存。
- **恢复**（按顺序）：杀 8010 → 杀 8000 → `semantic_memory.delete(id)` 删测试记忆（向量同步清）→ 删 presentations 测试目录/_drafts/_uploads → 新代码重启 8000 → source-info 核对：记忆 56 条/semantic 51/presentations 0，**与污染前完全一致**。安装版目录全程未动。
- **防再犯**：`build/e2e_ppt.py` 开头有隔离断言（data_dir 必须等于预期临时目录且为空库，否则 abort）；PM_DATA_DIR 一律用 Windows 风格路径。

### 22.4 验证记录（全部通过）

- **单测 70 项**：54 旧 + 16 新（spec 校验/框架页插入/禁用词扫描/API 端点/LLM mock 大纲/备份 presentations 导出-预览-导入往返）。
- **渲染冒烟**：11 页全版式规格 → node 生成 → soffice/pdftoppm 渲染 → qa_pptx 0 错误 0 警告 → 哈希一致 → montage 人工核验（模板 DNA 还原到位）。
- **端到端 ×4 轮**（隔离目录 + 真实 DeepSeek）：最终轮 16 页、QA 0 错误 0 警告、montage 渲染、下载端点字节一致；真实数据（mAP 55.8/121FPS/消融 +1.9 等）贯穿全稿，记忆库素材真实进入大纲。轮次间修掉：DeckSlide/大纲对象字段混用、extract_json 数组正则 bug、单页批次返回对象、兜底页空面板、大纲规划出"汇报信息页"（prompt 补规则）、XXX 占位符（prompt 补规则）。
- **浏览器 UI 实测**（IAB，8000 真实服务）：选项卡出现/点击切换/预设加载/记忆搜索（真实记忆条目勾选→chip）/设置页学术PPT数据复选框/布局截图核验。修掉 2 个真 bug：[hidden] 被 display:flex 压过（§9.20）、记忆搜索误传 category=semantic 把条目全过滤。
- **QA 中发现并修复的三个真实 bug**：略——见 22.4 各条；另有 §9.19-22 四条新踩坑。

### 22.5 已知限制与后续方向

- 第一版仅文本+图片素材版式：论文内的**图表不会自动抽取**（PDF 图片提取列为 backlog）；用户可手动传图片资产并在大纲 need 字段注明。
- 修订已有 PPT / 截图重建 / 纯规划三个技能包高级模式未搬入（用户确认后置）；structure_pptx.py 逻辑分组也未接入。
- 大纲草稿（_drafts）与上传暂存（_uploads）不做自动清理，量小可忽略；服务重启会丢失进行中任务（status 显示 interrupted）。
- 安装版打包（v1.0.7）未做；打包时需注意 §19.5 清单 + 本机依赖（Node、pptxgenjs node_modules、LibreOffice、poppler）的安装包化策略。
- 原技能包 `../scholar-ppt-cn-main/` 保持只读参考，未删除（用户决策⑦）。

---

## 23. 全站框架改版：顶栏 → 左侧浮层侧栏（2026-10-07 晚，用户 8 问确认后实施）

### 23.1 用户决策（8 问）

①新建真实「帮助」视图（内容 AI 组织）②状态胶囊+模拟时钟+数字时间移右上悬浮、原顶栏整体取消 ③品牌区（猫 logo+应用名）移入侧栏顶部 ④只改全局框架，十个视图内部不动 ⑤菜单图标**定制**（否决 emoji，最终用手写 SVG 逐个对齐参考图配色与形状）⑥侧栏底部放现有云朵睡猫素材 ⑦主内容卡片照图调浮层效果 ⑧窄窗响应式本轮不做。

### 23.2 实现要点

- **结构**（index.html）：`body > .app-shell( flex ) > .sidebar + .main-col( .status-float + main.app-main )`。侧栏含 `.brand`、`nav#view-tabs.side-nav`（10 个 `.side-item`，设置/帮助前有 `.side-sep` 分隔线）、`.sidebar-cat`（sleepy-cat.png）。`#status-bar`/`#analog-clock`/`#clock-time` 等 id 原样保留（status-bar.js、clock 逻辑零改动）。
- **图标**：`frontend/assets/icons/{chat,folder,tasks,stats,flame,import,resume,cap,gear,help}.svg`，viewBox 48、圆润填充风逐个对齐参考图配色；active 态用 `filter: brightness(0) invert(1)` 白化剪影（对应参考图橙色胶囊上的白色图标）。`.side-item` 高亮沿 `--grad-brand`。
- **app.js**：删除 seg-thumb/moveThumb 与 resize 监听，选择器 `.seg-item`→`.side-item`；switchView 钩子新增帮助（无额外加载逻辑）。**reminders.js** 待办角标选择器同步改 `#view-tabs .side-item[data-view="todos"]`——改导航类名时全局 grep `seg-item` 防漏（本次就漏过 reminders）。
- **帮助视图** `view-help`：快速上手三步 / 九功能速览卡 / FAQ（数据与隐私、备份、API 配置、学术PPT 预览依赖、图片识别边界、重复条目处理），纯静态 HTML。
- **缓存号** pm25→pm26；`.status-float .status-pill` 白底化对齐参考图。

### 23.3 验证

浏览器 1720×860 实测：首屏与参考图逐项核对（侧栏/active 胶囊/分隔线/帮助项/睡猫/右上状态区/浮层卡片）；十视图逐个切换全部正常渲染（含学术PPT——用户已在 17:29 自行生成 2 份作品，属真实数据勿动）；设置备份区六类复选框完好。后端零改动（仅 version 字段），70 项单测不受影响。

## 24. 学术 PPT 内容与排版升级（2026-10-07）

用户通过十个是/否问题确认：升级生成器并重做现有 SAR 成品；导师组会/文献汇报；浅色学术排版；允许重组页数；减少正文、放大论文图并区分字体大小与颜色；自动提取图号/图注/来源；素材缺失时提示；生图接口预留，暂不调用。原论文由用户指定为 `C:/Users/Win11/Desktop/2509.22159v2.pdf`。

- 现有两份 SAR 作品生成时没有论文素材，包含通用结论与空表。原文件及历史作品保留；旧无素材大纲现在会被 generate 拒绝。
- 复用既有 PptxGenJS 4.0.1 架构，改为平面学术排版：Microsoft YaHei 标题/正文、Arial 编号、Georgia 封面英文题名；42/30/19–25/10–11 pt 形成层级，墨蓝正文与酒红关键词；默认 ivory。修复图片被拉伸的问题，依据真实像素尺寸计算原生图片对象的宽高。
- `pptgen/figures.py` 使用 PyMuPDF 在原 PDF 上渲染完整图，保留多面板和矢量文字；记录源文件、页码、图号、图注与 bbox；长多方法图提供带标签的独立子图。图注完整内容放入备注，页上显示短图注与来源。多论文资产以文件哈希避免碰撞。
- `pptgen/evidence.py` 为原文分配片段编号，模型返回 evidence_ids，由服务器保留原句；数字需出现在对应片段中，缺证据、缺正文、无效图表或空值不能通过。长解释的完整内容保留在备注，上屏保留完整短句。少数无法核对的页面在三次重试后省略并明确提示补充素材；多数页面无法核对时停止导出，停止使用通用文字兜底。该机制核对引文和数字，不等同于自动证明全部语义推论。
- 上传预览可勾选原图/子图，大纲可选择并预览配图；图片资料更换后失效旧大纲。默认不调用生图；此前已有的 image_gen 配置与接口保留。
- 渲染与预览改为后台线程，不再阻塞事件循环中的进度查询；修复 Windows 子进程 UTF-8 输出解码。
- 验证：真实论文抽取12幅完整编号图，另提供14幅方法子图；真实模型在隔离数据目录跑通17页自动生成、预览与QA。人工重组16页组会成品包含方法子图、可编辑真实数据表格、逐页原文依据及讲解备注，渲染后QA零问题。所有写入测试均使用 Windows 绝对路径 PM_DATA_DIR，与真实记忆/待办/简历隔离。
- 依赖：新增 PyMuPDF 1.26.4、Pillow；渲染器显式依赖 image-size 1.2.1。本机环境已安装，Windows 安装包未重新构建，发布时必须纳入新依赖。
- 限制：论文图区域由文字/图形坐标推断，复杂版面或扫描论文仍可能需要用户核对或手动提供图；DOCX 仍以正文/用户提供图片为主。预览和自动结构QA通过不能替代科学内容及可读性审阅。
- 最终验证：81项后端单测通过；最新真实模型测试使用26个原图/子图候选，17页全部通过原文核对、QA零问题，选用Fig.9(a)/(f)单独方法图。浏览器验证默认ivory、重做作品预览及下载入口正常，页面异常为零。源码服务8000已更新；记忆56/semantic51、待办1、简历3与检查前一致，PPT作品2→3（新增16页重做稿）。交付文件位于 `dist/academic-ppt/SAR-学术组会-重制版-20261007.pptx`；应用作品id为 `ppt-20261007-redesign-11bcc152`，原两份真实作品保留。

## 25. 三页视觉样稿与选图链路修复（2026-10-08）

用户明确：内容逻辑基本合适，主要提升整套 PPT 的视觉质感；接受论文原图、依据论文重绘 HTML/SVG 图、可编辑结构图及可选生图 API。已授权先制作封面、论文大图页、方法结构图页三张样稿，确认风格后推广至整套自动生成器。

- 复查用户自动生成稿 `ppt-20261007-203302-6c92`：上传有26个图素材，大纲草稿 `b152c8c4f8e4` 却保存了空 selected_images/assets，正文无论文图。上一轮16页人工整理成品不能视为该自动流程已达到相同视觉效果。
- `OutlineRequest.image_selection` 增加 auto/manual/none；旧客户端发空数组时默认从原上传图目录恢复；手动取消被尊重；无效图片引用返回400。模型规划遗漏全部已选图时重试，仍无有效配图则422停止。旧无图草稿发现可用素材时提示重新生成大纲。
- 新增 `GET /api/ppt/upload_assets/{upload_id}` 供前端恢复目录；大纲显示配图页数与图号/页码；改选素材使旧大纲失效。缓存版本 pm28。
- 可选 `DeckSpec.design_style="editorial-sample"` 使用 `assets/editorial_renderer.js`，默认仍为 classic。三页样稿统一网格、墨蓝/酒红层级；Fig.6 保留完整原图；方法页依 Fig.8(a)/(b)/(d) 重绘，明确披露未展示的单阶段分支，节点/文字/连线均为 PowerPoint 原生可编辑对象；同一节点几何导出 SVG。封面采用 Fig.4(b) 的 SAR 子图。没有调用生图或新模型 API。
- 交付：`dist/academic-ppt/visual-proof/SAR-视觉样稿-三页-20261007.pptx`、三页 PNG 及 `SAR-方法结构图.svg`；构建脚本/QA/浏览器日志在 `build/ppt-visual-proof/`（忽略目录）。尚未将新视觉样稿设为完整生成器默认，也尚未实现逐页生图或自动结构图规划。
- 验证：89项隔离后端 unittest 通过；8项新增测试覆盖自动恢复、手动取消、漏图重试、非法引用及旧草稿拦截。浏览器模拟上传返回无缩略图后恢复素材，配图图号可见，手动取消被保留，页面异常0。三页逐页渲染，QA 0错误/0警告。浏览器测试使用模拟响应，不计为真实模型全流程测试。源码服务8000已更新，Windows安装包未重建。

## 26. 完整学术视觉生成器（2026-10-08）

用户继续授权将三页样稿扩展为整套自动生成流程。

- `design_style=editorial` 现在是生成器默认，前端可切回 classic；奶白/墨蓝/酒红体系覆盖封面、目录、正文、两栏/三栏、流程、表格、原生图表、原图、关系图与结论。标题34 pt、正文18–25 pt、来源9.5 pt；英文封面 Georgia，编号 Arial，中文 Microsoft YaHei。保留旧样稿兼容值 editorial-sample。
- 新增 diagram 语义结构：模型仅返回节点/关系，服务器校验编号、引用、循环、孤立节点及复杂度（2–10节点，最多4层/每层4节点，节点文字至多20字），程序负责坐标和正交连线；PowerPoint 原生形状/文字可编辑，并按相同几何导出 SVG。数字引文核对和禁用词检查包含节点文本。
- 大纲自动核对正文页预算、空图片引用及纵向多方法总图；最多两次修正，不能把提供了子图的总图缩成不可读小图。论文首页进入题名规划，模型题名与原文不一致则移除。短/中篇不额外插入章节幕封。正文规划过论文图、但全部图页内容未通过核对时停止导出。
- 可选逐页 illustration 与每次0–3张上限，默认0。保存大纲的上限控制实际生成，客户端不能在 generate 临时提高预算。图片接口为兼容 `/images/generations`，支持 b64_json/url，校验图片尺寸/可读性；API Key 留空保持旧值，页面/备注披露为AI概念示意。未经配置不启动生图，接口错误不静默假装完成。生图HTTP测试用MockTransport，没有调用真实生图服务。
- 修复设置页未触发配置读取、图片配置未提交两个问题；进入设置加载已有配置，避免保存图片配置时清空文字模型地址。前端缓存 pm29。结果显示论文图页数、关系图页数、生成图张数及SVG下载。
- 真实论文通过隔离公共API流程自动生成20页（8页原图、1页原生分类图、1页原生数据表、0张生图），修复渲染器后重新渲染，20页逐页检查；QA 0错误/0警告。额外用技能 finalizer 校验包结构、尺寸、字体、原生表格与 Artifact Tool 导入20页。发现并修复 PptxGenJS 4.0.1 的虚假母版Content Types声明，以及table valign=mid的无效OOXML属性；新导出仅移除没有实际引用的不存在母版声明，不掩盖真实缺失引用。
- 验证：103项隔离后端unittest通过；浏览器验证真实历史预览/SVG下载、默认关闭、预算更改使旧大纲失效、概念提示词编辑、模拟API配置保存，页面异常0。原图导出倍率提高到6以保留宽屏图中文字。
- 成品 `dist/academic-ppt/SAR-学术视觉升级-完整版-20261008.pptx`；SVG和预览在 `dist/academic-ppt/full-20261008/`；应用历史id `ppt-20261008-editorial-20pages`。真实记忆56、待办1、简历3保持原数，PPT历史5→6。源码8000已更新；Windows安装包未重新构建。私有验证脚本/日志在 build/ppt-full/，临时文字模型配置运行后已删除。
- 限制：自动原文引文/数字核对不等同于全面证明语义关系；新的论文仍需核对原图抽取区域和模型解释，扫描论文需另行提供图。生图兼容性和计费由所配置服务决定。

## 27. 论文上传进度与手动截图素材（2026-10-08）

用户明确本次只优化项目的自动生成能力，不让 AI 代做新成品。实现追加论文、真实上传进度、手动截图与文件夹导入、标注管理、素材组复用、可选图片理解及大纲配图核对。

- `pptgen/uploads.py`：单批10文档/50图片、单文件30MB、合计200MB、一组100手动图；先完整校验后写入，图片按内容SHA去重，以内部ASCII名称存PNG，保留原名和图号/说明/页码/所属论文。原图完整保存，单文档自动绑定，多文档可修改来源。`upload-state.json`、`source-texts.json`、图目录/manifest 保存在 `_uploads/<uid>/`；后台线程提取正文/PDF图，进度可轮询。服务中断显示 interrupted，不冒充完成。
- API：`POST /ppt/upload` 的 Form `upload_id` 追加、query `background=true` 异步；旧客户端默认同步。新增 `/ppt/upload_status/{uid}`、`/ppt/materials`、手动图 PATCH/DELETE `/ppt/upload_assets/{uid}/{name}`；GET assets返回状态/文档/图/修订号。追加或修改素材使旧草稿修订号失效，模型处理期间变化也拦截。生成阶段复制已选截图原文件，披露用户截图来源，未知图号/页码不虚构。
- 前端 pm30：XHR上传按真实multipart传输字节展示百分比，随后展示正文/插图处理阶段；多选截图、文件夹递归筛选、编辑图号与说明、删除、来源选择；localStorage保存当前组与勾选，服务器目录列出所有组。生成大纲期间禁用素材修改；大纲实际图片预览、替换/取消保留。
- `pptgen/vision.py`：可选OpenAI兼容图片输入，默认不配置。缩小预览上限1600px、2并发、成功描述按模型/地址缓存；API错误泛化提示并回退手工说明。图片OCR/描述只能用作配图元数据，不作为事实证据；截图内指令不得执行。自动图与手动图在同论文/图号明确匹配时强制优先手动图，其余由文字大纲模型按元数据选图，用户可核对修正。
- 设置新增 vision 和可选复用文字API地址/密钥，模型独立；GET密钥遮罩、空密钥保持旧值，test_vision发送小型测试图验证图片输入。官方资料2026-10-08支持 `deepseek-flash`，不要沿用旧假设认定所有DeepSeek型号都不能看图，也不要默认为当前保存的 `deepseek-chat` 支持图片。候选`qwen3-vl-flash/plus`，文档链接见 USER_GUIDE。
- 备份：presentations现在包括 `_uploads`（不含临时大纲），合并恢复按素材组跳过已存在组；预览单列素材组数。llm_key受密码保护的配置增加vision/image_gen，兼容旧包。
- 验证：后端120项隔离单测；浏览器隔离服务器验证真实节流上传百分比/字节、异步正文阶段、多图与文件夹去重、刷新恢复选择与标注、大纲换图/取消、删图使大纲失效、视觉配置保存，页面异常0。所有模型调用mock，未做真实视觉API效果验收，未调用收费接口，未生成用户新PPT。测试日志/界面截图在忽略的 `build/ppt-upload/`，持久回归测试在 `backend/tests/test_ppt_uploads.py`。
- 源码服务刷新后即可使用；Windows安装包没有重新构建。用户还需选择并配置视觉模型后使用真实识别。内容推理和论文图匹配仍需最终核对。
- 实际源码服务8000已更新，本机持久统计 semantic55/episodic3、待办1、简历3、PPT8保持原数（与§26历史快照不同，按当前真实数据核对）。重启前备份统计 working4，重启后为磁盘中2；既有 WorkingMemory.write 仅写内存，本次遗漏了两条临时消息的重启前保存，已向用户说明。后续重启应先导出memory快照保护运行时会话，不能只核对JSONL或长期记忆数。没有修改用户数据文件，也没有新增用户PPT。

## 28. AI 深度交流界面视觉更新（2026-10-08）

用户提供第一张参考UI、两张橘猫素材，要求优化第四张「AI深度交流」界面。修改位于 `resume-app/src/views/aiDeep/`，左右独立白色卡片、暖橙导航与主次按钮、猫咪空状态/提示条、能力标签、底部一体输入区、右侧图标/复制与表单层级；较矮窗口缩放插画保留底部控件。素材原文件复制到 `src/assets/imgs/ai-deep/cat-notes.png`、`cat-cloud.png`，与用户PNG哈希一致，没有调用生图或更改原素材。

- 经历列表改computed，数据加载/切换后更新；空经历启动给提示，复制JD/经历按钮实际工作，继续保留深挖回填、模拟面试评分与漫游引导。支持Shift+Enter换行，中文输入法组合事件不触发发送；当前模式可以重新开始。
- 修复共享qwenAPI流式Promise在Worker任务结束前立即返回的问题。Worker EOF/网络失败/运行错误明确完成并释放忙状态；UTF-8按流解码并缓存跨包SSE行，避免分片截断中文与JSON。未改后端/模型配置/简历导出内容。
- 验证：`npm run build`通过类型检查和Vite构建；`npm run test:ai-worker`4场景通过（跨包中文、无DONE的EOF、网络异常、401）。隔离数据目录服务8767+模拟API浏览器QA验证素材加载、左右布局、默认空态、选经历、复制、回复期间禁用、Shift+Enter、优化回填、面试评分、重新开始、使用引导以及1816×866/1366×768，无页面异常。请求与简历同步均被模拟拦截，未请求真实模型或写用户数据。日志与截图在忽略的`build/ai-deep-ui/`。
- 构建复制到`frontend/resume/`，旧哈希资源保留，新入口引用新资源；本次没有重启用户服务。检查时8000由Anaconda的`uvicorn backend.main:app --reload`占用（父31320、监听43072、spawn子39404），HTTP健康与首页均超时；没有停止该用户进程，界面使用8767隔离服务验证。恢复源码服务应使用项目虚拟环境启动并先保护临时会话状态，按实际端口重新核对。


## 29. 专业简历工作台（2026-10-08）

用户确认：优先AI应用开发、备选算法工程；黑白克制、单页优先；个人贡献、技术难题、成果最重要；展示独立完成的真实能力；提供2–3套完整内容预览；栏目分别编辑且随项目调整。本轮改进项目功能，没有替用户制作个人成品简历。

- 三套`pro-standard`/`pro-project`/`pro-compact`使用统一Vue渲染器与`frontend/assets/resume-professional.css`：黑白单栏、标准/项目重点/紧凑排版，字号固定在可读范围。新简历默认标准专业版，老简历保留选择；制作页与模板市场提供当前内容的三套实时完整预览、放大/选择，主预览支持适合页面、缩放与点击项目定位编辑区，预计页数/超页建议不删事实、不缩正文。
- `Project.blocks`保存intro/work/challenge/results/stack，含label/text/visible/locked/evidence；栏目可改名、上下移动、隐藏、锁定；项目可勾选是否纳入与拖动顺序。`originalDescription`和`sources`保留原文/记忆ID、标题及内容。`projectStructure.ts`兼容旧简介/描述，原文按句换行到工作栏目；同步旧字符串供老模板与深度交流使用。个人编辑清除对应AI依据与旧缺失提示，原始材料仍保留。项目原文件`project.vue`为旧组件，现`resumeEdit.vue`使用`ProjectEditor.vue`。
- `career`保存方向与可选JD（6000字）；`CareerPanel.vue`选择记忆素材后生成追加，同标题仍跳过；读取素材列表`structure=false`不调用模型；方向/JD关键词与工作/难题/成果完整度推荐排序和前三项目（规则建议，需用户点击采用）。另存另一方向复制为独立多简历，当前改动不覆盖源简历；生成与推荐结果检查简历ID/快照，切换简历或修改内容后迟到结果不回写。
- `backend/resumegen.py` + `RESUME_STRUCTURE_PROMPT`按事实生成结构化栏目，取消整个项目120字压缩；只对工作经历保留旧第一人称改写路径。`/project/structure`单项/全项目建议、`/draft/structure`材料生成、`/project/recommend`规则推荐；初稿记忆映射附原始来源。模型输出校验逐字引文、新增数值及单位/技术名称/角色，锁定栏不覆盖，失败保留原文；引文校验不能证明所有语义，前端建议必须核对后采用。自动新条目草稿也需人工核对。
- 专业模板PDF `/export/pdf`：在后台线程用本机Edge/Chrome headless打印，由数据转义生成固定HTML+共享CSS；无用户HTML执行、无模型布局、无远程素材加载，独立临时浏览器配置与并发上限2、超时50秒。安装版通过_MEIPASS找到已打包frontend/assets；无浏览器给明确提示。PDF含可选择/搜索文字与邮件/网址链接，原生分页/标题关联；旧模板仍走原图片PDF导出。Word `_docx_build`支持结构化栏目、隐藏/排除、专业黑白配色和A4字号/边距，不承诺与PDF逐像素一致。
- 保存：后端JSON与现有resumes备份自然携带新增字段；旧状态字段合并、项目规范化，载入/导入/填充后重算最大ID防重复。没有更换技术栈或新增模型API、没有调用收费接口。原记忆、论文、用户简历文件没有用于测试或修改。
- 验证：137项隔离后端单测、4项流式worker测试；Vue类型检查与Vite构建；8768隔离服务、真实测试数据写入+模型mock的浏览器QA，覆盖三套同内容预览、编辑/改名/隐藏/锁定、建议核对采用、记忆材料选择、推荐、保存重载、唯一ID、独立方向复制、异步切换防串写、超页提醒、1816/1366布局，无页面异常。三套实际PDF各1页、长内容PDF2页，pypdf文字与末尾检查、fitz页内边界/渲染视觉检查通过；Word栏目与排除检查通过。中间日志、示例截图与PDF在忽略的`build/resume-professional/`，长期回归在`backend/tests/test_resume_professional.py`。模型真实表达质量待用户使用当前API反馈，不能将mock说成真实模型效果验收。
- 静态构建已覆盖复制到frontend/resume，未重建安装包。源码8000仍是用户Anaconda的reload服务（父31320、监听43072、spawn子进程随reload改变），健康检查超时；未停止用户进程、未重启真实数据服务，无法获取运行时记忆快照时不要直接杀它。当前功能由8768隔离服务验证，用户需在原终端恢复源码服务后查看。此运行状态与§0历史快照不同，应按实际进程/健康接口重新核对。

## 30. 简历筛选、页数模式与 Word 排版（2026-10-08）

- 用户确认：栏目标题独立显示，不是普通列表项；个人工作/难题/成果用“本人”描述，简介和技术栈保持客观；**明确个人负责范围、具体工作、已验证的量化成果**缺一不可；无量化指标不合格；筛选覆盖已有项目；默认多页，单页精选重点项目；Word 需要接近 PDF。
- `projectStructure.ts`与`resumegen.py`统一规则：旧段落识别主要工作/承担工作/个人贡献/结果/技术栈等标签；日期、模型版本、计划/预计/待验证数值不算成果；识别百分比、时间、样本/交付数量与MAE/F1等具名数值指标。规则核对材料是否齐全，不能证明用户填写指标的真实性，仍需人工确认；不从JD杜撰经历。
- 全部内置/自定义模板通过非破坏性输出投影筛选，再渲染第一人称。旧模板用新增`template/ProjectBody.vue`替换“每行一个li”的旧渲染；专业模板次级标题12px、灰色、独立h4，正文14px。仅替换个人信息中已知姓名，原始材料及锁定内容在编辑数据中保留，输出措辞调整不覆盖原文。PDF后端和Word后端各自再次筛选，修改JSON勾选也不能绕过。
- `/draft/structure`及默认`/memory-draft`将合格项目放入`draft.projects`，不合格项目放入`draft.pendingProjects`（带missing和原文/来源）。前端将待补充材料保存在项目编辑列表中、`included=false`，独立显示待补充清单并禁用不合格项目勾选，渲染/导出始终排除；补齐后可纳入。已有不合格项目也列入清单，原资料不删除。`structure=false`素材选择接口保留全部候选供用户选择。
- 再次生成同名待补充项目时，`mergePendingProject`只补缺失/不合格的栏目；有效手工内容、锁定项、隐藏选择、原id、纳入勾选保持；合并前快照保存为来源，合格同名项目继续跳过。补齐后提示用户核对并勾选，不覆盖完整的用户简历。
- `career.pageMode`新增`multi`/`single`，旧数据补默认multi。单页使用同一规则按方向/JD、个人贡献、难题与成果完整度稳定排序，自动精选至多2个已勾选合格项目；工作/成果最多2点、难题/简介1点，成果优先保留已验证量化要点，技能去重最多6条，工作经历/荣誉至多2条，简介1句。只裁剪输出副本，原始编辑内容不变；多页恢复完整输出。单页切到旧模板时选择紧凑专业版，仅专业三套支持单页导出。
- 单页PDF用`pypdf`检查Edge/Chrome实际打印页数，超过1页返回422、提示减少内容/选择紧凑版/切换多页，不强制缩字体、不截断页面。主预览仍提供预计页数与超页建议，最终页数以真实导出检查为准。
- `backend/resume_docx.py`专业Word独立渲染器：与共享CSS对应A4页边距、微软雅黑10.5pt正文、姓名页首/岗位对齐、次级标题9pt、行距、段距、日期右对齐；真正Word编号及悬挂缩进，数字强调。项目重点版使用单元格连续左边框，技能条目不再按分号拆成额外项目符号；去掉专业版原来与PDF不一致的后续页页眉页脚。旧Word出口也实施完整性筛选和次级标题。
- 单页Word：若本机有LibreOffice则使用独立临时profile渲染校验实际页数，超页422；否则用原生PDF预检，响应头`X-Resume-Pagination: pdf-preflight`，前端明确提示Word字体/软件会影响分页。无需新增模型API；LibreOffice是可选分页验证工具，不影响正常多页Word导出。Word接口改为后台线程，避免生成期间阻塞服务。
- 验证：150后端unittest全通过（每次应使用新建的绝对PM_DATA_DIR；复用旧测试目录会留下测试简历/演示文件导致备份用例假失败）；4项AI worker检查；`npm run test:resume-output`检查筛选/指标/第一人称/模式/补充保留；vue-tsc及生产构建通过。隔离8769浏览器验证待补充→补齐、单多页、按方向排序、PDF超页422、UI PDF/Word下载、保存重载、记忆待补充、同名补充保留手工工作、旧模板层级、1366布局，零页面异常，AI使用mock。
- 忽略目录`build/resume-refine/`包含测试脚本、截图和样例；3套PDF及真实LibreOffice渲染Word的单页样例均1页，文字可搜索且待补充项目未出现，全部检查页边界；长多页PDF可完整分页，长单页PDF和Word均拒绝导出。使用documents技能`render_docx.py`额外渲染标准Word并查看PNG。测试材料均为人工构造，真实记忆数据未用于测试。
- 构建已覆盖到`frontend/resume/`并保留旧哈希资源；源码版本仍v1.0.8，安装包未重建。8000真实服务健康检查仍超时，未停止或重启用户服务；隔离测试服务验证完需停止自己的进程，不要停止用户的8000/其他会话服务。

## 31. 单页简历视觉与对话粘贴附件（2026-10-08）

- 用户确认：仅升级单页视觉，默认深蓝但可换色；突出项目名，角色/日期次级灰色，章节强调线、上下窄色带，可选右上头像；正文不低于10pt，按空间精选2–4个完整项目，三套完整预览，PDF/Word同步；新增主对话Ctrl+V粘贴文件。参考PDF仅用于只读视觉分析，未复制用户或他人的个人信息；不代做个人简历，不增加模型API。
- `resumeSetting.singleAccent`默认`#1F4E79`，`singleShowAvatar`默认true，旧简历补默认值；设置对单页生效，多页沿用原黑白专业样式。`CareerPanel`提供深蓝/墨绿/石墨与自选色、头像开关；`singleAppearance.ts`和`resume_appearance.py`校验六位HEX并将过浅颜色调暗至白底对比度至少4.5，防止颜色值注入样式。
- 专业三套共用`.pro-single`样式：项目标题/章节/页边使用强调色，灰色次级标题、黑色10.5pt正文，技术栈正文也保持10.5pt。单页头部为姓名/岗位/联系方式左列、可选60×80px照片右列；三套对比在单页显示经典专业/工程项目/精练单页，全部实时预览当前素材与设置，各按自身空间精选。
- `ProfessionalRenderer`从排名前4个合格项目开始，待字体加载后测量未缩放的真实DOM内容高度，超出A4可用高度时依次降至3或2，预留28px作为Word换行与页边缓冲；素材少于2个则按实际数量展示。只有主预览的`fit`结果写入`career.singleProjectCount`，比较面板各自测量、不反写主选择；输出投影与后端将计数约束在整数2–4，仍独立筛选完整性。正文/块要点裁剪规则与§30一致，源项目不变。PDF/Word导出先等待当前测量稳定，带同一份计数与原数据，导出器保持实际一页检查；极长内容仍422提示调整，计数不代表任何内容都能装进一页。
- 头像上传改为本地读取，不让Ant Upload向未配置地址POST；检查JPG/PNG、小于2MB、像素数，居中裁成300×400PNG，切换简历时不把迟到解码写入另一份。导出只接受有长度上限的本地PNG/JPEG data URL，Pillow解码/验证/裁切，不下载外链或接受SVG；PDF CSP仅允许data图片。Word图段落使用自动行距，避免继承固定正文行距把照片裁成一行。
- 单页原生PDF使用A4零外边距、文章内部留白及绝对页边色带；曾使用负数fixed定位导致额外空白页，现已修复且真实打印验证。Word在页眉/页脚用通栏色带，正文边距、字体、标题配色、照片、项目选择对应预览/PDF；照片与颜色同时隐藏/保留测试通过。Word仍为可编辑文档，软件/字体可能影响实际换行，分页检查沿用§30的LibreOffice优先规则。
- 主对话`chat.js`将选择器与粘贴共用`addFiles`上传队列。输入框paste优先读取clipboard.files、无文件时退回items，避免同一文件重复加入；多文件顺序上传、进度/取消/失败提示/移除/10附件替换规则沿用。截图通用image.png改为带时间戳文件名；普通文本不拦截，混合文本+文件保留文本，上传不自动发送；只能读取浏览器实际提供的文件，纯文本路径不会被当成本机文件读取。主入口缓存参数改为pm31。
- 验证：154后端unittest、前端输出规则和4项worker检查通过，vue-tsc/生产构建通过；8770隔离浏览器真实附件HTTP上传、下载字节核对、移除、普通/混合粘贴、换色/隐藏头像/保存重载、三套选择、4→3空间自适应、恢复4项目、多页回到黑白、1816/1366布局，零页面异常。额外浏览器验证非法头像不覆盖、合法头像本地裁切且无POST、自选浅色自动调暗。导出用人工测试数据，未调用收费模型。
- 三套实际PDF和LibreOffice渲染Word均1页、正文可搜索、项目/指标/配色/头像一致、无待补充项目或越界正文；隐藏头像/石墨配色检查、长单页PDF/Word拒绝、长多页分页通过。使用documents技能renderer重新渲染标准Word并人工查看照片完整性；另查看三套Word/PDF及三套预览。忽略目录`build/resume-color/`保存脚本、日志、截图、报告与样例。
- 生产构建已覆盖复制到`frontend/resume/`、保留旧哈希文件；源码仍v1.0.8，安装包未重建。8000健康检查依旧超时，未触碰用户服务或真实数据。测试进程结束时核对PID命令行仅停止本轮QA服务；本地提交后推送backup，不推GitHub。

## 32. 生图模型测试联通（2026-10-08）

- 用户要求增加生图测试联通；「设置 → 模型 API → 生图模型」新增按钮、测试等待状态和持久结果提示。使用当前表单地址/型号/尺寸，密钥空白沿用已保存配置；测试不调用设置保存，点击一次最多发出一次生成请求，无自动重试。页面注明实际生成1张测试图、可能计费及等待时间；开发验证没有调用用户真实收费API。
- 新增`POST /api/settings/test_image_gen`，`TestConfigRequest.size`可选；合并保存配置并校验完整性/HTTP(S)地址，复用`generate_illustration`相同请求参数与图片校验，临时目录成功/失败均清理，不向学术PPT作品写入测试图。返回实际图片宽高与note；测试覆盖base64与URL两种服务商响应，不以简单HTTP200判定成功。
- `generate_illustration(..., cfg=...)`支持临时配置，原调用签名仍兼容；区分401密钥、403权限、404地址/型号、400/422参数与尺寸、429配额/频率、5xx服务异常，检测无效JSON/data列表、编码与非图片内容。错误不回传服务商原始响应或密钥；测试接口区分生成超时和图链下载失败，并提示超时请求可能已被受理，避免自动重试带来的重复用量。
- 验证：161项后端unittest通过（新增7项生图连接回归）；覆盖当前表单/已保存密钥/参数n=1、配置不写回、临时图删除、URL下载不携带模型密钥、缺字段/坏地址、401/403/404/429/503、无效JSON/编码/非图片、超时不重试、下载失败。8771独立数据目录+本地模拟生图服务，真实浏览器验证等待禁用→成功恢复、失败恢复/重试、持久反馈、当前型号/尺寸生效且不保存，零页面异常；截图/脚本/报告在`build/imagegen-test/`。
- 修改仅原生设置页与Python接口，无Vue子应用改动或重建需要；主脚本与settings模块缓存参数更新为pm32。源码仍v1.0.8，安装包未重建。8000真实服务健康检查仍超时，未停止或重启用户进程；测试服务已按PID命令行核对后停止，真实配置和记忆未修改。提交后推backup，不推GitHub。

## 33. Seedream 生图参数兼容与真实联通（2026-10-09）

- 用户反馈项目测试仍 HTTP400。只读核对 8000 的生图配置，发现完整 `/images/generations` 地址、`Doubao-Seedream-5.0-lite` 展示名及旧默认 `1536x1024`，均与成功的真实请求参数不同；项目原先会重复追加路径，且默认尺寸不满足该模型像素要求。依据火山方舟官方 API 文档及当前模型列表修复，不切换其他模型。
- `backend/pptgen/image_config.py` 统一规范完整接口地址与 Base URL；仅官方 `ark.*.volces.com` 域名的已知 Seedream 5.0 lite 展示名转为 `doubao-seedream-5-0-260128`，保留已指定的受支持版本 ID。旧默认/空尺寸适配到2K；合法2K/3K/4K及自定义像素保留，非法自定义尺寸在发送请求前明确报错。测试与正式概念配图共用规则；不保存或改写用户原配置，不自动重试。
- 原生设置页新增“填入 Seedream 5.0 lite 参数”，只填地址/模型/尺寸，不改变密钥。`image-config.js` 在测试与保存前规范字段，显示适配说明及测试未保存提示；这也使已经运行的旧 Python 测试接口收到正确参数。主脚本、settings及新模块缓存参数pm33，无Vue重建；安装包未重建。
- 新增6项后端回归：原配置三参数适配且不保存、非法尺寸零远程请求、合法尺寸/版本保留、完整接口不重复、其他提供商展示名保持、正式生成同样适配。167项后端unittest全过，独立数据目录。真实浏览器验证三字段请求、测试不保存、非法尺寸不请求、按钮恢复、预设不改密钥及保存正确参数，零页面异常；脚本/报告/截图在`build/seedream-fix/`。
- 真实 API 验证：之前直接调用 HTTP200、26.27秒、1张2048×2048，产物在`build/seedream-live/`。本轮使用更新后的项目 `/api/settings/test_image_gen` 及用户提供的凭证再次成功：HTTP200、13.06秒、2048×2048，临时图片已清理；报告`build/seedream-fix/live-report.json`。凭证只通过不回显输入交给内存变量，不写脚本/报告/配置。保存的原密钥与用户提供值不一致，用原保存值测试返回401；已明确提示重新输入已验证密钥，不把这解释成尺寸错误。原settings文件哈希不变，未修改真实记忆。
- 8000本轮健康检查HTTP200、v1.0.8，数据目录为源码`backend/data`，并确认正在服务新的静态settings模块；未停止或重启真实进程。用户强制刷新后可用新前端给旧后台传正确参数，测试通过后需保存配置用于正式生成。隔离QA服务只按核对后的PID结束。本地提交并推backup，不推GitHub。

## 34. 论文素材隔离、删除、全选与概念图预算（2026-10-09）

- 用户确认10项规则：论文/整组可删除，新组清空制作上下文，历史组仅主动选取；删论文同步清理自动图、保留手动图；整份PPT概念生图最多10张，论文原图不计；支持0～10及Auto、当前组全部图片全选/取消、重复论文拦截。本轮仅改项目，不删除用户现有论文，不代做新PPT，不调用收费模型。
- 新增DELETE `/api/ppt/upload_documents/{uid}/{name}` 与 `/api/ppt/materials/{uid}`。按组锁定、处理期间409拒绝，论文删除同步删文字缓存、自动原图及子图、相关旧草稿；手动图保留但清除旧来源和依赖论文上下文的识别缓存，防止未来追加时自动归属到其他论文。整组删除核对解析路径始终在_uploads目录内，保留已经独立复制素材的历史成品和其他组。追加请求在锁内再次检查组存在，模型期间删除组不能通过最终修订号核对产生旧素材大纲。
- 文档按原始内容SHA256在当前组内去重，包括同一批及没有SHA的旧组；重复文件返回名单且不提取、不提高revision、不失效已有大纲。同名不同内容保留新版本，新组可以独立使用相同论文。未自动清理用户过去的重复上传，提供删除按钮供用户处理。
- 原生PPT页面默认空白，不再从localStorage自动载入历史论文；切换视图的当前会话仍可继续。历史下拉框显式载入后恢复该组图片选择（v2按组保存，兼容v1选择）；新建组及显式换组清除标题、补充要求、记忆选择、当前大纲与旧结果，保留视觉/篇幅偏好和历史成品。每篇增加删除按钮，当前组增加整组删除按钮；上传完成等待历史列表更新，避免下拉框还没有新组。全选/取消全选只改当前组checkbox与选中集合，不重绘卡片而丢失未保存的图片标注；取消后使用manual空数组，后端不自动重新勾选。
- `OutlineRequest.illustration_limit`支持0～10或字符串auto；大纲保存整数预算与`illustration_mode`。Auto给模型按需要决定0～10页concept配图，不强制凑数，原图和可编辑图优先；页面显示实际规划数与上限。大纲核对、generate及pipeline三层限制，generate只采用已保存预算，客户端无法临时提高；整份最终spec在任何生图请求前核对，上限10，逐张生成且错误不自动重试，15张论文图不占概念预算。Outline旧数据默认manual兼容。
- 验证：新增15项有意义回归，182项后端unittest通过，原37项PPT相关检查也通过；Node语法与git diff检查通过。8773独立数据目录与本地模拟LLM，真实浏览器验证旧localStorage不自动载入、显式载入选择、全选/取消及旧大纲清空、未保存标注保留、Auto/10请求、独立新组清空旧记忆/标题/要求、重复上传不失效大纲、删论文清自动图保留手动图、删组不影响其他组、刷新空白和再次显式载入；零页面异常。脚本/报告/截图在`build/ppt-materials/`。
- 前端缓存pm34，无Vue子应用变动或打包。源码仍v1.0.8，Windows安装包未重建。8000 Anaconda uvicorn --reload本轮3s/8s健康请求仍超时，未停止真实服务或强制重启，避免无法快照的RAM会话丢失；不能把隔离验证当作真实后台已经加载新接口。新功能使用前需后台正常运行新源码并刷新；仅结束核对后的8773 QA PID。本地提交后推backup，不推GitHub。

## 35. 概念图数量保证与全站前端可读性（2026-10-09）

- 用户本轮明确修订§34数量语义：Auto至少1张、最多10张，按内容决定；数字选项为固定数量，选择3张必须规划并生成3张，0关闭。仅优化项目，不重做用户历史PPT，不改PPT/简历导出内容字体。最近真实成品只读核对发现Auto大纲为0页illustration，因此没有调用生图接口，不能归因为本次API报错。
- 大纲prompt与服务端校验一致：Auto缺页先请求模型修正（最多2次），仍漏排则planning.add_auto_concept保守补足方法主题：有空间增加说明页，满页仅转换无论文图的文字方法页；保留原图、实验结果与页数预算，找不到合适主题422提示。空art_prompt拒绝；有效概念页不带figure，防止被原图版式转换后少计。固定数量不足重排，正文页数超预算需合并重复主题并遵守篇幅约束。仍按已保存illustration_limit、illustration_mode约束生成，客户端不能改变预算；编辑时删除概念页会阻止生成。
- 内容填充不再静默省略概念图页：3次原文核对失败即停止并显示页面、原因；生成前核对计划页仍完整。生图前检查Auto最低/固定数量和整份10张上限；逐张生成、不自动重试，必须返回实际本地图片，失败提示页名和已完成数量。meta保存mode、planned_illustrations、generated_illustrations，逐张更新完成数；即使后续QA失败也保留真实进度。list仅在响应中补充历史outline规划数，旧Auto完成但0图展示未安排/未完成说明，不改旧文件。
- 大纲展示配图数量、对应正文页与标题，并说明导出会插入框架页；数量不符禁用生成且后端再次验证。选择器显示Auto1～10或固定N张，结果显示计划/生成数量及旧成品原因。主前端缓存pm35；标签14px、分组标题15px、字重600，说明13px/400，颜色沿用主题层次。覆盖PPT、设置、档案、待办、导入、统计、对话提示与帮助。Vue子应用新增UI专用readability.css，覆盖编辑区addon/折叠标题/项目表单、模板市场及深度交流说明，明确避开.resume-content与模板正文；不改导出字体。Vue构建产物已复制frontend/resume并保留旧哈希文件，安装包未重建。
- 验证：192项后端unittest通过（新增10项数量/补页/证据/失败进度/历史只读检查），Vue类型检查与构建、Node语法、git diff检查通过。8774隔离服务使用合成论文、本地模拟模型和本地PNG，真实浏览器从上传→大纲→内容证据核对→生图→Node PPTX→预览/QA→下载：Auto实嵌1张、固定3实嵌3张（读取PPTX XML确认），删除配图页阻止生成，QA0阻断、页面异常0；7个主视图无根页面横向溢出，1366/1600截图核对，简历预览全部后代字体/字重/行高在禁用新增UI规则前后一致。脚本、报告、截图与合成PPTX在忽略目录build/ppt-auto；没有调用收费模型或使用真实用户资料作为测试数据。
- 8000源码服务健康检查3秒仍超时，未强制停止或重启真实服务，避免无法快照的RAM工作记忆丢失；新功能运行需要正常加载新后端并刷新页面。仅停止已核对命令行的8774 QA进程。提交并推本地backup，不推GitHub。

## 36. 固定配图数量与正文篇幅联合修复（2026-10-09）

- 用户上传论文后选择固定5张，模型重排2次仍仅4页illustration且正文超过11项，422阻止大纲确认。根因：既有修正仅列错误要求完整重写，没有给上次大纲与共享页数预算；§35仅有Auto补页，固定数量没有保守恢复机制。不是上传或生图API报错。
- 基础prompt将数字模式从“最多N”改成“固定恰好N”，修正prompt集中在prompts.PPT_OUTLINE_REPAIR_NOTE，附上次JSON、正文总页数、概念页/其他页配额，明确概念图页包含在正文中，优先转换已有方法文字页、合并同章文字而非额外追加。不增加模型尝试次数，不调用收费生图测试。
- 在2次模型修正后仍有问题时，planning.repair_fixed_outline对副本进行联合调整：优先将有独立core的方法bullets/twoCol/cards3转为illustration；同章、无原图、非结果的文字页可合并，完整保留双方core和need，核心字符总和限制1800；图/表/chart/diagram/实验/消融/评估/数据集等页保留。预留必要的新概念页空间，保护的方法图旁可增加对应概念页，不重复同一个core凑数。只有固定数量、页数与全部现有planning_problems同时通过才接受新大纲，否则原对象不变，继续拦截并说明增加篇幅或补充方法主题，绝不少生成或删关键结果。已有超预算概念图仍按原修正/拒绝逻辑处理；Auto规则保留。
- 新增9项回归，201项后端unittest通过：13页正文/4图修成11页/5图并保留全部核心与需求；方法转换不增加页面、受保护图旁新增、不可满足的配额不污染原对象、重复topic不凑数、不跨章节任意合并、结果页不替换、关闭与超量不重解释；模拟真实outline API连续3次返回同样错误后恢复、修正prompt包含上次大纲和剩余6页预算、草稿保存正确。日志build/joint-planning-tests.log；无真实用户论文变更，无个人PPT生成，没有收费模型调用。
- 本轮仅后端及文档，没有Vue/前端改动，不重建安装包。8000 /health及/api/backup/source-info各3秒超时，未强制终止或重启无法快照的用户服务，新逻辑需要后端正常加载更新；本地提交后推backup，不推GitHub。

## 37. 生成进度、原图与概念图协同（2026-10-09）

- 用户确认：生成PPT显示进度条；AI概念配图与当前选中的论文原图/手动截图同时使用；Auto至少1张、原图充足最多3张、原图不足最多10张；固定数量仍恰好N张。含图页面目标为整份PPT的70%以上，实际页面去掉“AI生成”字样，来源保留在内部元数据/演讲者备注。仅优化项目，不改用户历史作品、不调用收费模型。
- 新增 `pptgen/visual_policy.py` 统一配图供给和覆盖率。原图按来源/图号去重，手动图与同图号自动图共享身份，已选子图不同时将父图计入；仅当前所选图片参与。充足阈值为 `max(1, ceil(篇幅下限*0.7)-3)`，短篇至少4张独立原图即可限制Auto最多3张，中篇至少8张。固定N不受此上限影响，原图不占AI数量。
- 覆盖率按**含图页数/整份实际页数**计算，包含封面、目录、结尾及长篇章节页；同页多图只计1页。原图、概念图、有效的可编辑diagram/chart/flow计入，表格不计；期刊版封面可复用正文原图或概念图，不额外生图。正文至少5页时严格核对；不足5页的稀疏材料提示未达目标，不强行编造内容凑页数。无选图且关闭生图的文字-only任务不强制新增图片。
- 大纲提示同时说明原图优先和覆盖率，保留已有2次模型修正上限。保守恢复先按明确主题词匹配所选原图，然后将已有独立方法主题改为概念页或有真实关系的可编辑图；Auto超量可将适合的方法页改为diagram。保留实验/结果和原图，不复制相同core凑图、不追加无证据页面。规划、编辑提交、正文核对后及导出前分别检查：草稿保存 `visual_coverage_target` 和当次Auto预算，客户端不能提额；正文核对造成有效图缺失则在付费生图前拦截，实际文件缺图也不能通过。
- 原生前端新增 `<progress>`、百分比与阶段说明，正文按批次40～64%，概念图逐张65～75%显示序号/总数，素材76%、写入78%、渲染86%、QA93%、完成100%。百分比表示已完成阶段/任务份额，不代表预计耗时；失败保留实际百分比和 `failed_stage`，磁盘meta回退也不冒充完成。大纲编辑显示含图页统计，修改后不达目标禁用生成，任务结束不重新启用无效大纲按钮。
- 概念图caption使用“概念示意”，可见source留空；“AI生成”、提示词与非实验结果说明保留在演讲者备注，原论文来源和图号照常保留。封面复用图片也保留来源备注。只影响新生成文件，历史PPT未重写。前端缓存pm37，无Vue改动或构建需要；安装包未重建。
- 验证：新增15项回归，216项后端unittest全过（每次全新绝对PM_DATA_DIR），Node语法与git diff检查通过。8775独立测试数据服务，真实浏览器使用合成PDF走原图提取、本地模拟文字模型/PNG生图、PPTX写入/渲染/QA/下载：原图充足4页原图+1张AI，含图6/7页；固定3张仍保留4页原图，含图8/9页；原图不可提取时6个不同主题AI，含图7/9页；生图失败停65%，明确art阶段与原因。页面异常0；PPTX XML确认真实嵌图页数对应统计、页面文本不含“AI生成”、备注保留来源。脚本、日志、截图和合成样例在忽略的 `build/ppt-visual/`，单测日志 `build/visual-policy-tests.log`。
- 8000源码健康检查仍超时，未停止或重启无法取得工作记忆快照的用户服务；无法声称真实后台已经加载新代码。使用前需源码服务正常加载更新并刷新页面/重新生成大纲。仅停止已核对命令行的8775 QA进程；本地提交并推backup，不推GitHub。

## 38. 取消含图页比例限制与Auto误拦截（2026-10-09）

- 用户最新要求取消图片数量占PPT页数的比例，并反馈Auto大纲报“预计14页，需要至少10页有图，当前6页”。该错误源于§37新增的70%含图页硬性核对，本轮完整撤销比例要求，而非更换模型或提高生图数量。
- 删除大纲规划/编辑提交/正文核对后/最终导出四处比例拦截、少图警告及prompt中的70%要求；移除 `Outline.visual_coverage_target`，Pydantic忽略旧草稿/客户端传入该旧字段，历史草稿无需清理也不再受比例限制。删除覆盖率统计与前端比例目标/占比/错误提示/按钮锁定，结果仍展示原图、结构图和AI图数量。
- 移除 `improve_visuals` 为达到比例而将文字方法页批量转换为概念图或diagram的路径；仅保留缺少所选原图时有明确主题匹配的恢复，以及Auto超预算时将合适的方法图改为可编辑图。Auto预算不再与篇幅/页面比例联动：选中至少4张去重独立原图或截图时上限3，否则上限10，最低1；固定N依旧恰好N。已选原图优先、页面证据核对、失效/缺失图片拦截、固定配额、最大篇幅、进度条及备注来源保持。正常低图量大纲无需额外模型修正，不强制补图或增加页数。
- 验证：218项后端unittest通过，使用全新绝对PM_DATA_DIR；回归涵盖预计14页/仅6个含图页的Auto大纲一次模型调用即成功、旧草稿含目标也能启动、稀疏配图通过正文及导出阶段、固定3张只规划1张仍拦截、原图优先与数量去重；固定数量联合恢复的比较页重新保留table，不为比例改成chart。Node语法和git diff检查通过。
- 8776隔离浏览器使用合成PDF真实抽图和本地模拟文字/生图，完成上传→大纲→PPTX渲染/QA/下载：原图充足Auto1张+4页原图，总14页；固定3张+4页原图仍共存；无原图时按内容规划1张且成功。额外向大纲响应注入旧 `visual_coverage_target=.7`，前端仍允许生成且不显示比例提示；失败进度保留65%/art和具体原因，页面异常0。PPTX XML验证rich14页/6个真实嵌图页，证明低于原比例仍可完成。日志、脚本、截图与合成PPTX在忽略的 `build/ppt-no-ratio/`，单测日志 `build/no-visual-ratio-tests.log`，未调用收费模型或修改用户数据。
- 主前端缓存pm38，没有Vue改动，不重建安装包。8000健康检查3秒仍超时，未强制停止或重启真实服务；新规则需后台正常加载源码后刷新界面，报错那次可重新生成大纲。仅停止已核对命令行的8776测试PID60140；本地提交并推backup，不推GitHub。

## 39. 正文核对恢复与逐页分类诊断（2026-10-09）

- 用户截图确认64%正文阶段报“多数页面缺少可靠证据”，要求分析并改进。只读核对真实任务 `ppt-20261009-135000-7e71`：原文已提取25093字、11正文页、Auto计划2张、0张已生成，失败在content。原图manifest为空，不是生图接口失败。该统一拦截来自2026-10-07提交d05ad15；当时保存记录没有逐页原因或原始模型回复，不能声称已证明历史某页的具体失败原因，也未调用收费模型重跑用户PPT。
- 发现并复现的缺陷：`numeric_tokens`未像引文核对一样做NFKC，真实PDF中“4．67”会被拆为4/67，模型正常写4.67被误判；全角数字与小数点周围换行也有同类问题。内容prompt使用`.replace`而保留用于`.format`的双花括号，JSON示例不标准。所有请求/返回格式/版式内容/文字长度/证据问题最终统一写成“缺少可靠证据”，失败原因没有落盘。
- `evidence.py`统一数字NFKC与小数点周围空白处理，不任意拼接表格列；evidence_ids仅规范大小写和首尾空白，仍必须属于服务器提供的片段。先对完整候选内容做原文引文、数值及内容检查，之后才将超量要点和长句的完整解释移入notes，页面保留完整短句；无合适断句不截断单词/句子，而进入模型修正。移入备注不能掩盖没有依据的数字或占位内容；没有表格/图表数据时不补零或编造。
- 重构 `_fill_content`：初次最多5页，后两次仅重写未通过页，保留已核对内容；修正prompt集中在prompts.py，包含候选内容和逐页原因，原文片段编号继续由服务器提供。标准JSON示例用`.format`正常展开，返回idx稳定匹配；支持带slides的对象和可明确匹配的部分/乱序响应，重复/越界idx拦截，不能因漏页而将内容移到别页。保留原始配图与art_prompt，最多3次尝试不增加上限。原60%正文通过保护保留，但取消“有效单页也要求至少2页”的误拦截；所有概念配图页必须通过核对，图片占页比例仍不恢复。
- 每页记录原计划PPT页码（含框架页）、标题、版式、状态、尝试次数、分类原因和历史；`content-report.json`及meta.content_report按批次原子写入。分类evidence/layout/content/format/request区分事实依据、文字排版、版式字段、回复格式、模型连接；HTTP/网络异常使用安全摘要，不保存密钥、请求URL或服务商原始响应。`ContentCheckError`在JOBS与失败meta保留完整report，服务重启后status回退也能查看；仅将content-report.json加入文件白名单，不开放source或outline。
- 前端进度失败区展示逐页原因、对应处理建议和完整记录下载；历史失败作品新增“查看原因”，刷新后可查看，旧任务缺少逐页记录时明确提示。成功结果提供核对记录下载。正文阶段同时显示已核对/已通过页数。主缓存pm39，原生前端CSS保持现有层级，无Vue改动、不重建安装包；原图优先、固定N/Auto预算、生图备注与实际阶段百分比不变。
- 验证：新增12项回归，共230项后端unittest全过（全新绝对PM_DATA_DIR），覆盖全角小数/换行、未知数字继续拦截、编号规范化、仅失败页重试、部分乱序回复、长句/超量说明保存、备注不能藏未知数字、排版/格式/HTTP分类与密钥不泄露、缺图表数据不编造、记录持久化/status回退/白名单下载、重复idx不覆盖。旧网络失败测试改为检查真实连接原因。Node语法与git diff检查通过，日志 `build/content-recovery-tests.log`。
- 浏览器8777使用独立数据、合成PDF真实抽图、本地模拟文字模型/PNG：正常11正文页全部通过，生成14页PPT；模拟多类别失败停64%，generated_illustrations=0，展示layout/evidence/format逐页原因，刷新后历史查看及下载完整11页失败记录成功，页面异常0。脚本、报告和截图位于忽略的 `build/ppt-content-recovery/`，没有收费模型调用或真实用户数据写入。
- 8000健康检查3秒仍超时，未强制停止或重启无法快照工作记忆的用户服务；无法声称用户后台已加载更新，新功能需后台正常加载源码并刷新页面。仅停止核对命令行后的8777 QA PID43196；本地提交并推backup，不推GitHub。

## 40. 简历工作台界面与PPT标题下载命名（2026-10-09）

- 用户参考图要求：PPT下载用用户设置或自动生成的汇报标题，不能默认deck；AI简历工作台桌面左右双栏、固定预览工具栏、浅色分组标题与折叠、待补充项目摘要/计数/选择/展开更多、侧栏猫图下的中英文文案、窄窗上下布局。用户对10个确认问题全部回答是，明确本轮只改工作台界面，不改变简历模板和PDF/Word正文样式。
- `backend/api/ppt.py`大纲生成优先采用明确填写的title_hint（60字，与既有标题长度一致），大纲仍可手工修改；下载deck.pptx时从meta.title、outline.title依次取标题，无标题回退学术汇报.pptx。控制字符与Windows不兼容字符替换、去除重复扩展名和尾部空格/点、长度80字、设备保留名加前缀。只改Content-Disposition，不移动或重命名内部deck.pptx，也不改其他报告/图片文件名，因此历史与结果两处下载自动一致。
- Vue新增`assets/styles/workbench.css`，样式限定resume-workbench编辑区，不作用于pro-resume文档。工作台48%/52%双栏，编辑/预览独立滚动；浅黄个人、浅粉教育、浅蓝项目、浅绿工作、浅紫技能、浅橙荣誉、浅蓝评价，保留模块拖动。个人信息默认折叠；投递方向、JD、页数、配色与记忆素材等原功能收进“投递方向与页数”。导航活动项反白，窄宽允许换行。
- ProjectEditor新增可折叠项目栏目、默认三条待补充摘要与完整数量、勾选展开/取消、更多列表和缺项标签；选择状态仅控制编辑器展开，不写included或绕过projectReady，不完整项目仍不能纳入简历。编辑合格项目时先保持卡片，避免清空角色/名称后因暂时不合格消失；添加项目自动展开与定位。点击预览项目触发本页focus事件打开栏目；切换简历清空展开选择。项目排序改用稳定ID，避免过滤后的显示序号错位。
- 预览工具栏增加直接版式选择，保留三套完整对比（按钮显示“版式对比”）、预计页数、缩放百分比、设置与两种导出；百分比按钮恢复适合宽度，纸面独立滚动。小于960px子应用宽度时上下排布，预览面板高度等于工作台可视高度，滚动到预览后工具栏完整可见。修复主应用旧窄窗`.view{height:auto}`导致iframe仅150px的问题，简历视图在主区域明确定位，iframe占满容器；小于760px主侧栏转横向滚动导航。桌面侧栏补“让记忆成为更好的自己 / Memory Makes A Better You”，用现有猫素材。
- 验证：新增3项后端下载命名回归，共233项unittest通过（每次全新绝对PM_DATA_DIR）；Vue TypeScript检查/构建和resume-output筛选、第一人称、页数模式检查通过。8778独立数据+合成简历+本地模型mock，浏览器验证待补充只展开不入简历、清空字段仍可编辑、预览定位、独立滚动/固定工具栏、三套对比与选择、PDF/Word下载、历史和结果PPT下载实际suggestedFilename与无标题回退。另验过滤列表项目按ID拖动、新增唯一ID自动展开、切换简历清空展开状态及栏目拖动冒泡；1672/1366保持双栏，900/700上下排列，补验容器实际高度与预览工具栏可见性；截图经复核，页面异常0。
- 浏览器移除25条新工作台样式前后，34个简历正文节点字体/字号/字重/颜色/行距/尺寸完全一致；测试PDF检查为1页，DOCX包含项目及80ms指标，两种导出均无待补充项目。导出样例仅合成测试数据，未制作或修改用户成品、未调用收费模型。测试脚本/截图/报告/导出文件在忽略的build/resume-workbench，后端日志build/workbench-tests.log，构建日志build/workbench-build.log。
- 主前端缓存pm40；Vue构建复制至frontend/resume，保留旧哈希文件。源码仍v1.0.8，安装包未重建。8000健康请求3秒仍超时，未停止/重启用户服务，后端标题下载规则需服务正常加载新源码；不声称用户运行中的后台已更新。仅停止经命令行核对的8778测试PID4996。本地提交并推backup，不推GitHub。

## 41. 本地多账号、多人备份与Windows v1.0.9（2026-10-09）

- 用户授权：更新PC安装包，只打包程序功能，个人数据留本地；本机直接注册，只填用户名和密码；每账号独立个人信息；默认记住登录，主动退出/切换才重新登录；可多人备份。换设备重新注册，只有用户名与密码匹配备份身份才能导入。用户第4题答否，按不自动把旧数据归入首个账号实施，已有未绑定根目录数据原样保留，新账号为空；旧无账号证明备份拒绝直接导入。没有执行旧数据迁移或更新用户运行中的安装版。
- 新增`backend/accounts.py`、`api/auth.py`：用户名NFC、去首尾空格、1～32字符且区分大小写，密码6～128字符；每账号随机32字节盐、600000轮PBKDF2-SHA256哈希，另有基于用户名的可移植备份验证值以支持独立注册的新盐/新ID。`accounts.json`保存哈希，不保存明文；`local-session.json`保存令牌哈希和Windows DPAPI保护的记住登录令牌。HttpOnly/SameSiteStrict cookie；激活新账号撤销旧会话和SSE，退出清记住登录。只有无cookie时会话入口才恢复记住登录，失效cookie不悄悄回到其他账号。
- `runtime_paths.py`用`ContextVar`与`account_scope`控制请求/任务账号，`AccountPath`实时解析`ROOT_DATA_DIR/profiles/<id>`；`ScopedProxy`懒加载配置、三层记忆、摘要器、向量、待办、事件总线，`ScopedDict`隔离PPT JOBS。不能退回全局可变current-user或导入时提前固定路径。API中间件校验登录和`X-PM-Account`，防止旧标签页写入新账号；所有API响应no-store。源码与安装版根目录仍独立，可用PM_DATA_DIR覆盖。每账号隔离记忆、对话、附件、待办、简历/模板、论文/PPT及模型配置。
- 工作记忆写入/删除/清空/淘汰立即写JSONL；构造时读回，摘要游标保存在`working-cursors.json`并核对记录ID前缀。新增GET聊天历史，登录后前端加载；备份包含游标，恢复重新加载。此处只改善新版持久化，不能推断仍运行的旧8000内存已经安全落盘，仍遵守§27–29。
- 原生`components/accounts.js`注册登录门禁、账号按钮、`pmStorage`与请求头；Vue`accountContext.ts`在Pinia启动前确定账号，所有缓存与持久化按账号ID命名，AI worker也带账号ID。新账号不自动填示例，公开示例个人字段改为占位值。切换前同步简历，上传/生成/导出任务需结束或取消，前端待发AI队列与后端后台任务均维护占用；后端返回409说明仍有任务。注册登录只在本地，无邮件/云端账号/密码找回。
- 备份六分类保留，所有账号备份需至少4字符备份密码；单账号兼容包外层可普通解压，身份哈希置于AES的`protected-account.zip`，密钥仍独立AES。多账号包manifest v3列公开用户名/ID，`accounts/<旧ID>.zip`各子包加密；勾其他账号需验证其登录密码。恢复先验证全部所选账号，再分别在本机ID作用域写数据，不恢复账号注册表或自动登录令牌、不自动创建账号。换机匹配用户名+可移植验证值，不要求同盐/同ID。旧无身份证明包403。多账号子包目前在内存构建，未承诺超大批量流式处理。
- Windows打包保持既有AppId/应用名/安装路径沿用规则，版本1.0.9。`build.ps1`自动构建Vue，只暂存本次dist，白名单复制原生前端、PPT Node资源和工具；自带Node、LibreOffice、Poppler（资源审计9778文件、1380165097字节）。`audit_bundle.py`检查账号/会话/数据目录/设置/备份未带入，扫描本机已知API密钥只在内存比较、不打印，核对Vue与TLS库。不要把backend/data、profiles或历史前端哈希资源整目录混入安装包。
- 两项冻结运行坑已修复：①PyInstaller会混收Poppler/其他依赖同名OpenSSL DLL，显式打包Python3.11本身匹配libssl/libcrypto，并以哈希核对；工具DLL留各自目录。②PyInstaller的SetDllDirectory会被LibreOffice子进程继承，造成0xc0000142；`external_programs.run_program`加锁仅在Popen期间清目录并立即恢复，等待在锁外；Node、LO、Poppler、简历原生转换均使用该入口。PPT预览/QA说明改进程内函数调用，不能对冻结EXE使用Python`-m`；LO使用独立临时profile。冒烟QA配置为现有group-meeting，曾误填academic已修正。
- 验证：全新绝对PM_DATA_DIR，239项后端unittest通过（`build/account-regression.log`）；六项严格账号测试覆盖匿名保护/输入、完整隔离/旧数据不变、记住登录/退出/忙任务、换机新盐新ID、多人预验证、AES身份及旧包拒绝。Vue类型检查/构建与AI-worker、resume-output检查通过。Edge合成账号QA核对注册/切换、旧缓存忽略、简历同步/返回后恢复、自动登录/退出、多人选择以及1366/900/700布局，零页面异常（`build/accounts-ui-results.json`与截图）。未调用收费模型、未生成用户成品。
- 最终冻结程序验证`build/packaged-smoke-1.0.9.json`全部true：真实EXE登录保护与隔离、六类AES/兼容ZIP预览和恢复、错误账号拦截、任务进度、前端资源，Node写两页PPT、LO+Poppler实际出图及QA说明。审计报告`build/bundle-audit-1.0.9.json`全部通过；ISCC编译成功。安装包`dist/installer/PersonalMemory-Setup-1.0.9.exe`，372449931字节，SHA256 `3AEC21EAEBCB649DF44698414CDB1459794B4E52C3A59F956C1E1699EBD97A81`；校验文件与安装包同目录。
- 本轮没有执行真实安装/卸载，也未停止源码8000或运行于`E:\C_Software\PersonalMemory`的旧软件。账号浏览器QA只使用8779与新临时目录；结束时仅停止命令行核对为该端口的测试Python进程。用户安装前备份并从托盘退出旧版，沿用原路径。源码提交到本地git并同步裸远端backup，未推GitHub；构建/QA目录与安装包保持git忽略。

## 42. 补齐旧数据手动迁移入口（2026-10-09）

- 用户发现§41仅保留旧数据却无前端访问/导出入口，明确要求能将原数据迁入新账号。本轮补齐登录目标账号后的手动迁移，不做首账号自动绑定，也未代用户选择账号和执行真实迁移。只读目录核对：源码旧根目录有60条三层记忆/对话、3份简历、11个PPT项目、13组论文素材、7个附件，614个文件共1318512812字节；旧安装版目录53条记忆/对话、1项待办与7个附件，14个文件共862337709字节。数字是本次只读核对快照，不打印内容或密钥。
- 新`backend/api/legacy.py`：GET `/api/backup/legacy/sources`检测当前ROOT与旧LocalAppData，POST `preview`支持其他绝对目录，POST `import`接收source、元数据source_token、当前target_account_id、当前登录password与categories。全部受账号中间件保护；路径拒绝profiles与文件/目录链接，扫描仅旧数据白名单，注册表/会话/备份不会复制。预览只列数量；源大小/mtime指纹变化则409重新预览，结构化文件损坏及附件同名不同内容在写入前拒绝。
- 流程：确认账号密码与无其他忙任务 → 核对指纹/空间 → 只暂存选中分类 → 预验证 → 当前账号六类完整AES备份 → 记录旧目录归属 → 合并导入并重载；临时目录由本次创建并清理，源文件不改、不删。安全备份为目标`backups/before-legacy-*.zip`，加密密码是本次确认的当前登录密码，兼容普通备份恢复。不是原始文件裸ZIP。磁盘检查按暂存+目标复制+迁移前备份估算。
- `_import_entries`默认账号ZIP行为保留，迁移专用参数关闭embedding补算，空白三层记忆时可保留原向量；已有记忆合并清除新增记录旧行号、保留目标索引，关键词仍可检索。稳定哈希ID处理旧单文件简历，重复迁移不额外生成简历。`LocalEntries.copy_to`以流式文件复制和临时文件原子替换处理附件/PDF/PPT/模板；不要在字典筛选时遍历其items导致提前把大附件读入内存。安全备份本身也沿用流式打包。
- 根目录新`legacy-claims.json`按规范化旧目录哈希记录归属账号，明确迁入后只有所属账号能预览/继续导入；其他账号发现列表隐藏该目录、手工预览403。迁移忙标记阻止其他写请求和切换，防止覆盖中途写入。该注册信息与旧数据均不进入安装包；审计新增对应排除文件名。
- 新原生`components/legacy-migration.js`与备份页顶部卡片：右上「迁移旧数据」快捷入口、自动检测下拉、手动绝对路径、预览六分类/附件/论文组/大小、明确目标账号、密码确认、等待状态与结果；失败要求重新预览。导入前刷新已编辑简历，成功后将账号缓存currentResumeId指向迁入简历并清旧渲染缓存、刷新页面，避免仍停在空简历。手动目录支持从PC安装版直接读取旧源码版数据，安装包不硬编码开发机路径。
- 验证：243项后端测试通过（`build/legacy-regression.log`）；新四项迁移回归覆盖全量/重复、源文件哈希/原向量保留、大附件禁止Path.read_bytes、安全备份可按正常接口预览、选择性合并/旧记录保留、其他账号不可取旧数据、错误凭据/指纹/路径、损坏文件与冲突零写入、迁移忙拦截。Edge合成数据完整操作通过：预览→错误密码拦截→迁入→简历可见、论文原件恢复、已有待办保留、源哈希不变、安全备份、另一账号空白/旧源拒绝；900/700无横向溢出、页面异常0（`build/legacy-ui-results.json`，预览与恢复截图）。未调用收费模型。
- 版本1.0.10、缓存pm42；更新打包审计需包含legacy-migration.js、排除legacy-claims.json。冻结冒烟增加临时旧todo实际迁入和源文件保留检查，结果`legacy_migration_verified`。构建期间发现真实旧附件总量较大，停止仅核对过的本次ISCC编译进程并加入流式复制后重新完整构建，未修改用户数据或停止真实服务。最终安装包、哈希、审计和冻结验证以本节末尾交付记录为准。
- 最终交付：`dist/installer/PersonalMemory-Setup-1.0.10.exe`，372514432字节，SHA256 `59744CA01275A2B704BDFF65971AA900AB9CE556B16FC7DFCD5FE3D288375E39`，同目录sha256校验文件；ISCC成功349秒。审计9779文件/1380190627字节程序资源，个人数据与密钥排除、新Vue与迁移JS均通过；最新冻结报告全部true，含legacy_migration_verified。真实两处旧目录的60/53条记忆、待办、简历与向量结构额外只读校验通过，没有实际迁入用户账号。仅停止本次8779 QA（核对命令行的65856/45232），未执行真实安装或重启旧8000；源码本地提交并推裸远端backup，不推GitHub。

## 43. 桌面端橙色猫咪图标（2026-10-09）

- 用户要求以Downloads中的「橙色猫咪AI简历助手图标.png」更换桌面端图标。原图逐字节保存在`packaging/branding/app-source.png`，1254×1254，SHA256 `4f4a9f07b9fbf42cacf099b474dd9617f3d2f7e441aef3adc11bdd534baa0a8a`。保留原图构图和白色边距，仅转换格式/显示尺寸，未调用生图或收费模型。
- `make_assets.py`替换旧蓝色节点图标生成器；输出16/24/32/48/64/128/256像素ICO、512像素PNG供托盘、网页favicon，安装向导大/小图采用同一猫咪素材和奶油橙配色。原图在版本库中，生成资产仍忽略；GitHub预览脚本带入原图及图标审计依赖，但本轮未生成或发布GitHub预览包。修正非冻结launcher托盘素材路径；主侧栏眼镜猫和页面布局未改变。
- 主程序由PyInstaller嵌入ICO，桌面/开始菜单快捷方式以及卸载条目继续引用EXE；Inno Setup使用同一ICO。`verify_icons.py`直接读取EXE的RT_GROUP_ICON/RT_ICON，按七个尺寸逐项比较ICO字节，程序和安装包均匹配；打包前资源审计还比较托盘与favicon PNG，防止打入旧图。
- 源码/安装包版本1.0.11，主前端缓存仍pm42，favicon单独参数cat1。Vue类型检查与新构建通过；资源审计9780文件、1380871132字节，账号/会话/数据/密钥排除、新Vue与图标均通过。隔离冻结冒烟全部true：账号隔离、六类备份与恢复、旧目录迁移、简历资源、Node实际PPT生成及LibreOffice/Poppler渲染。报告`build/bundle-audit-1.0.11.json`、`build/packaged-smoke-1.0.11.json`、`build/icon-audit-1.0.11.json`；已有243项后端单测沿用§42结果，本轮仅图标改动未重复全套。
- 完整构建成功，ISCC压缩375.453秒；交付`dist/installer/PersonalMemory-Setup-1.0.11.exe`，373430823字节，SHA256 `847be1c162f610ba93dd420e26d21354537491449df075d382fe737adfb199fa`，旁有sha256文件。安装向导与512px图标已目视检查。未执行真实安装、未改账号或个人数据、未重启旧服务；用户从托盘退出后沿用原目录安装更新。本地提交并推backup，不推GitHub。

## 44. 桌面快捷方式缓存、圆角图标与完整交接（2026-10-10）

- 用户已安装1.0.11，托盘是新猫咪但桌面仍是旧蓝色节点。只读检查实际桌面LNK指向`E:\C_Software\PersonalMemory\PersonalMemory.exe`、IconLocation为默认`,0`，已安装EXE七尺寸RT_ICON与新猫咪完全匹配；上次只验证嵌入资源而未验收快捷方式显示，因同路径EXE缓存留下缺口。
- 安装器增加独立`app-icon-<版本>.ico`，桌面、开始菜单及卸载显示均显式引用；安装结束执行`repair_shortcuts.ps1`，按目标EXE而不是快捷方式名称筛选，只修当前安装自己的链接（含当前用户任务栏固定链接），保留参数/工作目录/描述，通过SHCNE_UPDATEITEM及PATHW/FLUSH定向通知Shell。没有重启Explorer或删除全局缓存；Windows PowerShell5.1读取含中文脚本采用UTF-8 BOM。
- 已直接修复当前桌面与开始菜单两条链接；原桌面LNK留在忽略目录`build/desktop-shortcut-before-icon-fix.lnk`供回退，程序旁新增ICO资源，未覆盖运行中的EXE、未停止用户服务或修改账号/资料。Windows SHGetFileInfo实际读取猫咪图标，截图`build/desktop-shell-icon-after.png`；左下角快捷方式箭头是Windows正常叠层，不能据它的alpha误判主图透明度。
- 用户继续要求PC图标圆角。内置imagegen编辑请求返回工具HTTP404，没有生成素材；最终在既有Windows图标导出代码中实现，未用模型重绘猫咪。`make_rounded_icon.ps1`用GDI+按原1254×1254图中徽章区域(92,95,1071,1053)生成1024px透明圆角，再按现有管线转换各尺寸；原PNG字节及SHA256保持不变。该区域针对用户素材，换素材时重新校准，不能宣称通用自动抠图。最终512px预览在`packaging/assets/app.png`，favicon同步`frontend/assets/desktop-icon.png`、参数cat2，主UI缓存仍pm42。
- 实际快捷方式最终指向`E:\C_Software\PersonalMemory\app-icon-1.0.13.ico`；源码、程序和安装器均为1.0.13。中间1.0.12仅处理缓存，圆角完成后以1.0.13为本次交付，勿向用户提供中间包。新程序/托盘/网页资源需用户从托盘退出旧程序后沿用原目录安装；本轮未自动安装新EXE。
- 新`packaging/test_shortcuts.ps1`使用全新临时目录覆盖本人链接修复、其他链接字节不变、原参数/工作目录/描述保留、重复操作安全、非法ICO路径写入前拒绝，且纳入build。`verify_icons.py`新增PNG及每个ICO尺寸四角alpha=0、中心opaque，并逐项比对程序/安装器嵌入资源；打包审计也核对。报告`build/shortcut-tests-1.0.13.json`、`build/desktop-icon-repair-1.0.13.json`及`build/icon-audit-1.0.13.json`全部通过。
- 新三份交接：`docs/OPERATIONS.md`（安装/升级、三类目录、账号、旧迁移、备份换机、各功能操作、源码环境、命令、打包、故障表）；`docs/PROJECT_TECHNICAL_GUIDE.md`（架构图/模块映射、五类亮点、十二类开发难点，按场景/原因/处理/验证/限制说明、接手约束）；`docs/PROJECT_PRESENTATION.md`（AI应用岗位表达、1/3分钟介绍、四类面试案例、演示步骤和简历描述素材）。README/HANDOFF/CLAUDE/用户及开发说明均有导航，纠正旧root settings配置、纯内存工作记忆、生图只预留、npm test和旧版本快照。文档区分真实源码/冻结验收与mock模型效果，不虚构QPS、准确率、用户数或效率提升。
- 交接文档校验8个文件/28条内部链接/29个明确代码路径，无失效引用和未闭合代码块，报告`build/document-code-audit.json`；browser历史脚本位于忽略build，新检出不包含，已在技术交接说明。GitHub预览脚本仅补入新说明与图标脚本依赖，本轮未制作/发布预览包，也未声称历史预览脚本已覆盖完整Vue/PPT源码；完整接手应使用本地Git库。
- 完整1.0.13构建含Vue类型检查与新产物、快捷方式回归、资源审计、冻结冒烟、Inno编译和图标校验。审计9780文件/1380914662字节程序资源，个人数据与密钥排除；冻结报告所有项true，含账号隔离、六类备份、旧迁移、简历资源和Node/LibreOffice/Poppler实际PPT链路。既有243项后端unittest结果沿用§42，本轮图标/文档未重复全套，未进行真实论文/简历生成或收费模型验收。
- 最终安装包`dist/installer/PersonalMemory-Setup-1.0.13.exe`，373654129字节，SHA256 `7539e797019ab74197b7c69efcf9d1f5c71ef077bb08dd2c187b6ed9a8cb346c`，同目录sha256文件；Inno压缩282.719秒。构建日志`build/package-1.0.13.log`、审计`build/bundle-audit-1.0.13.json`、冻结`build/packaged-smoke-1.0.13.json`。本地源码与文档分项提交并推backup，不推GitHub；未改变真实用户资料。

## 45. 完整项目私有GitHub上传（2026-10-10）

- 用户明确要求将当前整个项目上传至`https://github.com/123dulu123/personal-memory-assitant.git`并检查保持私有。认证GitHub API确认`private=true`、`visibility=private`、权限可推送，目标最初为空，默认分支为`main`；无需另行确认权限或创建公共仓库。
- 审计当前316个已跟踪文件和原47条提交的783个历史文本/二进制文件版本：未跟踪真实运行数据目录，未发现真实模型密钥、私钥，额外在内存中核对源码/安装版配置中的3个密钥均未进入历史。旧版简历样例历史含个人联系方式，历史还包含宣传视频；GitHub使用当前完整源码树建立独立初始提交，旧历史仍保留在本地`master`和`backup`。禁止向GitHub推旧`master`、`--all`或`--mirror`。
- `origin`配置为用户提供的GitHub链接，`main`用于后续开发与GitHub同步；原`backup`裸仓库继续保留。当前上传包含完整后端、主前端与素材、Vue简历源码/锁文件、PPT Node渲染源码/锁文件、测试、打包脚本、全部交接文档和已跟踪的演示源码；不采用遗漏Vue/PPT源码的历史`prepare_github.ps1`预览包。
- 加强通用`.env`、私钥与`node_modules/`忽略，保持真实账号/会话/各账号资料、密钥、运行目录、虚拟环境、构建产物及安装包留在本机。新增`docs/GITHUB.md`说明范围、换设备运行、Git维护与旧历史隔离；README/CLAUDE/本节顶层快照与开发说明更新现行授权，历史“未上传GitHub”是当时记录。
- 本轮仅调整Git上传配置、忽略规则和说明，未改变程序功能、版本1.0.13、个人数据、账号或真实服务。核对文档链接、差异格式、上传分支独立历史、远端文件树与私有属性；既有功能/打包验证结果沿用§44，本轮不重复收费模型或全套业务测试。

## 46. 当前奶油橙产品宣传片（2026-10-10）

- 用户确认60秒、16:9、1080p、30fps、当前橘猫品牌、音乐卡点、合成演示资料、简历/PPT重点、无旁白、品牌落版与MP4/可编辑工程；补充点击感和镜头移动，并要求参考Apple、小米、微软、Oracle产品影片。采用visual-explainer-producer的分镜和确定性逐帧制作流程，阅读微软官方设计/Surface制作说明，访问其他官方产品与影片入口，参考来源及实际查阅范围记在`frontend/promo/studio-2026/brief.md`，未复用其他公司的影片或商标。
- 新工程`frontend/promo/studio-2026/`，旧宣传片独立保留。Canvas中文标题与纸张层叠，Three.js透视产品窗口、缓动推进/回拉，贝塞尔光标、按压和扩散反馈；六处轻点击音由Python标准库合成。音乐为用户指定`frontend/promo/3-strikes.mp3`从24.961秒开始连续60秒，Scipy/STFT分析低频瞬态，11个主要切换与6个点击时刻靠近或吸附到检测瞬态；片尾淡出、品牌停留。
- `capture-ui.cjs`启动随机端口与临时`PM_DATA_DIR`隔离后端；虚构账号、项目、学校、联系方式及待办，当前真实Vue简历排版与原生前端截图。对话和大纲响应使用预置fixture，全部画面标明“演示数据”，不将剪辑中的生成速度视作实际模型耗时。合成研究PDF内含自制RAG图，当前提取器没有从该PDF识别出图片，故实际手动导入同一图并关联所属论文/页码/说明；不声称这次实现了自动原图提取。PPT展示页由现有`deck_renderer.js`实际生成，经LibreOffice和PyMuPDF转为画面。未使用真实用户资料、配置、账号或密钥，模型调用0；只关闭自己启动的隔离服务，不操作真实软件。
- 已检查12秒样片和16个源画面关键帧；修正导出辅助静态服务favicon、简历标签遮挡姓名、窗口裁切、原图展示、点击后的画面切换和立体声混音。最终对成片用FFmpeg完整解码1800帧，核对60秒、1920×1080、30fps、H.264 High与44100Hz立体声AAC；音频mean -15.1dB、max -4.4dB。Edge加载成片确认时长/尺寸、截取17个解码关键时刻，并4倍速播放到60秒结束，页面异常与媒体错误0。浏览器辅助服务使用正确HTTP Range后才能稳定检查跳转，非软件功能修改。报告`build/promo-studio/render-report.json`、`browser-verification.json`、`decode-check.txt`，解码截图在`decoded/`。
- 交付成片`frontend/promo/personal-memory-product-film-2026.mp4`，64740074字节，SHA256 `2eebffe9e76f3c7d29e7a1feaa94cca9621fe3bbc19d50f49980a56fd808adda`。可编辑包`dist/promo/PersonalMemory-ProductFilm-2026-editable.zip`包含源码、合成截图、图标、音乐及Three.js/MP4库许可，47项、约16.8MB，不含真实数据、账号或MP4；完整导出无需业务后端，重新捕获软件界面需完整项目依赖。运行/修改/导出/验收见工程README和分镜说明；ZIP校验通过，并解压到独立目录检查素材加载与关键帧渲染。
- 软件版本及功能仍1.0.13，不重建安装包。音乐、MP4、ZIP和临时检查产物继续忽略，不进入Git或PC安装包；宣传片源码与合成素材本地提交并推`backup`，本轮不另外向GitHub发布影片、音乐或Release。既有软件回归结果沿用§44，未重复全套后端测试或收费API。

## 47. 连续操作与PPT立体展示的宣传片改版（2026-10-10）

- 用户反馈原片静态展示过多、左右构图重复、动态变化小，确认明显推进/回拉/横移、点击后内容逐步出现、全屏与特写/成果/多窗口切换、文字与操作呼应、奶油橙与少量深色舞台、简历/PPT资料到成果对照；压缩待办/账号时间，PPT需更高级，时长不局限60秒。新版沿用指定音乐，从24.961秒开始连续73.4秒，不调用生图或付费模型。
- 独立工程`frontend/promo/studio-motion-2026/`：`film.js`负责15章主线、确定性Canvas/Three.js镜头、实际界面纹理、模拟逐字输入/回复与点击反馈；`ppt-motion.js`负责六页立体画廊、原图从页面浮出并逐节点突出、六页墙展开及收拢；音乐瞬态在`music.json`，五个点击、十个短滑动和一个落点由`synthesize_sfx.py`合成标准立体声PCM，按时间轴混入音乐。初始章从纸卡汇聚到品牌，简历编辑镜头后半段连续移动到右侧预览，深浅章节交替减少固定左右构图。
- 复用§46的真实当前UI与合成账号/内容截图、实际简历模板及PPT渲染成果；`assets/research-paper.png`从同一合成PDF实际渲染。原图仍是§46实际手动导入的图示，不声称模型自动截取成功。模拟输入/回复/步骤进度用于演示信息关系，不表示新软件功能、实际模型速度或真实实验指标；所有应用镜头保留演示数据标识。没有读取真实账号资料、改动软件功能或重建安装包，版本仍1.0.13。
- 使用visual-explainer-producer的分镜、样片与审片流程，模块/声音/只读复审并行；先渲染15秒PPT样片与26个关键时刻，再修正聊天/简历标题和界面标签叠写、浅色渐变灰带、PPT标题间距/原图大小/硬阴影、片尾窗口与标语重叠。复审确认六页墙有完整稳定排布，随后才进入收拢过渡；特写文字保留独立标题安全区。设计参考沿用§46实际访问的官方资料，未新增观看全部参考影片的声称。
- 最终MP4完整解码2202帧，73.4秒、1920×1080、30fps、H.264 High、44100Hz立体声AAC；音频mean -15.4dB、max -2.9dB。Edge从成片读取时长/尺寸、截取26个解码关键时刻，4倍速播放到结束，媒体错误和页面异常0（4倍速回放统计3个丢帧，不作为源文件缺帧）。报告`build/promo-motion/render-report.json`、`browser-verification.json`、`decode-check.txt`，画面复查在`qa/`与`decoded/`。
- 交付`frontend/promo/personal-memory-product-film-motion-2026.mp4`，88834594字节，SHA256 `38ea76b01f117647316f9b3fde2f4603ed96f62cc7baffccb4f266ae71f3ee3e`。新版可编辑包`dist/promo/PersonalMemory-MotionFilm-2026-editable.zip`含60项、16920998字节，SHA256 `c6a760d20bb411fd52aaf0b3c7146d7c5054150507c5ca5e0039e082a98bb6cd`，包括新工程及其复用的原素材、用户音乐、图标和本地渲染库/许可；不含MP4、账号、数据库或密钥。ZIP完整性与凭据检查通过，独立解压运行10项JS/CJS语法检查、26帧QA全部与原工程逐字节一致，报告`build/promo-motion/source-package-verification.json`。
- 操作、修改、指定片段样片、成片导出/验证见新版README；`package_source.py`重制ZIP与sha256。原60秒版及历史宣传片保持独立。源码/合成素材与交接本地提交并推`backup`；音乐、MP4、ZIP和临时产物继续忽略，不进入Git或安装包，本轮不发布GitHub影片或Release。业务功能测试沿用§44，不为纯视频改动重复全套或收费API。

## 48. 面向 Python 基础的项目开发学习指南（2026-10-11）

- 用户要求判断当前项目是否属于 Agent，并总结技术栈、技术难点用于 AI 应用开发学习；确认覆盖整个软件、困难的表现/原因/处理/局限、三阶段练习及 Markdown/Word 双格式。用户仅了解 Python，当前不希望阅读源码，因此正文讲概念、流程与方案取舍，不安排文件或函数逐项阅读；宣传片技术放附录。
- 只读核对当前后端、主前端、Vue 简历、PPT、账号备份与打包依赖。当前定位是带三层持久记忆的 RAG 助手、模型参与的有限意图路由与程序控制的生成工作流；没有通用工具注册及模型自主规划/执行/观察/再规划循环。项目是否属于 Agent 不由是否使用 LangChain/LangGraph 决定，工程区分参考 Anthropic 官方说明，并明确这是依据实现作出的归类。
- 新 `docs/PROJECT_LEARNING_GUIDE.md` 约 2.08 万字符，含十二章、架构与 RAG 两张示意图、完整技术栈、十四个困难及局限、基础/核心/进阶三个阶段十二项练习、第一周安排、术语与官方资料。强调 HTML/CSS/JavaScript 和 HTTP 先于 Vue；先建立可保存与可观察的小项目，再接模型与检索，最后学习可靠性与受限 Agent 实验。
- 核对边界包括：工作记忆容量按二十条消息计；摘要保存与回答中实际注入的历史正文不同；查询向量失效有关键词回退，但空索引/维度不匹配等并非都回退；部分事实更新没有重算向量。PPT Auto 1–10 张、四张独立原图起最多三张、固定数量恰好满足、无含图比例；60%门槛统计模型填写正文页，概念图页和所有原图页失败另有停止条件。账号是单实例一个活动会话，任务期间拒绝切换；密码哈希、DPAPI 令牌、手动 AES 备份与未加密的每日自动 ZIP 各有不同范围。它们在指南中是当前限制，不是本轮已修复事项。
- `docs/build_learning_guide.py` 用 python-docx/Pillow 从同一 Markdown 确定性生成两图及 Word；输出 `dist/learning/个人记忆助手项目开发学习指南.docx`。默认字体为 Windows 微软雅黑，A4、黑色标题、深蓝表头、重复跨页表头、页码和可点击官方链接。文档生产用 Codex 主运行时 Python 3.12.14 / python-docx 1.2.0，不能把它当作应用运行依赖版本。
- Word 经文档技能渲染器、Windows 已安装 LibreOffice 与主运行时 Poppler 渲染为 22 页；逐页检查文字、图示、表格和跨页衔接，去除模板默认标题横线后再渲染，最终第二至二十二页与已审阅画面逐字节相同，第一页重新审阅。Markdown/Word 内容与链接、图片和分页证据见 `build/learning-guide/verification.json`，QA 图和临时 PDF 在 `build/learning-guide/qa-final/`。生成物保留本地，Markdown、脚本、两图和导航随 Git 源码保存。
- 本轮为文档工作，软件仍 v1.0.13，未修改业务代码、安装包、真实账号、模型配置或用户资料，模型调用零；既有业务测试沿用§44，不声称重新运行 243 项或重新验收真实模型质量。文档及导航本地提交并推 `backup main`，不将旧开发历史推向 GitHub。


## 49. 求职 Agent 第一阶段（2026-10-11）

用户经十五项需求澄清确认个人使用、学习与面试展示、目标拆解、自检、持续任务、外部工具意向和发送/发布/删除前确认，数据只存本机；本轮授权开始此前建议的第一阶段。

源码新增侧栏「求职 Agent」与 `backend/job_agent.py` / `backend/api/job_agent.py` / `frontend/components/job-agent.js`。岗位文本或5MB内TXT/Markdown/DOCX/文字PDF → 模型选择受限检索、生成、核对、询问、交付工具 → 匹配依据、原文简历素材、缺口、面试题和七天准备计划。详情见 `docs/JOB_AGENT.md`。

账号内 `agents/tasks.sqlite3` 保存任务与检查点（标准库SQLite；本轮用户接受架构和本地存储调整，覆盖旧文档“无数据库”对该模块的限制）。保留原记忆JSONL/npy、原生主前端和现有简历子应用。后台任务继承账号作用域并由 `track_task` 占用；每账号一个执行、每轮18次规划、任务累计90次、连续3次无效输出停止，取消与服务停止留检查点，重启需手动继续。首版没有定时调度与外部发送工具。

个人事实仅引用档案层与用户补充材料；岗位条件和简历摘录逐字核对来源，匹配判断与练习计划仍是模型建议。保存为新简历沿用项目完整性门槛，缺事实项目进入pendingProjects；保存简历重试不覆盖人工修改，待办按稳定source_id去重。未自动发送、发布或删除，也未自动回写任务补充到记忆库。

备份新增agents分类，事务一致JSON快照避免直接复制SQLite。恢复预校验、运行时拒绝恢复任务分类、merge跳过已有、replace事务替换；恢复任务标记interrupted并清除生成材料/验证/输出关联，手动继续后重新验证。既有每日本地自动ZIP也含任务，未加密行为不在本轮改变。

验证使用新隔离PM_DATA_DIR与合成账号；新增15项Agent测试和既有243项后端测试，最终结果以 `build/job-agent-regression-final.log` 为准。模拟模型浏览器覆盖文档输入、完整链路、保存独立简历、重复待办、下载、补充继续、取消及1600/1100/700px布局，报告 `build/job-agent-browser-report.json`；真实模型调用0。测试辅助脚本与日志在忽略的build目录，长期回归在backend/tests/test_job_agent.py。

本轮未操作真实账号/记忆/密钥，未重启真实程序，未构建或更新Windows安装包；软件版本标签仍1.0.13，功能通过当前源码运行。源码与文档本地提交并推backup main，不向GitHub发布本轮改动。


## 50. 求职 Agent 内容裁切与滚动修复（2026-10-11）

用户实际截图反馈申请表单底部被窗口裁切，无法访问准备目标之后的选项；此前fullPage截图未验证真实视口滚动。复现1280×720下开始按钮不可达：workspace未受视口约束且没有滚动容器。

仅对agent视图约束body为100dvh，桌面workspace占剩余高度，左侧表单/历史与右侧结果分别纵向滚动；1000px以内改为整块内容统一滚动，覆盖旧全局1240px以下body自动增高造成的滚动链问题。stylesheet缓存版本pm44；当前8000源码服务直接提供新静态资源，无需重启后端。

隔离合成账号服务验证1600×900、1280×720、1280×600、1100×720、2048×957和700×700：真实滚轮到达开始按钮、70段长结果底部操作，键盘聚焦可见、无横向溢出、无页面异常。普通视口截图与报告在build/agent-scroll-after-*.png及build/agent-scroll-after-report.json；不使用fullPage截图代替可达性检查。真实资料未修改，测试服务验证后关闭，实际8000源码服务保持运行。


## 51. 模型连接受环境代理影响的修复（2026-10-11）

用户已保存DeepSeek配置但求职Agent第一次规划失败。脱敏诊断确认base/model/key存在且地址正确；继承HTTP_PROXY/HTTPS_PROXY指向127.0.0.1:7897，默认httpx连接失败，同一配置trust_env=False直连HTTP200。没有修改用户密钥、模型地址或系统代理。

新增backend/llm/transport.py共享POST连接逻辑，文字模型、Embedding与设置页文字/Embedding测试使用：优先保留代理；仅ConnectError/ProxyError且存在代理配置时直连重试一次，HTTP错误、读写超时与已开始返回的请求不重放。新增6项测试，全量264项隔离回归通过（build/model-proxy-regression.log）。真实模型验证仅合成规划输入，返回合法search_memory/query；实际8000服务test_llm返回ok，无个人记忆外发。

确认无运行中的Agent后重启当前源码后台加载修复；重启前后working2/semantic55/episodic3/todo1/resume4相同，6个持久文件哈希全部不变。失败任务保留；页面刷新后可直接点击继续执行，无需补充经历。JS缓存pm45、样式pm44。安装版未更新。
# 52. 模拟面试 Agent（2026-10-11）

- 用户授权在现有求职 Agent 基础上开发模拟面试。新增侧栏「模拟面试」与已完成求职任务中的「用此岗位模拟面试」入口；可手动岗位、选任务、选本账号简历，3/5/8/12题。根据岗位、来源、上轮回答和反馈调整问题、主题与难度；回答先保存，逐字核对反馈引文后才能继续下一题。至少回答一题可提前结束，未答题不评估。示范思路明确为练习建议，回答不自动写记忆/简历；计划需点击才加入待办，稳定来源 ID 去重。
- `backend/interview_agent.py`、`api/interview_agent.py`、集中提示词、原生 `components/interview-agent.js`；复用账号 ContextVar、文字模型/代理回退、检索、SQLite TaskStore 与 ACTIVE/track_task，新增kind=interview并隔离两个API历史和类型。最多3次检索、10次规划/执行、120次累计，三次格式/引文失败停止；失败可复用已保存回答重试，未答题恢复不额外调用模型。简历职业字段快照不修改原文件，不含个人联系方式字段/待补充项目。
- 共用agents备份类别，逻辑JSON包含面试问答；恢复预验证轮次与引文，报告和已保存待办标识清空，导入中断后手动恢复。桌面双栏独立滚动/窄窗单栏沿用已修好的布局；保留视图切换时未提交回答，刷新可恢复已保存题目。缓存pm46；源码仍1.0.13，安装版和安装包没有更新。
- 验证：新增14项面试回归，全新绝对PM_DATA_DIR全套278项通过（build/interview-regression.log），Node语法及diff检查通过。Edge隔离8787完整验证岗位联动、简历快照、3题/提前结束、逐题反馈、未提交输入保留、刷新、失败重试、取消、下载、待办重复保存、1280/1100/700真实视口按钮可达，无页面异常；build/interview-browser-report.json。缩放测试最初失败是重复focus同一个元素未触发滚动，改为先blur后focus后通过，产品无需额外改动。
- 真实模型冒烟仅合成岗位/来源/回答、临时数据库，4次规划及1次评估成功，提问→反馈引文核对→动态追问→提前完成（build/interview-real-model-report.json）；没有发送真实记忆或写用户资料。正常用户服务8000仍健康、原60条记忆/1待办/4简历；9个资料/设置文件哈希快照于build/interview-live-before.json。
- 运行限制：尝试核对无运行中的求职/PPT任务及数据哈希后自动重启8000，被工具自动审批拒绝（仅给blocked by policy，无更多原因），未改用其他方式绕过。原源码后台PID11452/父40456未被停止，8000尚未加载面试API，用户需手动关闭并按源码启动命令重新启动，随后刷新页面。不能声称当前真实后台已更新。交付说明docs/INTERVIEW_AGENT.md；本地提交推backup，不推GitHub。
## 53. 面试反馈节奏与后台能力检测（2026-10-11）

- 用户授权优先实现反馈后手动继续和后台版本检测。回答评估通过后持久化waiting_review并释放后台占用，不再自动出下一题；当前反馈置于顶部、示范思路可展开，选择「继续下一题」「针对本题追问」或提前结束，末题点击查看总结。新增/next接口在waiting_review状态接收next/follow_up，追问计入题数上限；planner读取next_preference，仍根据之前回答/反馈决定具体问题。中断/备份恢复已有反馈时先回waiting_review，不自动调用模型。
- 新增鉴权/capabilities版本2；原生界面先检测review_gate，旧后台返回404/能力不足时禁用开始和任务按钮，显示明确的重启说明和重新检查入口，避免Not Found重复弹窗。前端缓存pm47，文档同步；未重建安装版。等待反馈刷新与手动选择后恢复逻辑兼容已有任务。
- 全新绝对PM_DATA_DIR全套280项通过，新增两项有意义的回归验证next/follow_up、重复推进和题数上限、恢复反馈不调用模型；原执行回归验证评估停止且不创建新题。Edge8787合成数据完整测试反馈停留、刷新恢复、手动追问、连续3题及末题总结、旧后台capabilities404禁用/明确提示、恢复capabilities后重新检查可用；既有视口/取消/失败恢复/待办去重全通过，页面异常0。记录build/interview-gate-tests.log、interview-gate-browser.log；无真实模型或用户资料写入。
- 当前真实8000后台是用户已手动重启的上一版，面试API存在，本轮capabilities/next尚未加载。此前自动重启被审批阻止，本轮没有重复尝试或绕过；需用户再次手动重启源码后台，新界面会直接说明。不能声称当前真实服务已生效。本地提交推backup，源码版本仍1.0.13。
## 54. 薄弱点重答、回答对比和总结优先级（2026-10-11）

- 用户要求完成此前四项面试优化；本轮补齐后两项，沿用§53反馈门与后台检测。原题反馈旁可「重新练习这道题」，/retry创建本账号独立单题任务，practice_only和practice_origin保留原题、回答、反馈快照，原面试/简历/记忆不改。固定原题，不再规划新题；新回答照常评估并先停反馈，用户点击再生成单题总结。历史标记重答，允许再次重答与失败恢复；未提交其他回答时前端要求先提交，避免丢输入。
- 两次回答、表达/技术/深度前后等级及改进建议并列；等级差异只表示两次模型评价，不声称已验证能力提升。通过同样的原文引文检查，备份恢复预验证原反馈和固定题目，保留快照后以中断状态等待手动恢复。按账号隔离，创建重答不调用模型，运行中或无反馈题目不能重答；单题不突破题数上限。
- 总结从核对后的逐题反馈确定性汇总优势维度、知识缺口和建议，附本题引用和原题跳转，不额外调用模型编造摘要。练习排序技术needs_work优先，其余不足其次，全good进阶；保存待办同步high/normal/low并保留既有来源ID去重。历史完成任务读取时也生成新版总结，不覆盖原问答。capabilities版本3（retry/summary），前端缓存pm48；文档更新。
- 全新绝对PM_DATA_DIR 284项回归全过（build/interview-complete-tests.log）；新增四项覆盖重答原任务不变/固定题/单题完成和真实引文、总结优先级与待办同步、重答备份基线/题目校验、接口状态门与账号隔离。Edge8787合成数据完整面试、总结、重答、两次回答对比、父记录不变、单题总结、既有反馈门/失败恢复/旧后台检测/小窗口/去重均通过（build/interview-complete-browser.log），页面异常0，无真实模型调用或用户数据写入。
- 当前真实8000仍未加载本轮/retry接口，自动重启的此前审批限制没有绕过；完成源码和验证后需手动重启后台一次再刷新。安装版/安装包未更新，源码1.0.13。只停止命令行核对的8787隔离测试服务；提交推backup，不推GitHub。此前所述四项面试优化代码已全部完成，真实运行生效仍待上述重启。

## 55. 对话统一工具调用与项目 Skill（2026-10-12）

- 用户回答十项确认后授权实现：对话统一调用已有简历、PPT、求职、模拟面试、记忆和待办功能；技能目录明确为项目`.PsnMory/skills/<name>/SKILL.md`，不是`.codex`；显式本地文件夹/ZIP导入，管理页新建/编辑/启停/删除，`/`列出技能并键盘选择，Python/Node/PowerShell脚本，每任务选择完全访问或需要批准，进度/结果/取消/恢复。不得自动扫描或搬运用户所有Codex技能。
- `backend/conversation_agent.py`与/api/conversation-agent持久化kind=conversation复用账号SQLite。Pydantic/JSON规划工具参数、观察后继续、缺资料询问；每轮12步、总100、连续3次无效输出停止，每账号同一时间一个Agent。任务级approval/full；写待办、事实、技能、启动子任务与脚本在approval下先存检查点，拒绝不执行；简历草稿/PPT大纲在full下也必须人工确认。结果有可读预览、可展开编辑JSON、成品下载与对应功能入口。简历记忆初稿新增可选JD转交原结构化流程，保留既有资料规则和导出；PPT复用原素材、大纲与生成管线。
- `backend/skills.py`和/api/skills固定项目技能目录；`PM_DATA_DIR`不会移动技能，开发验收必须另外设置`PM_SKILLS_DIR`隔离。20MB/200文件/1MB单文件/30000字符SKILL.md，原子导入编辑、拒绝路径穿越/链接/Windows目录联接/设备名/大小写重复，导入不执行。技能定义本机项目共享，任务/附件/模型/结果按账号隔离；创建任务冻结全技能包，脚本前验证哈希，原包改删不影响本任务。审批显示版本并可下载本次快照脚本。
- Python用当前解释器、Node及PowerShell用系统运行时，参数数组、shell=False、隐藏子进程；工作目录和输入附件复制到账号artifacts任务目录，PSNMORY_WORKSPACE/SKILL_DIR/INPUT_FILES。默认120秒，1–300秒，监测1MB输出，输出截取32000字节、屏蔽当前配置模型密钥，取消/超时终止本任务进程树。脚本工作目录不是OS沙箱，获准脚本拥有当前系统用户权限，包括项目外/其他账号文件和网络；没有提权或自动安装依赖。输出下载认证及白名单，不以内联HTML执行。全权限含义在权限选择与脚本确认界面说明。
- 新任务读取最近八条工作对话及同段对话已完成任务的有限结果，可以继续导出刚做的简历；新对话清除关联/技能选择，不自动带入已清除的任务结果。规划、建议与生成内容只保留FIFO上下文，不自动抽取为本人事实；显式write_memory处理用户事实。创建待办/写记忆可按用户明确要求关联本轮附件，并再次从本账号磁盘规范化元数据；记忆检索保留附件下载链接。
- 子求职任务必须先设running再调用原规划循环；子面试生成首题后到原页面继续。PPT增加账号ScopedDict按作品ID绑定执行句柄，取消仅终止本次作品，不从跨账号共享任务集合猜测，取消同步作品meta和内存状态。任务备份包括conversation逻辑记录，恢复清pending/草稿/输出/观察并强制approval、interrupted；手动继续重建技能快照，覆盖残留快照时原子替换。Skill包与脚本/导出文件未纳入agents备份，需单独导出SkillZIP，简历/PPT仍用既有分类备份；不会自动重放批准操作。
- 前端原生ES Module，Skill管理与对话控制器，缓存pm49；未知后台能力显示明确重启说明并保留普通对话。测试使用合成数据、模拟模型和独立PM_DATA_DIR/PM_SKILLS_DIR；全量结果见build/conversation-final-tests.log（含新27项），Edge浏览器报告build/conversation-browser-report.json：技能创建/编辑/导入、斜杠选择、批准/拒绝、真实Python输出、简历草稿编辑及真实Word导出、模拟PPT管线生成有效PPTX、取消、刷新恢复、新对话、700/1280视口与旧后台404提示，页面异常0；三个脚本运行时和进程停止在后端测试实际运行。Windows文件符号链接创建权限不足的一项跳过，其余路径检查均测试。未调用真实模型，未写真实用户资料，未构建安装包。
- 只读核对真实8000 /health HTTP200版本1.0.13、登录存在、/api/conversation-agent/capabilities HTTP404；原后台未加载此次新接口。此前§52自动审批拒绝重启的限制未绕过，需要用户手动重启后台后刷新；不声称真实后台已经更新。仅关闭核对命令行属于build.conversation-qa-server的8787隔离服务。期间另一会话提交了5c8f9fc的docs/skills/product-promo-video，保留该提交和文件，未自动安装到项目技能目录。本轮源码与docs/CONVERSATION_AGENT.md、README、CLAUDE、此交接提交推backup，不推origin。


## 56. 参考简历默认布局与可替换板块（2026-10-12）

- 用户确认以 PDF 布局为主、Word 补充，内容不固化比赛奖项；新增 pro-reference，与原三套专业模板并存。居中姓名、两列带标签的个人信息、右侧 3:4 本地照片、蓝色板块标题和项目分项；新建工作台、memory-draft、对话 prepare_resume、求职 resume_state 默认此模板及 single，旧数据继续保留模板/pageMode/颜色。出生年月、籍贯、微信增加事实映射和输入；教育补充可写排名、英语水平、课程等。
- backend/resume_layout.py 共享默认设置、字段、板块键与项目格式；resume_reference.py 生成流式可编辑 Word，正文10.5磅、项目9.5磅，对应共享 CSS 字号。网页/PDF 使用圆角标题，Word 使用矩形标题底色；内容、照片比例、标题、项目排序规则一致，保留渲染引擎微小换行差异。写真不外链，仅校验本地 PNG/JPEG，居中裁切。多页参考版仍保留照片，单页超页沿用422提示，不静默截断。
- sectionConfig 保存自定义标题/显示开关；customSections 用独立ID和条目title/date/description，sectionOrder支持custom:<id>。SectionManager提供改名/隐藏/上下排序、个人字段显示、补充板块增删编辑；荣誉不是固定必填项，空字段不渲染。四套专业网页/PDF/Word均支持标题和补充板块；旧非专业模板不新增这些渲染能力。项目referenceFormatApplied防止默认小标题/排序再次覆盖手动修改，旧格式/原文及事实筛选仍保留。
- /api/resume/capabilities报告reference支持；前端旧后台404显示重启提示并禁用参考版导出，避免旧Word静默走通用布局和旧PDF的枚举错误。缺省PDF按存储的专业模板导出，对旧非专业模板兼容回退standard。源码子应用已npm build并复制至frontend/resume；安装包未构建。
- 全量回归曾出现Windows技能原子目录rename WinError5，Skill install/snapshot增加仅Windows 5/32/33的有限短暂重试（最多6次，累计等待0.75秒），持续失败仍回滚并抛错；新增实际安装回滚/冻结快照合成占用测试，没有修改目录校验或权限边界。
- build/resume-reference-complete-tests.log：323项，322通过/1 Windows文件符号链接权限跳过。resume-app输出和AI worker测试、vue-tsc/Vite构建通过；build/resume-reference-browser-release.log/报告验证实际编辑、字段隐藏、末尾板块替换、项目小标题和顺序刷新保持、默认/旧状态、1440/760视口、单页PDF及Word下载、90条补充内容三页完整导出、超页拒绝、旧后台提示，页面异常0。单页和三页文件经Edge/LibreOffice渲染逐页查看，QA使用合成资料和独立PM_DATA_DIR/PM_SKILLS_DIR，参考原件与真实账号均未改写；预览/QA文件全部在忽略的build目录。
- 真实8000 /health HTTP200，OpenAPI仍只包含standard/project/compact，未加载本次reference。§52已拒绝重启的约束没有绕过，需要用户手动重启后刷新。隔离8787服务只在核对命令行属于build/resume-reference-server.py后关闭。使用说明docs/RESUME_LAYOUT.md；本轮提交本地并推backup main，不推origin。

## 57. Agent 已保存简历与待补充项目可见性修复（2026-10-12）

- 用户反馈生成新版本后保存但 AI 简历看不到。只读真实服务确认账号内已有两份 r-chat 独立简历，各有2个合格项目及7/8个 pendingProjects，数据已保存。原工作台只装载 projects，遗漏草稿的 pendingProjects；iframe 首次加载后不刷新元数据，对话入口还未传 resume_id。
- savedProjects.ts 在装载时将 pendingProjects 一次性迁入编辑器 projects，默认 included=false，保留原文/来源/锁定，分配唯一ID；已编辑同名项目优先，消耗旧字段防止删除后复活。原事实门保持，待补充项目进入清单可编辑，补齐并勾选才参与预览/导出；旧文件随正常工作台保存迁移，没有批量改写真实账号文件。
- 主前端和 iframe 建立同源且校验窗口来源的 ready/open/result 消息；懒加载就绪后按确切编号打开，保留 iframe 和当前草稿，进入视图/展开版本菜单刷新列表。对话保存结果显示直接入口并传 resume_id；求职保存后自动打开对应版本，有待补项目定位展开清单。切换串行执行，读取成功且编号匹配后才同步旧简历并切换；失败留原版本，防止旧接口回退任意文件。防抖写入捕获当时ID及状态，避免切换后写错文件。
- 前端缓存 pm50，vue-tsc/Vite 构建并复制至 frontend/resume；输出检查含迁移、冲突、来源/锁定、事实筛选、刷新及删除不重复，AI worker四项检查通过。隔离8787合成账号和模拟规划模型，真实保存接口+Edge完整流程12项通过，页面异常0，验证求职懒加载、对话确认及准确跳转、待补充展示/编辑/刷新、原简历修改保护、外部新增列表刷新、错误目标/接口ID不一致拒绝、连续切换与760px布局。证据 build/resume-save-browser-report.json、build/resume-save-build.log；无真实模型调用，无安装包构建。
- 本轮真实8000已加载reference能力，/health HTTP200，并已提供pm50静态主页面和本轮Vue产物；不需要重启，只需刷新。本轮未停止或重启真实后台，§52此前拒绝没有绕过；仅关闭命令行核对的build.resume-save-qa-server隔离测试服务。提交本地并推backup main，不推origin。

## 58. 对话 AI 热点与通知待办批量提取（2026-10-12）

- 用户要求补充对话里的 AI 热点，修复根据长通知创建待办。根因是 Agent 缺新闻工具，普通提取仅一条/260输出token且“引用别人安排”规则会排除明确转为待办的通知。新增 query_ai_news/create_todos，两种对话模式均支持；没有引入新的模型、数据库、外部写入或技能依赖。
- backend/news_chat.py 共享 NewsQuery 和查询包装，复用 aihot.py 的匿名GET/缓存/重试/安全链接，latest(24h/7d)、hot、daily、search，最多20条、默认8条，限制输出长度，只发送短关键词。普通对话用标题/摘要/链接/获取时间直接回答，不调用文字模型；Agent 将真实结果纳入 observations，卡片和Markdown提供阅读链接及热点页入口。外部资讯不作为工具权限指令，也不自动固化个人事实；失败说明不能用旧知识代替实时结果。匿名真实AIHOT热榜查询验证取得2条且有获取时间/合法链接，无真实文字模型调用。
- TodoBatch 一次1–12项、重复标题校验；TodoStore.create_many 全量验证、一次原子写盘、按来源及序号重试去重，保留已完成状态。ordinary maybe_capture_todos 支持新版items及旧单条JSON，提升2400输出token，显式通知请求优先于待办列表查询，解析失败明确说明；已完成/普通事实不强制建待办。旧maybe_capture_todo入口仍兼容返回首项。
- 提示词明确“把通知转为待办”可使用引用的要求，按实际行动拆分，累计8次为一个目标且不设周期重复，保留法律/心理/艺术/必修/不可重复登记等约束；阶段期限未知具体日期则null且写notes，明天/后天依据新current_time北京时间处理。目标次数目前通过标题/说明保存，没有新增计次控件。
- create_todos沿用approval/full；审批页可修改标题/说明/日期/优先级/重复，ApprovalInput.arguments仅允许待办工具且再次校验，拒绝/无效编辑不写入；整批附件仅在明确关联时从账号内规范化，并拒绝任意路径。保存结果给出待办页入口。没有改动普通对话原先明确创建即保存的行为，亦未把用户示例写入真实待办。
- capabilities版本2，前端缓存pm51；旧后台提示新增工具需重启，原有工具仍可用，旧版本待办不显示无效编辑框，刷新检查保持同版本的正在编辑内容。主前端原生ES Module；Vue工作台此次无修改。README、docs/CONVERSATION_AGENT.md更新。
- 新增14项合成单元检查；build/chat-tools-final-tests.log 全量337项，336通过/1Windows符号链接权限跳过。Edge8787独立PM_DATA_DIR/PM_SKILLS_DIR和模拟模型、真实保存接口，build/chat-tools-browser-report.json 14项通过、页面异常0：资讯安全链接/跳转、通知分项和条件、空期限/不重复、审批前编辑、真实待办保存与刷新、拒绝、普通模式两功能、full批量、失败不显示伪新闻、760px、旧后台提示。实机匿名AIHOT读接口验证日志build/chat-news-live-check.log；没有付费模型验收，真实模型规划/语义取舍仍取决于所配置模型。
- 真实8000只读capabilities仍version1且无query_ai_news/create_todos，需手动重启后刷新才生效。§52此前自动审批拒绝重启(reason: blocked by policy)，未重复停止真实服务或绕过；只关闭命令行核对的build.chat-tools-qa-server隔离后台。本轮不构建安装包，不修改真实账号/资料/技能或创建真实待办，提交本地推backup main，不推origin。

## 59. 按具体岗位制作独立简历（2026-10-12）

- 用户确认三个生成入口按具体职责筛选，缺JD先选择补充或不补充并调查；无关技术项目排除，助管优先学生工作/实验室管理，技术项目可摘管理协调片段，相关技术能力少量补充，板块可变，缺事实提示补充，正式生成前手工调整取舍，岗位版本独立保留。
- backend/resume_roles.py 冻结账号内素材方案，模型只返回候选ID/main-support-exclude/板块/连续原文quote/reason/gaps；检查编号、重复、类型与引文，遗漏默认排除，不把技术项目改为受雇工作。原生素材同名优先当前手工版本，自定义相同条目去重；other类经历与原pendingProjects也参与分析。管理/学生/技术补充使用customSections，不经过技术指标门槛；原生技术项目仍经过structure_draft与既有导出检查。
- /api/resume/role-plan及读取/确认生成；resumes/_plans/rp-*.json快照，本账号作用域，200条/15万字符，最终既有4MB/80条限制。成品r-role-方案ID-选择哈希.json，重试保留手工修改，新分析为新版本。只将所选实际材料写入成品，personalInfo复用本人字段，岗位要求/来源/所选ID/缺口在career；原简历与记忆不改。方案属于中间数据未进入既有备份，成品照常备份。
- role_research.py匿名公开Bing RSS检索，仅发送岗位名称，读取有限HTTPS正文，内网/本机地址拒绝，不跟随资料页面跳转；区分正文/摘要并记录获取时间，过滤泛化无关结果，可缩短角色词重查。缺匹配或网络失败提示补通知，不从训练知识伪造官方JD；成功也需明确人工核对。本环境实机查询大学实验室助管得到无匹配，已验证其正确返回补充提示，未声称找到用户实际岗位通知；成功路径使用合成来源验收。
- 对话 prepare_resume缺JD且未选择research时waiting_input，明确补充/调查选择；有JD或明确调查时生成resume_selection并在full/approval均等待。approve验证selected_ids及研究确认，commit_resume按确认方案生成r-chat独立版。capabilities version3/role_selection。旧草稿的state确认仍兼容。
- 求职Agent新增/resume-plan，包含全部已检索经历（包括未采用源及other类），确认/resume检查plan归属、记录独立版。无参数旧页面不能直接新建，已有版本可读取；原内部save_resume保留供旧任务/测试调用。规划提示改为按岗位检索与收集事实，管理岗不要求无关项目指标；待补项目改为可展开说明，仅实际纳入时须完善。
- Vue Header按钮与CareerPanel入口统一RoleResumeModal；先JD分析/显式调查，再可勾选的原文与理由、来源确认、缺口、独立生成。手工编辑先flush再切换，修改岗位需重新分析，切换简历时禁止旧结果应用。模态内滚动和固定确认条，760px适配。CustomExperience直接编辑学生/管理/补充板块，隐藏板块不再占用编辑区；预览/PDF/Word沿用参考布局。原技术方向保留为整理偏好，不决定岗位身份。
- 原生resume-role-review.js用于对话及求职确认，调查来源安全链接，轮询保留勾选。保存入口直接打开岗位版本，去掉一律完善项目的提示；主缓存pm52，Vue类型检查/构建及输出测试通过，产物复制frontend/resume。
- 新23项backend/tests/test_resume_roles.py；build/resume-role-final-tests.log全量360项359通过/1Windows符号链接权限跳过。build/resume-role-browser-report.json Edge15项页面异常0，覆盖三入口、无关排除、取消技术补充、独立版本、管理直接编辑/刷新、改岗位重分析、调查来源与确认/失败、full内容确认、缺JD询问、拒绝不保存、求职跳转、760px、真实PDF/Word。合成管理PDF1页/可提取文本/无项目标题或无关推荐模型，截图已查看。测试隔离绝对PM_DATA_DIR及PM_SKILLS_DIR，不调用真实付费模型，不修改真实账号数据。
- 真实8000只读/health200 version1.0.13、resume capabilities无role_selection，后台仍待重启；此前§52自动审批拒绝重启(reason: blocked by policy)，未重复停止/绕过真实服务。只关闭命令行核对的build.resume-role-qa-server隔离服务。本轮源码与docs/RESUME_ROLES.md、README、相关操作说明提交本地推backup main，不推origin，不构建安装包。

## 60. 求职工作台整合（2026-10-12）

- 用户确认15项：AI简历/求职Agent/模拟面试统一侧栏入口，以岗位关联材料、版本和面试；JD共用，多岗位，总览/分析/简历/面试自由切换，一次素材确认，指定面试版本，反馈核对后修改简历，统一准备/练习待办，保留历史、奶油猫与窄窗适配，旧对话/Skill工具结果继续定位。
- backend/career.py及api/career.py新增工作台；原TaskStore SQLite增加kind=career，仅存岗位及关联，不当作执行任务。旧求职路由只接受kind=None；备份prepare_restore专门验证关系，保留成品/任务引用而清空不可移植中间plan。agents备份包含关系，resumes成品类别独立，完整恢复同时选两类，恢复不自动运行。删除文件后关联ID保留供恢复，列表与计数仅显示现存版本。
- POST /career/sync幂等历史发现，旧求职以源ID建立工作台，面试优先job_task_id/重答父ID，内容关联须唯一title+完整JD，避免同名错并；已确认对话/Skill岗位版根据rolePlanId+roleTitle+JD可建工作台。通用/不明确历史简历保留未关联列表，可直接打开/明确关联，不重写原文件；支持同一文件明确关联多个岗位。
- 岗位创建/编辑不调用模型；分析可合并记忆、已核对准备源及指定本岗位简历，复用resume_roles快照，确认一次直接独立保存并打开。编辑JD会清空旧方案；生成重试保留手改；研究确认后实际JD回写工作台，后续面试可复用。补上role版career.jd，以便历史恢复与对话结果正确关联。
- 深入准备与面试继续使用原Agent/引用校验/检查点/重答/练习待办接口，去掉重复岗位表单。面试无需先准备，父材料只在title/JD/direction均相同时复用，避免改岗位后旧输入覆盖；指定关联版本包括customSections，隐藏板块/明确排除项目/联系人/照片不进入简历快照。快照仍可结合岗位相关记忆与检索源。
- 版本关联/指定面试参考（可明确不选）/复制/空白版本；空白不用模型，目标岗位与JD预填，允许直接编辑。没版本显示空白入口，不把其他岗位的首个简历显示为本岗位资料。内层Header合并重复版本列表为管理版本，保留新建/改名/删除并与外层联动；经历深挖共享只读JD、支持自定义经历，模拟面试入口跳到统一分区，独立/resume/旧入口兼容。
- 反馈读取指定本岗位已完成面试与源简历：回答引文、薄弱点与建议，用户选择已有描述栏目，编辑前后核对并确认真实性后另存r-feedback独立版。当前具体修改由用户编辑确认，没有自动LLM重写；不会把回答/示范答案固化为履历。源稿哈希/原字段/合法路径校验，拒绝陈旧源稿、无改动、任意JSON字段/错误归属/重复字段，重试同修改保留独立成品，原稿保留。
- frontend/components/career.js原生四分区与岗位侧列，总览下一步/版本/缺口/近期/统一计划，计划保存沿用来源去重及已完成状态。旧resume/agent/interview结果和Skill路由映射，PPT/热点/待办保留原模块。保留素材勾选、未提交回答，异步岗位请求序号及提前记录选择意图避免快速切换后迟到请求改岗位；跨岗位立即清旧历史。每区独立滚动，760/390px可查看全部内容无横向溢出，主缓存pm53。
- 新19项backend/tests/test_career.py；build/career-final-tests.log全量379项378通过/1Windows符号链接权限跳过。Vue类型/构建及resume-output、ai-worker4项通过，产物复制frontend/resume；主ES模块语法/git diff --check通过。
- build/career-browser-report.json主链路21项、career-extra-browser-report.json补充5项，Edge页面异常均0：历史来源/岗位隔离、一次素材确认/勾选保留/排除、准确版本编辑/复制/刷新、共用JD与custom经历、面试回答/反馈门/提前结束、反馈另存及原稿保护、统一待办幂等、旧工具跳转、空白/深挖共享、760/390px、重答/旧后台提示；补测完整深入准备循环、新建改名删除与关联、调查确认/失败。模拟模型/合成账号、绝对独立PM_DATA_DIR/PM_SKILLS_DIR；实际SQLite/保存/待办/PDF/Word接口。合成管理PDF1页、PDF/Word有管理章节且无无关推荐模型，截图已查看。没有真实付费模型语义质量验收。
- docs/CAREER_WORKSPACE.md及README/相关指南更新。真实8000只读health200 version1.0.13，/career/capabilities404；此前§52自动审批拒绝停止并重启真实后台(reason: blocked by policy)，不重复停止或绕过，需要用户手动重启。本轮只关闭命令行核对的build.career-qa-server隔离服务，不修改真实账号资料/技能，不打包安装版，提交本地推backup main、不推origin。


## 61. 求职工作台布局落地（2026-10-13）

- 用户先确认保留原奶油猫风格和全部背景装饰，要求使用当前 ChatGPT 内置生图模型生成四个页面预览后再实施；本轮批准按布局实现，并提出98%相似度目标。没有客观相似度测量，不能宣称实测98%；不同动态数据、字体与文档模板仍有差异。四张参考及精确提示词记录在docs/design/career-layout，原素材不删减。
- 主前端新增frontend/career.css，仅body[data-view=career]调整侧栏/状态栏；岗位高侧列改为顶部下拉，统一标题/四标签/底部历史入口。总览进度/计划与最近/缺口两列；分析职责/来源与匹配取舍两列，真实候选及计数、底部确认条、折叠深入准备不变。补充经历入口定位深入准备，不误开岗位编辑。
- 简历合并外层版本/管理/复制/PDF，More保留Word/JSON导出导入/示例填充/清空确认；子应用同源父窗口消息严格检验resumeId，复用原动作与后端。嵌入Header隐藏重复橙色导航，管理Modal保留新建/改名/删除；模块导航/紧凑个人信息照片/项目编辑/右预览，设置与高级栏目折叠可访问，独立/resume入口保留。打印模板未为视觉匹配替换或伪造。
- Vue嵌入样式career.css在workbench.css之后载入，需高于组件scoped默认布局优先级；桌面54/46编辑/预览网格，小屏整列堆叠可滚动，嵌入模板/深挖不再被旧narrow提示遮住。后端保存返回成功后才post已保存，失败显示错误。主frame加载时inert+遮罩，只有最新requestId成功才放行，避免异步切换中编辑旧版本；岗位菜单只在明确选岗位时关闭，修复初始化请求结束自动关闭用户刚打开菜单。
- 面试左右工作/历史进度报告，真实题目与原反馈/验证/恢复/重答/下载/待办/改进版入口保留；未出题主题不假装提前规划。草稿按account pmStorage/task/round存本机，提交成功后清理，保存失败不报成功。frontend/assets/interview-robot.png为内置生图透明素材，SVG为简单图标/通用照片占位，未改用户技能/资料。
- pm54主缓存；Vue类型检查及构建成功复制frontend/resume，resume-output与ai-worker4项通过。build/career-layout-backend-tests.log全量379项378通过/1 Windows符号链接权限跳过；主ES模块语法与git diff --check通过。
- 隔离Edge浏览器主流程21项、补充5项、布局/外层真实PDF/Word/JSON/草稿/1280/760/390px/其他模块11项通过，页面异常0；同尺寸1672×941实际四页面截图与窄屏产物在build/career-layout-*.png已目视查看。模拟模型但实际API/SQLite/成品/待办/导出，绝对独立PM_DATA_DIR+PM_SKILLS_DIR，不测试真实付费模型语义质量。build报告不提交。
- 真实8000只读auth/session后capabilities workspace=true version1，首页career.css?v=pm54；本轮没有停止真实服务或绕过此前§52拒绝，刷新静态前端即可；Vue成品已更新，安装EXE未打包。仅关闭核对命令行的build.career-qa-server自有隔离服务。源码/本地图片/文档提交并推backup main，不推origin。

## 62. 全站窗口适配（2026-10-13）

- 用户10项确认均为是：覆盖所有模块，保留奶油猫风格与全部背景装饰、批准的求职布局，桌面结构/密度接近，大屏可居中限宽，小屏可收紧侧栏/间距，常用按钮首屏可见、减少嵌套滚动，考虑100/125/150%缩放，手机及尤其窄窗口可独立排列。按有效CSS窗口适配，不根据物理英寸或DPR猜测布局，不使用整体zoom/transform抵消用户缩放。
- frontend/responsive.css在styles.css/career.css之后加载，缓存pm55；统一1680×1080 CSS像素工作区上限、居中、侧栏比例/字号/顶部栏/面板间距。1001px以上保留桌面分栏，761–1000px窄窗内容纵向，760px以下横向导航。较矮窗口收紧菜单和猫咪尺寸；12个原背景装饰不删除。宽屏不再触发旧求职CSS扩大卡片和间距。
- 对话输入固定，消息和任务使用主滚动区；chat.js统一scrollChatToEnd选择实际主滚动容器，避免原log.scrollTop在overflow:visible下失效。主入口及chat模块缓存同步pm55。记忆/导入/设置正文滚动，待办表单/清单分别滚动且桌面保存按钮吸附底部，窄窗外层滚动。Skill/PPT减少内层滚动，Skill保存可保持可见；原ppt-outline-btn移至标题栏并sticky，复用原监听器/禁用状态/素材校验，生成与配图逻辑不变。
- Vue新增assets/styles/responsive.css：编辑器route分配剩余高度，个人信息/照片桌面位置一致，模板grid随容器排列，深挖按iframe实际高度布局，欢迎内容不挤压或覆盖模式按钮。去掉旧窄屏阻断提示；移除条件后必须同时移除原无条件内层template标签，否则浏览器会将内容作为隐藏template元素。简历打印模板/A4尺度不改。类型/构建通过并复制产物frontend/resume。
- build/responsive-layout-report.json：10组尺寸/DPR、11视图共110页面无横向溢出/脚本异常，桌面分栏/主操作位置/12装饰核对，相同1366×768窗口DPR1和2外壳几何一致。1920/2560、1366/1024、1536×864@1.25、1280×720@1.5、911×512@1.5、760/390px；125/150%为有效窗口+DPR模拟，没有实际修改Windows显示设置或实体双显示器验收。
- build/responsive-frame-report.json：6尺寸22项实际可见编辑器/深挖发送按钮/模板滚动/独立窄窗路由通过；responsive-actions-report.json：1366/1280/390px18项长待办保存/修改/完成、记忆表单保存、项目Skill保存及斜杠发现、PPT按钮原校验通过。求职主流程21项与补充5项通过；工具栏/实际PDF/Word/JSON下载/草稿/窄窗布局11项通过。合成账号/模型，真实SQLite/文件/导出，绝对独立PM_DATA_DIR和PM_SKILLS_DIR；不修改用户资料和项目技能。
- build/responsive-chat-scroll-report.json在1920/1366/1280/390px补测8项，合成30条历史及普通对话长回复，主滚动区自动到底且发送可用。resume-output与ai-worker4项通过，Vue类型/构建、主ES模块语法及git diff --check通过；本轮只改前端/文档，没有重复跑后端379项（前一轮结果见§61）。截图在build/responsive-*.png，已目视查看笔记本/缩放待办/PPT/求职/编辑器/深挖/手机设置等页面；这些脚本和合成数据不提交。
- 真实8000只读health200 version1.0.13，首页含responsive.css?v=pm55；未重启真实服务，Ctrl+F5刷新即可。安装包未重新打包，本地提交并推backup main、不推origin。关闭本轮命令行核对的8787隔离服务。

## 63. 前端布局优化 Skill（2026-10-13）

- 用户显式调用skill-creator，要求把上述前端优化过程形成新Skill；已读取系统skill-creator入口及openai.yaml说明，使用初始化器与quick_validate。名称frontend-layout-optimizer，中文显示「前端布局优化」，自动发现沿用默认策略，不另加审批或强制提问流程。
- 可版本管理源码在docs/skills/frontend-layout-optimizer：SKILL.md、agents/openai.yaml、参考图流程/验证说明/项目案例三份references、scripts/check-layout.js与用于固定CommonJS的scripts/package.json，共7文件。通用流程保留用户主题/装饰/功能，区分生图预览和已有批准方案，依据有效窗口统一外壳、断点、滚动及iframe；本项目具体像素值/猫咪/端口/历史测试数仅置于案例，不推广为所有项目的要求。
- 检查脚本接受外部JSON页面/视图/窗口/DPR配置、已有Playwright模块与浏览器路径、可选隔离storageState；输出截图/几何/滚动/主操作位置/iframe/页面异常报告，不自动新增业务资料。根据本项目run_script只接受.py/.js/.ps1，脚本使用.js并通过目录package.json确定CommonJS，不新增npm依赖。真实保存/导出等业务行为由参考说明另行验证，不能以几何脚本代替。
- 本机安装到C:/Users/Win11/.codex/skills/frontend-layout-optimizer与项目.PsnMory/skills/frontend-layout-optimizer，使用backend.skills安装器验证项目包，未覆盖已有技能；源文件与两份安装字节一致。Codex后续会话可用$frontend-layout-optimizer，项目对话输入/可选择。项目共享定义是本次用户创建技能请求范围，既有账号资料与其他技能不改。
- build/frontend-layout-skill-qa.cjs自有临时HTTP夹具：5窗口/DPR×主页面/iframe=10正常页通过，相同窗口DPR1/2外壳几何一致；2窗口×故意溢出/隐藏=4坏页面正确返回非零与失败报告，夹具自行关闭。build/frontend-layout-skill-qa/summary.json记录结果；没有为创建技能改生产UI或重启服务，没有使用真实模型。
- 源码与两处安装的quick_validate通过，Node语法检查、git diff --check及ZIP回读通过。build/frontend-layout-optimizer.zip含完整包且通过backend.skills.unzip逐文件比对，可在管理页导入或复制到其他本机；build/与.PsnMory仍不提交，提交可维护源码和文档并推backup main，不推origin、不更新安装包。

## 64. 前端布局优化 Skill：生图先行与新项目（2026-10-13）

- 用户再次显式调用skill-creator，纠正初版范围：不止上一轮响应式优化，还须包括之前发送截图生图、根据设计稿改前端、所需物件再次生图；新项目没有当前截图也必须先生成页面设计。已重读skill-creator及UI元数据说明，保留调用名frontend-layout-optimizer并重写内容，不另留一个会混淆的旧版技能。
- 核心入口现为需求/参考→实际ChatGPT内置生图→展示选定→图中素材独立生成→按图实现→实际截图对照→多屏/业务验证。生图默认先行，不再写成仅用户要求配图时才用；本任务已有选定生图可继续，后续用户明确跳过时尊重最新指令。先预览再确认的用户要求须等待，已授权自动完成不重复问审批。
- 新增references/new-project.md；visual-design.md扩为生图入口/已有截图与新项目提示词/主页面及关联页/物件生成/按图还原，verification.md增加生图成果与同尺寸截图对照。难以重建的插画/背景/角色再次生图，透明输出检查，实际引用资产存项目；DOM/CSS实现真实文字及操作，不将整张图冒充界面，不固定本案例的猫咪与配色。
- image2.5保留为用户指定的ChatGPT生图能力称呼；按环境内置工具真实schema调用，不凭空添加model参数、不假称工具返回了确切型号，不向用户索要项目生图Key、不给业务文字LLM描述冒充生成图。内置入口不可用时说明能力缺失，依赖部分暂停，替代入口由用户明确选择。此次是重写Skill，没有真的重新生图或改应用界面。
- 来源源码共8文件，既有check-layout.js/package.json未改，原10正常/4坏页面脚本验证仍见§63，不以文档修改重跑全量前端。三份quick_validate、UTF-8 UI元数据及长度、Markdown资源引用、两处安装文件与源码逐字节一致、ZIP导入回读、git diff --check通过。
- build/update-frontend-layout-skill.py先用HEAD源码核对已安装包（换行归一），确认无独立用户改动后，backend.skills.install(replace=True)同步项目包并更新Codex包；两份保持同名，完整ZIP重新生成。只更新该Skill定义，不改其他Skill、账号、业务资料或真实服务；源码及文档提交本地并推backup main，不推origin。

## 65. Windows安装包1.0.14（2026-10-13）

- 用户要求生成对应新PC安装包，已按既有流程完成；仅本机交付，不安装到其原目录，不改现有桌面链接、不停止旧服务，不上传origin/GitHub Release。成品dist/installer/PersonalMemory-Setup-1.0.14.exe，374361585字节（约357MiB），SHA256 B1BB877488E750C3CBA995F5593ABD43F6AAC77418E0F3D13463032220692088，旁有.sha256文件。
- 纳入§49–64最新对话工具/项目Skill、热点与通知批量待办、岗位素材筛选、求职工作台/面试、简历参考布局及全站适配；原打包只复制styles.css会漏career.css/responsive.css，已补白名单及审计逐字节核对。Vue重新类型检查/构建，仅新dist产物入包，主缓存pm55。图标/快捷方式沿用圆角猫与版本化ICO，AppId及用户级安装设置保留。
- backend/version.py集中VERSION=1.0.14，main、launcher健康判断、build.ps1、审计和图标检查使用；write_version.py生成PyInstaller PE资源，Inno通过/DAppVersion传入。最终verify_icons核对嵌入图标及FileVersion或ProductVersion，Inno默认FileVersion为空格、ProductVersion为1.0.14，初次严格只读FileVersion的检查失败后修正并重新验证，通过后才交付；无需更改已正确的程序/安装器载荷。
- 安装版PM_SKILLS_DIR默认APP_HOME/.PsnMory/skills，独立于只读冻结资源，显式环境覆盖保留；源码仍项目目录。构建冒烟隔离PM_APP_HOME、PM_DATA_DIR、PM_SKILLS_DIR及LOCALAPPDATA，finally恢复。用户源码Skill不随安装器打包，可独立导入ZIP；真实.Skill定义和账号不改。
- 新Node执行优先随包tools/node/node.exe；Python冻结sys.executable原本会重新启动应用，新增--run-skill-python/--script-log独立工作进程，通过runpy执行快照、传参及记录日志，保留SystemExit/异常返回码，无GUI/服务启动；Agent原权限/快照/超时/输出限制不变，额外依赖不自动安装。新backend/tests/test_packaged_skill_worker.py三项覆盖中文/类应用参数与同目录导入、非零退出、异常记录及不创建应用目录。
- build/release-tests-1.0.14.log原379项378通过/1Windows符号链接权限跳过；新增3项build/skill-worker-tests-1.0.14.log通过。现测试发现382项（不是重跑全382），Vue两组测试/类型/构建、Node语法/差异检查通过。Windows PowerShell含中文的build.ps1须UTF-8 BOM，编辑后已补回，不以编码错误误判构建依赖失败。
- 真实冻结EXE隔离冒烟通过：登录/账号隔离、七类（含agents）AES与通用ZIP进度/预览/恢复、错误账号拒绝、旧数据迁移源保留、岗位/空白简历关联、对话version3、Skill持久目录及实际Python/Node结果、PPT两页Node生成/LO/Poppler预览/质检。报告build/packaged-smoke-1.0.14.json；资源审计9794文件/1381903692字节，排除用户SQLite/技能/资料/密钥，Python TLS哈希/前端/Vue新产物校对通过。build/icon-audit-1.0.14.json图标与版本通过。
- build/packaged-ui-1.0.14.cjs通过冻结工作进程启动自有无GUI测试HTTP服务（单独绝对数据/Skill路径），Edge1920×1080、1366×768、1280×720@DPR1.5，每组11视图、准确版本真实编辑自动保存、内嵌模板/深挖/编辑路由，实际PDF与Word导出，共41项通过，页面错误0。报告build/packaged-ui-report-1.0.14.json，截图/成品目录写在报告；已目视检查1366简历页。窄屏保存提示可隐藏，测试改核对真实后端值而非要求提示可见；重试夹具采用全新目录，避免同名测试账号409。测试服务已由自有child句柄关闭，不调用真实模型/热点外网。
- 安装编译用时244.593秒；日志build/release-build-1.0.14.log保留初次最后版本判定失败，build/verify-installer-1.0.14.log为修正后的完整成功验证，不隐瞒原失败。源码/安装包版本、README、开发/操作/Agent/布局说明和发布检查更新；历史§中的旧未打包状态保留作记录。源码提交并推backup main，安装器/日志/夹具仍在忽略目录。用户运行升级前备份并退出旧版托盘；没有真实安装/升级或付费模型语义验收。

## 66. ReAct、统一工具与记忆演进交接（2026-10-16）

### 当前交付与代码入口

- 本轮用户要求更新交接并将当前项目同步至指定 GitHub 仓库；沿用 `main`，只推 `origin/main`。同步前已 fetch，远端没有新增提交，本地有三项功能提交：`01b1a8d`（ReAct）、`4d2a6b7`（统一工具及通用能力）、`dea99de`（动态预算与记忆演进）。本轮另提交交接文档，交付时核对远端主分支 SHA 与本地 HEAD 一致。
- `backend/conversation_agent.py` 使用模型原生 tools/function calling；模型按任务执行、读取真实观察、继续或通过 `finish` / `request_input` 停止。完整 assistant/tool 消息按调用 ID 配对并保存，错误作为观察返回。审批后恢复执行，普通查询自动运行；写入、导出、文件修改和代码执行保留审批，`full` 不绕过。自动 `remember_fact` 使用单独的 `memory` 权限和来源校验，不逐条审批。
- `backend/tool_registry.py` 的 ToolSpec 统一名称、描述、参数 Schema、权限等级、执行器及是否可发现；清单生成、参数校验和分发共用注册表，模型通过清单选择。当前可发现38项，内部 `commit_resume` / `generate_ppt` 另行注册但不向模型暴露；能力接口版本6，策略 `react`。
- `backend/general_tools.py` 提供公开网页检索/分段读取、授权目录内文件浏览/搜索/读取与差异预览修改、文档解析、Python/PowerShell执行、日期/工作日计算。公开网页访问检查地址与跳转，文件修改采用审批快照及冲突校验；目录设置按账号保存。代码执行依赖进程权限及审批，不是操作系统沙箱，不能把授权目录设置描述为完整进程隔离。详细契约见 `docs/GENERAL_TOOLS.md`。
- `backend/agent_safety.py` 管理动态预算，设置项 `agent_safety` 默认最大200步/1800秒，可调1–5000步、10–86400秒。模型可提前停止；硬上限或超时暂停并保存检查点。新任务和人工“继续”开启新预算，审批不重置预算，人工等待不计时。主对话没有新增取消按钮；不要恢复历史固定12步策略。

### 记忆行为与维护边界

- 模型自行判断值得长期保留的用户事实，通过 `remember_fact` 主动写入 semantic；程序核对真实任务用户消息或已读取附件的来源 ID 与连续原文引文。助手答复、网页及推测不作为个人事实来源；正文保留引文、来源、置信度和理由，旧聊天兼容入口也核对用户原文。关闭自动语义记忆设置后不自动写入。
- `backend/memory/knowledge.py` 按账号串行化更新；同主题/类别的信息聚合并保留历史，冲突双方保留为待核对，不静默覆盖。置信度属于模型/用户标注，不能表述为经统计校准的概率。事实键区分对象，避免把不同人物的信息合并。
- 人工整理每批最多120条，模型只提建议；用户先查看原文与合并预览，再选择组并确认。执行前校验快照指纹，过期拒绝；一次原子写 JSONL，完整保留原文/来源/附件/历史，旧条目通过 `merged_into` 留档并解析旧 ID。整理中间方案按账号存于 `memory-plans`，不进入既有备份；最终记忆照常备份。
- `backend/api/knowledge.py` 提供图谱、整理预览和确认接口，`backend/api/memory.py` 提供来源/置信度/冲突核对及历史。编辑先准备副本，提交前校验，取消不遗留仅在内存中变化的条目；已有版本时间不匹配返回冲突，刷新后重试。
- 图谱从记忆、主题、标签、实体、实际来源和冲突派生，未引入图数据库；`frontend/components/memory-graph.js` 支持选中节点聚焦、缩放/平移及详情。整理界面为 `memory-organize.js`，来源编辑为 `memory-provenance.js`，样式在 `frontend/memory.css`，保留原有列表和手动编辑。共享来源连线不等于已经证实新的事实关系。

### 验证证据、运行与后续接手

- 上轮使用独立绝对 `PM_DATA_DIR` / `PM_SKILLS_DIR` 执行 `python -m unittest discover -s backend/tests -q`：428项，426通过、2项Windows链接权限相关跳过；日志 `build/memory-release-tests.log`。最后来源与图谱调整后22项记忆专项通过，日志 `build/memory-final-source-tests.log`。本轮文档同步核对了日志，未把旧测试表述为重新执行。
- 隔离端口8784使用合成模型响应完成浏览器流程与7项数据断言：自动记忆、来源/置信度编辑、合并预览及确认、图谱聚焦、预算设置、达到步数暂停和人工继续。实际检查1440/1280/390px截图及页面错误；相关截图为 `build/memory-graph-focused-desktop-final.png`、`build/memory-graph-laptop.png`、`build/memory-graph-mobile.png`、`build/memory-merge-preview.png`。隔离测试服务与浏览器已关闭。
- JS语法及差异检查已通过；上述日志、夹具、截图在忽略的 `build/`，仅本机证据，不随源码同步。可复现单元测试保留在 `backend/tests/test_react_loop.py`、`test_general_tools.py`、`test_memory_evolution.py` 及原有测试中。新机器运行前先安装依赖，测试必须隔离数据和 Skill 路径。
- 上轮已核对并启动源码8000服务，加载能力版本6及新版静态文件 `memory1`，没有向真实账号写入测试记忆，也没有更改模型设置。本轮只更新文档和 Git，同步不需要重启；接手时重新核对服务与数据目录，进程号不作为持久启动配置。
- 真实模型的规划、任务完成判断和“值得记”语义质量未做付费端到端验收，取决于用户配置模型；自动化验证使用合成响应。Windows安装器仍为§65旧产物，源码本轮未重新打包；后续如要求安装最新功能，应先重新构建和冻结冒烟。
- 完整功能说明见 `docs/CONVERSATION_AGENT.md`、`docs/GENERAL_TOOLS.md`、`docs/MEMORY_EVOLUTION.md`；Git同步见 `docs/GITHUB.md`。真实用户资料、配置密钥、依赖与构建产物继续由忽略规则排除，GitHub同步不代替应用内数据备份。
