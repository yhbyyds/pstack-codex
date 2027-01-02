# PStack for Codex

[English](README.md) · [中文安装指南](installer/README.md) · [构建与测试](docs/BUILD.md) · [隐私与安全](SECURITY.md)

面向 Windows 的 Codex 工作流工具包。基于 [Lauren Tan 的 pstack](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack) 独立适配，非官方产品。它不替换模型，而是帮助 Codex 判断什么时候直接回答、什么时候选用专业技能、什么时候让多个代理分工。

**Windows x64** · **MIT 许可** · **62 个技能入口** · **22 个工作流** · **3 条本地命令钩子**

## 在实际开发中有什么用？

例如，你说：“昨天修完导出功能，月报金额对不上了。帮我复现、修复，再核对合计。”

Codex 可以先检查当前项目规则与已有经验，复现错误，再修代码、运行获准的测试。需要时可交给独立代理复核。收尾时，系统会检查是否遗漏了可复用的经验。简单问答则不必跑完整流程。

| 能力 | 实际作用 |
| --- | --- |
| [任务分流](installer/rules.md) | 按目标和复杂度选择开发、排错、重构、性能分析等流程 |
| [技能发现](hooks/skills_watch.py) | 扫描目标电脑支持的技能目录，最多推荐三个候选，不自动安装第三方技能 |
| [Swarm](skills/pstack-codex/swarm/SKILL.md) | 把可拆分的工作交给多个代理 |
| [Arena](skills/pstack-codex/arena/SKILL.md) | 对同一目标尝试多种方案，再按约定标准比较 |
| [Interrogate](skills/pstack-codex/interrogate/SKILL.md) | 独立查找回归和遗漏，用可复现的结果判断 |
| [项目经验](skills/pstack-project/references/memory.md) | 在允许时保存简短的项目经验，跨对话按需召回 |
| [项目验收](skills/pstack-project/references/verification.md) | 制定检查计划，运行指定的可信 Python 或 Node 测试 |

## 自动集成

搭配 [pstack-evolution 0.2.0-beta.1](https://github.com/yhbyyds/pstack-evolution/releases/tag/v0.2.0-beta.1)，先装任意一个均可。两边通过同一入口查询项目笔记、保存已验证经验、提出跨项目共享候选和反馈。集成后共用 PStack 的三条钩子。技能检查附带经验检索，Stop 在部分 Python 和 .NET 测试修复后可自动提炼。两套代码都需要核对。

已装旧版请退出 Codex，分别运行新包的 Upgrade.cmd。两个组件都升级后自动集成。操作完成后检查 /hooks 并完全重启 Codex。需要撤销时按操作相反顺序使用对应包的 Rollback.cmd。卸载 Evolution 后恢复基础笔记，卸载 PStack 后恢复 Evolution 的两条钩子。

## 安装

1. 在 GitHub 的 [Releases](https://github.com/yhbyyds/pstack-codex/releases/tag/v1.1.0) 下载 Windows x64 安装 ZIP 和同名校验文件。不要下载自动生成的 Source code 当作安装包。
2. 校验文件，退出 Codex，将压缩包完整解压到本地短路径。
3. 双击 **Install.cmd**。重开 Codex CLI，用 **/hooks** 核对并信任三条本地命令，再新开对话。

离线包内含 Python、PyYAML 和 Node.js，不需要管理员权限，不改系统 PATH 或 config.toml。不导入其他人的账号、信任记录、项目经验或专业技能。保留同版安装包，后续可用 **Check.cmd** 检查，或用 **Uninstall.cmd** 卸载。若尚无预编译包，可[从源码构建](docs/BUILD.md)。

## 自动化的边界

提交消息时，两个钩子检查项目规则变化和技能清单；结束时，第三个钩子在证据符合条件时提醒复核是否漏记。记忆是本地明文，不是每轮自动保存聊天。模型是否调用某个技能或代理取决于当前任务、权限、配置与宿主支持。同步钩子有耗时，多代理和额外复核可能增加 Token 消耗。安装前已打开的对话可能需要重新打开。

[数据与权限说明](SECURITY.md) · [更新记录](CHANGELOG.md) · [MIT 许可](LICENSE) · [原作者与依赖声明](THIRD_PARTY_NOTICES.md)
