# pstack-codex 1.1.0｜Windows x64 离线安装与备份

这是基于 pstack 的独立 Windows 适配包。非 OpenAI、Cursor 或原作者官方发行。**不迁移原电脑的账号、对话或记忆。**

## 使用

1. 在 Windows 10/11 x64 上先安装可用的 Codex。退出 Codex 桌面端和 CLI，将压缩包完整解压到短的本地路径，例如 C:\Tools\PStack。不要放在 CODEX_HOME、项目目录、网络盘或同步盘内。不要直接在压缩包里运行。
2. 用目标用户双击 **Install.cmd**。不需要管理员权限、不连接网络、不改 PATH。安装到当前用户的 CODEX_HOME；未设置时为 %USERPROFILE%\.codex。运行后请检查显示的目标目录和成功信息。
3. 重新打开 Codex，使用 Codex CLI 的 **/hooks** 核对并信任本包的三个命令，之后开一个新对话。钩子信任由目标用户决定，不会移植或自动批准。如果组织策略禁止本地钩子，或版本不支持这些事件，不会强行开启。已打开的对话未必会立即刷新规则。
4. 双击 **Check.cmd** 验证文件、分流规则及钩子注册。它不验证用户信任状态或模型是否调用了技能。可在新对话请 Codex 列出 pstack-codex 和 pstack-project 的可用情况。多代理是否实际可用取决于宿主、额度和配置。
5. 保留同版压缩包。卸载时退出 Codex，双击 **Uninstall.cmd**。只移出本包登记的文件，保留用户的经验、数据库、其他技能、其他规则和钩子。若之后手动改过本包管理的内容，将停止并提示核查。用户自行批准的信任记录由自己在 Codex 中管理。

## 升级与回滚

- 已有官方 1.0.1 或 1.0.2 离线安装时，退出 Codex 后在新版目录双击 Upgrade.cmd。安装器核对旧版清单、规则和文件后再写入。若本地改过受管文件，请先保留副本并核对差异。
- 新版 pstack-evolution 和本包同时存在时，安装器会合并为 pstack-codex 的三条命令。移除本包时自动恢复新版 pstack-evolution 的两条独立命令。旧版 pstack-evolution 沿用自己的两条命令，升级双方后再核对。
- 双击 Rollback.cmd 可恢复本工具最近一次操作，或恢复异常中断的安装。两个工具先后变更时，请按相反顺序回滚。若检测到外部改动，先核对冲突。
- 每次更换组件后请完全重启 Codex，再用 /hooks 检查和授权当前命令。已有对话在重新加载前可能沿用旧配置。

## 安装内容

- 61 个 pstack-codex 技能入口、pstack-project、22 个工作流、Swarm / Arena / Interrogate、两种代理角色 pstack_worker 与 pstack_comment_reviewer。
- 自动分流和项目约束、动态技能发现、项目经验与验收脚本。只附通用路由提示，其他专业技能以目标电脑实际装有的清单为准。本机专用业务别名、个人偏好和项目内容不会携带过去。
- UserPromptSubmit：agents_watch.py（4 秒）与 skills_watch.py（6 秒）；Stop：memory_watch.py（5 秒）。使用安装目录内独立的 Python，并带 -I -S -B -X utf8。检查变化、提示检查可用技能、在有证据时提醒复核漏记；不是每轮都强制写记忆。运行后在新机器本地产生索引、去重和项目经验数据。
- 内置 CPython 3.14.11、PyYAML 6.0.5、Node.js 22.23.5，仅供本包使用。Git、gh、TLC、Lean 及各专业项目的特定开发工具不包含在内，仅在具体工作流需要时另行准备。来源与授权见 VENDOR.txt 及对应组件许可证。

## 安全与兼容

安装器只合并 AGENTS.md、hooks.json 中的专属内容，不导入或重写 config.toml，不下载文件、不启动服务，不包含认证令牌、信任配置、会话、项目、缓存或数据库。新增命令用 Windows PowerShell 调用语法，默认宿主需支持 Windows PowerShell。路径中的空格与中文可用。若出现冲突，优先保护已有安装，本包不会强制覆盖旧版。不要为安装而删除现有用户目录。

本机已有规则及钩子的备份保存在目标目录 backups 下的 pstack-win-1-时间-随机数 目录中，属于目标用户本人，请勿将该备份目录转发。卸载时移出的文件也保存在同类备份目录。安装时若异常中断，请先检查备份，不要手动覆盖其他配置。脚本和 ZIP 未做开发者代码签名；仅使用可信来源的原包，分发时可另外核对 SHA-256。

官方钩子说明：https://learn.chatgpt.com/docs/hooks

