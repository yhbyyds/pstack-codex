---
name: poteto-help
description: Explain pstack-codex workflows, choose a skill and draft a prompt without starting work.
---

# 使用 pstack
确认对方想做什么、什么现象算完成、有哪些限制。只解释与问题有关的部分，再给一条可以直接发给 Codex 的提示，不替用户执行示例。没有必要先配置。主入口 $pstack-codex 或 $poteto-mode，随后是目标、验收条件、希望看到的证据、约束。参见 [剧本选择](../poteto-mode/references/routes.md)、[技能目录](references/catalog.md)、[专业技能](../poteto-mode/references/domains.md) 和 [设置](../setup-pstack/SKILL.md)。
- $poteto-mode 修复重复导入产生两条记录的问题。用同一输入演示失败和修复后的结果，不提交。
- $interrogate 只审查这次 diff。保留能复跑的失败案例，不改业务代码。
- $arena 对比两种列表虚拟化方案，同一数据集测帧耗时，保留最小可行方案。
- $swarm 分别检查三个互不依赖的模块，只给一个覆盖矩阵。
- $poteto-mode 对照基准图逐状态检查 150% DPI 的 AutoCAD 面板，只报告可重现的偏差。
- $show-me-your-work 记录多轮试验的公开决定与证据，恢复时再用 $poteto-mode 继续上次任务。
项目验收可用 $create-verification-skill；不确定方法时用 $figure-it-out。需 GitHub、形式验证器或外部服务的分支按实际权限和依赖执行。缺项明确标为未验证。
