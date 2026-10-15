# 私有GitHub仓库与源码维护

仓库：[123dulu123/personal-memory-assitant](https://github.com/123dulu123/personal-memory-assitant)。2026-10-10用户明确授权上传；通过已认证的GitHub API检查，`private=true`、`visibility=private`，账号具有推送权限，目标仓库初始为空，默认分支为`main`。

## 2026-10-16 当前同步交接

用户本次明确要求更新交接并将当前项目提交到上述仓库。工作目录为 `D:\codex work\personal-memory-assitant`，开发分支为 `main`，当前只配置 `origin`；历史 `backup` 远端已不在当前配置中。同步前 fetch 确认远端无新增提交，将三项本地功能提交及本轮文档提交一并同步到 `origin/main`：

- `01b1a8d`：主对话自动 ReAct、原生工具调用及审批检查点。
- `4d2a6b7`：统一工具注册接口与通用工具。
- `dea99de`：动态执行预算、来源校验的自动语义记忆、合并与图谱。

最新实现及验证范围见 [HANDOFF.md §66](../HANDOFF.md#66-react统一工具与记忆演进交接2026-10-16) 和 [记忆演进说明](MEMORY_EVOLUTION.md)。此前全量测试428项，426通过/2项Windows权限跳过，最新记忆专项22项通过；本轮仅更新文档和同步源码，不把历史测试记为重新执行。源码应用版本仍为1.0.14，但本机2026-10-13生成的安装包未包含上述三项功能；安装包需另行重新构建。

每次同步后用 `git ls-remote origin refs/heads/main` 与本地 `git rev-parse HEAD` 核对，并确认工作区干净、分支无领先/落后。开头的仓库可见性是2026-10-10的历史核验，不代表本轮重新检查了GitHub设置。

## 上传范围

上传完整的当前受版本管理项目：`backend/`全部业务代码和测试、`frontend/`主界面与素材、`resume-app/`Vue/TypeScript源码和锁文件、`backend/pptgen/assets/`Node渲染源码及锁文件、`packaging/`构建/图标/校验脚本、项目说明及`docs/`交接资料。宣传片的已跟踪源码与设计素材也保留；忽略规则中的媒体成品不上传。

真实运行资料仍留在本机：`backend/data/`只提交空目录占位`.gitkeep`；账号表、登录状态、各账号记忆/简历/PPT/附件/配置、加密备份均不上传。`build/`、`dist/`、`tools/`、虚拟环境、`node_modules/`及编译前端也不上传。安装包超过常规Git文件大小限制且可重建，继续保留本机。本次不创建Release或发布安装包。

上传前核对全部47个原开发提交的文件与文本对象，没有跟踪真实数据目录、私钥、已配置的模型密钥；但旧简历样例的历史版本含个人联系方式，且历史提交含媒体成品。因此GitHub采用当前源码树的独立初始快照，原历史留在本地`master`及裸备份仓库。该操作不删除原历史或个人数据。

## 在新设备运行

```powershell
git clone https://github.com/123dulu123/personal-memory-assitant.git
cd personal-memory-assitant
```

私有仓库要求登录具有读取权限的GitHub账号。按[操作与运行手册](OPERATIONS.md)创建Python环境、安装后端依赖、安装并构建Vue子应用以及Node PPT渲染依赖，然后启动后端。运行时先注册本机账号，再配置模型；源码仓库不携带已有账号和用户数据。已有数据请在旧设备导出加密备份，在新设备注册相同用户名/密码后按应用恢复流程导入。

## 后续提交与同步

当前工作分支为`main`，仅该分支跟踪GitHub远端：

```powershell
git status --short
git diff --check
git add <本次修改的源码或文档路径>
git diff --cached --stat
git commit -m "描述本次修改"
git fetch origin main
git log --left-right --oneline HEAD...origin/main
git push origin main
git rev-parse HEAD
git ls-remote origin refs/heads/main
git status --short --branch
```

推送前若发现远端有新提交，先审查并安全整合，不强制覆盖。历史 `backup` 仅在重新配置且核对目标后按实际授权使用，不是当前提交的必需步骤。

原开发分支`master`仅用于本地历史查阅；不要向GitHub推送`master`，也不要执行`git push --all`或`git push --mirror`。`.gitignore`不清除已跟踪文件，也不代替提交前审查。自定义`PM_DATA_DIR`应放在仓库外，避免把新的运行资料目录误加入源码。

仓库私有属性由GitHub仓库设置控制，与本地Git配置无关；修改可见性或邀请协作者前应按所有者指令处理。模型密钥通过软件设置填写，不粘贴到代码、说明文件、issue或提交信息。

历史`packaging/prepare_github.ps1`是部分审核包导出器，遗漏完整Vue/PPT工具链，不能替代本仓库或数据备份。构建安装包仍按[开发与打包说明](DEVELOPMENT.md)执行，个人数据备份仍通过应用完成。
