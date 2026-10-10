# 私有GitHub仓库与源码维护

仓库：[123dulu123/personal-memory-assitant](https://github.com/123dulu123/personal-memory-assitant)。2026-10-10用户明确授权上传；通过已认证的GitHub API检查，`private=true`、`visibility=private`，账号具有推送权限，目标仓库初始为空，默认分支为`main`。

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
git push origin main
git push backup main
```

原开发分支`master`仅用于本地历史查阅；不要向GitHub推送`master`，也不要执行`git push --all`或`git push --mirror`。`.gitignore`不清除已跟踪文件，也不代替提交前审查。自定义`PM_DATA_DIR`应放在仓库外，避免把新的运行资料目录误加入源码。

仓库私有属性由GitHub仓库设置控制，与本地Git配置无关；修改可见性或邀请协作者前应按所有者指令处理。模型密钥通过软件设置填写，不粘贴到代码、说明文件、issue或提交信息。

历史`packaging/prepare_github.ps1`是部分审核包导出器，遗漏完整Vue/PPT工具链，不能替代本仓库或数据备份。构建安装包仍按[开发与打包说明](DEVELOPMENT.md)执行，个人数据备份仍通过应用完成。
