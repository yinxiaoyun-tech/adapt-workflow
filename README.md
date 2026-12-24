# adapt-workflow：Skill 初始化与使用指南

本仓库提供 `ascend-pr-adaptation` Skill：接收 vLLM 或 SGLang 的上游 PR，逐项评估其对 vLLM-Ascend 的适用性；对确认的 Ascend 独立缺口完成实现、验证，并以草稿（Draft）PR 交接。

本文只说明**如何安装、初始化 Skill**，以及**如何把任务交给 Agent**。完整工作流、验证手册和模板统一维护在 Skill 的 [references 目录](.agents/skills/ascend-pr-adaptation/references/) 中，入口是 [SKILL.md](.agents/skills/ascend-pr-adaptation/SKILL.md)。

## 1. 准备条件

| 项目 | 何时需要 | 说明 |
| --- | --- | --- |
| Agent 宿主 | 必需 | 能读取 `SKILL.md` 的 Agent 宿主，例如从工作区根目录启动的 Codex。 |
| Git 与访问 GitHub 的网络 | 必需 | 拉取本仓库；任务中 Agent 还会按需拉取上游源码。 |
| Python 3.9+ | 可选 | 仅在完整仓库中运行随仓库的文档引用检查脚本时需要，脚本只使用标准库。 |
| 机器配置 | 需要远端操作时 | SSH、远端验证、推送等依赖本机环境的操作需要；只做本地评估或查重时可以跳过，见 [2.4](#24-按需建立本机机器配置)。 |
| GitHub 认证 | 需要推送或创建 PR 时 | 在机器配置中登记已有认证的引用；Agent 会查询并复用或创建个人 fork。 |
| NPU 与远端运行环境 | 需要实机验证时 | 由 Agent 按目标分支和环境指南准备；暂时没有时，可先完成静态评估并列出待补证据。 |

## 2. 初始化

### 2.1 方式一：完整克隆仓库（推荐）

```bash
git clone https://github.com/yinxiaoyun-tech/adapt-workflow.git
cd adapt-workflow
```

克隆后的仓库根目录就是工作区根目录。后续的 `src/`、`config/` 和 `.agents/runs/` 等运行路径都相对于它解析。仓库已自带完整的 Skill 目录，并额外带有文档引用检查脚本，适合直接开始使用。

### 2.2 方式二：安装到已有工作区

需要把 Skill 放进已有工作区时，复制**完整的** `ascend-pr-adaptation` 目录，而不是只复制 `SKILL.md`：

```bash
# 取回仓库，可放在任意临时目录
git clone --depth 1 https://github.com/yinxiaoyun-tech/adapt-workflow.git /tmp/adapt-workflow

# 安装到目标工作区的同名路径
mkdir -p /path/to/workspace/.agents/skills
cp -R /tmp/adapt-workflow/.agents/skills/ascend-pr-adaptation \
      /path/to/workspace/.agents/skills/
```

Windows PowerShell 可使用 `Copy-Item -Recurse` 完成同样的复制。安装后应存在：

```text
<工作区>/.agents/skills/ascend-pr-adaptation/SKILL.md
<工作区>/.agents/skills/ascend-pr-adaptation/references/
```

`references/` 中是 Skill 依赖的工作流、验证手册和模板，必须与 `SKILL.md` 一起保留。若目标位置已有同名技能，先核对版本和本地改动，再决定是否更新。只安装技能目录时不含仓库根目录的检查脚本，不影响使用。

### 2.3 让 Agent 加载 Skill

从包含 `.agents/skills/ascend-pr-adaptation/` 的工作区根目录启动 Agent，在指令中使用 `$ascend-pr-adaptation` 并提供任务输入。Agent 会先读取 `SKILL.md`，再按其中的表格加载本次需要的 `references/` 文档，不需要你手工粘贴全部内容。

若宿主没有自动发现 `.agents/skills`，直接在指令中给出入口文件路径：

```text
请读取 .agents/skills/ascend-pr-adaptation/SKILL.md，并按其引用文档执行下面的任务。
```

### 2.4 （按需）建立本机机器配置

只在需要 SSH、远端验证或推送等依赖本机环境的操作时配置。只做本地文档、查重或静态评估可以跳过；没有可用配置时，Agent 会先推进不依赖机器配置的工作。

1. 从 [配置模板](.agents/skills/ascend-pr-adaptation/references/config/global.example.md) 建立配置。同一工作区只使用一台机器时保存为 `config/global.md`：

   ```bash
   mkdir -p config
   cp .agents/skills/ascend-pr-adaptation/references/config/global.example.md config/global.md
   ```

   多机时按本机名或自选配置名保存为 `config/machines/<配置名>.md`。

2. 按实际环境填写本机名、本地代码路径、SSH 目标与连接通道、登录方式、远端可编辑目录、权重目录、容器前缀、设备使用条件、GitHub API 认证等字段。路径可相对于项目根目录，也可使用绝对路径。凭据只填写本机安全存储或凭证管理器的**引用**，不要把密码、令牌等明文写进配置。模板中未填写的项由 Agent 在运行前核实。

3. Agent 按以下顺序选择配置，选定后不混用其他机器的字段：

   1. 用户明确指定配置名，或设置了环境变量 `ADAPT_WORKFLOW_PROFILE`：读取 `config/machines/<配置名>.md`。配置名只允许字母、数字、短横线和下划线。
   2. 否则按本机名查找 `config/machines/<本机名>.md`。Windows 取 `$env:COMPUTERNAME`，其他系统取 `hostname -s`。
   3. 没有同名文件时读取 `config/global.md`。

   显式指定的配置不存在时不会回退到别的主机。例如：

   ```bash
   export ADAPT_WORKFLOW_PROFILE=lab-a
   ```

   PowerShell 使用 `$env:ADAPT_WORKFLOW_PROFILE = 'lab-a'`。`config/global.md` 和 `config/machines/` 已被 `.gitignore` 忽略，应只保留在本机。

### 2.5 （可选）检查技能文档引用

在完整仓库根目录执行：

```bash
python scripts/package_adaptation_skill.py --check
```

通过时输出 `Skill 文档引用检查通过`。该脚本检查 Skill 内 Markdown 的相对链接是否都指向 Skill 目录内存在的文件。修改 `references/` 下的文档后也应重新运行。只安装技能目录的方案没有这个脚本，确认 `SKILL.md` 与 `references/` 均存在即可。

### 2.6 任务开始时 Agent 自动完成的初始化

克隆或安装完成后，不需要你预先克隆推理框架仓库或安装其他技能，Agent 会在任务开始时按需完成以下工作：

| 项目 | Agent 的动作 | 位置 |
| --- | --- | --- |
| 工作流与模板 | 读取 `SKILL.md` 并加载对应阶段的说明、手册和模板 | `.agents/skills/ascend-pr-adaptation/references/` |
| 源码 | 下载、更新并核验 vLLM-Ascend 开发基线及配套 vLLM；保留已有分支和未提交修改 | `src/vllm-ascend/`、`src/vllm/` |
| 额外的项目 Skill | 需要 MindIE-Agent 等技能时安装到项目内，并记录来源和完整提交号；不安装到用户全局目录 | `.agents/skills/`、`.agents/mindie-source.json` |
| 机器配置 | 按 [2.4](#24-按需建立本机机器配置) 选择配置；只准备任务需要的环境 | `config/` |
| 任务单 | 新任务从模板创建任务单；同一上游 PR 再次处理时复用原任务单 | `.agents/runs/<任务标识>/task.md` |

初始化完成后的典型目录：

```text
<工作区>/
├── .agents/
│   ├── skills/
│   │   ├── ascend-pr-adaptation/      # Skill 本体，随仓库提供
│   │   └── <其他项目技能>/             # 按需，由 Agent 安装
│   ├── runs/<任务标识>/task.md         # 按需，任务开始时创建
│   └── mindie-source.json             # 按需，记录 MindIE-Agent 来源
├── config/                            # 按需，仅本机
│   ├── global.md
│   └── machines/<配置名>.md
└── src/                               # 按需，由 Agent 准备
    ├── vllm-ascend/
    └── vllm/
```

`src/`、`.agents/runs/`、`config/global.md` 和 `config/machines/` 都属于本地运行数据，已被 `.gitignore` 忽略。

## 3. 如何使用

### 3.1 最小调用示例

替换上游 PR 信息后，把下面的内容交给已加载技能的 Agent：

```text
请使用 $ascend-pr-adaptation。先读技能内的 references/AGENTS.md 加载配置并准备环境，再按 references/README.md 执行适配，用 references/templates/task.md 维护任务记录。
上游 PR 信息：https://github.com/vllm-project/vllm/pull/12345
可选覆盖项：只做静态评估，不申请 NPU；目标分支 main。
```

最少只需要提供上游 PR 链接或编号、雷达条目或适配 Issue 内容。可选覆盖项不写时按技能默认流程执行。完整的启动指令模板见 [工作流文档的「给 Codex 的启动指令」](.agents/skills/ascend-pr-adaptation/references/README.md#给-codex-的启动指令)。

### 3.2 可以交给 Agent 的输入

| 你想做什么 | 指令中可以提供 |
| --- | --- |
| 评估或适配一条上游 PR | vLLM 或 SGLang 的上游 PR 链接、`owner/repo#编号`，或完整 PR 信息 |
| 从雷达或适配 Issue 开始 | 雷达条目或 Issue 内容；Agent 会用 `owner/repo#编号` 查重并复用已有任务 |
| 续接已有任务 | 「继续处理 `<owner/repo#编号>` 的适配任务」；同一上游 PR 复用原任务单 |
| 一次处理多条 PR | 列出多条 PR 或条目并说明「按批次处理」，每条任务仍有独立任务单和结论 |
| 限定交付范围或资源 | 目标分支、只评估不开发、仅用社区 CI、不申请 NPU、设备或测试输入限制等 |
| 将草稿转为可评审 | 明确指定 PR，例如「把 `vllm-project/vllm-ascend#<PR编号>` 从草稿转为可评审」 |

本次任务明确指定的目标分支、资源范围和交付要求优先于默认流程。

### 3.3 Agent 如何推进

Agent 以**行为**为单位评估和验收，不会直接把上游 PR 原样移植或一律开工。每项行为会给出结论和依据，处置可以是「已覆盖、关联已有工作、共享框架处理、当前不适用、待判定、Ascend 开发」。确认存在 Ascend 独立缺口后才会进入实现和验证。

| 阶段 | 主要工作 | 典型产出 |
| --- | --- | --- |
| 评估与分流 | 查重；固定 Ascend 开发基线和配套 vLLM SHA；核对上游改动影响的行为、目标调用链和平台条件 | 逐行为结论、依据和复查条件；没有独立改动时直接交付评估结论 |
| 制定方案 | 先用固定源码、已有测试或最小实验验证会改变开发决定的假设；确定必需用例、判据和资源 | 任务单中的验收计划 |
| 开发与自测 | 实现改动、补充回归用例，完成格式、静态检查和本地测试 | 可复现的代码与自测结果 |
| 验证与草稿 PR | 按需做无卡预检、实机验证或社区 CI；首次创建 PR 即设为 Draft | Draft PR 链接、最新 HEAD、验证摘要和剩余事项 |
| 评审与交付 | 收到用户针对该 PR 的明确指令后才转为可评审；处理评审和复测 | 可合入的 PR 与交付记录 |

阶段判据、验证选择和社区交付规则以 [适配工作流](.agents/skills/ascend-pr-adaptation/references/README.md) 为准；验证执行细节见 [验证执行手册](.agents/skills/ascend-pr-adaptation/references/validation.md)。

### 3.4 查看任务进展

- 每条任务在 `.agents/runs/<任务标识>/task.md` 保有一份[任务单](.agents/skills/ascend-pr-adaptation/references/templates/task.md)。Agent 每轮原位更新顶部「当前进展」，执行、验证和评审历史按时间追加，证据保存在任务目录下的运行编号目录中。
- 打开任务单顶部即可看到当前阶段、行为处置、验收与缺口、社区状态和下一步。再次处理同一上游 PR 时沿用原任务单，不会另起一份。
- 多条任务按[批次手册](.agents/skills/ascend-pr-adaptation/references/batch.md)管理：在 `.agents/runs/<批次标识>/tasks.txt` 中逐行写既有任务的目录名，由 Agent 维护 `summary.md` 汇总每条任务的进展。批次目录与各任务目录同级，不能把目录下所有历史任务自动并入当前批次。
- 任务单、原始日志和配置都是本机内部记录，不要提交到公开仓库；对外只提供脱敏证据。

### 3.5 后续指令：将草稿转为可评审

每个适配 PR 首次创建时必须是 **Draft**，即使本地验证全部通过、或者已经补齐实机与 CI 证据，也保持 Draft 交接。只有用户针对具体 PR 下达明确后续指令后，Agent 才会复核并执行 **Ready for review**：

```text
请把 vllm-project/vllm-ascend#12345 从草稿转为可评审；先按技能复核原 PR 的最新 HEAD 和必需验收证据。
```

Agent 会回读原 PR 的草稿状态、目标分支和最新 HEAD，核对必需验收证据与正文：材料齐全时在原 PR 上转为可评审、回读确认并记录指令、时间和对应 HEAD；仍有必需缺口时保留草稿并列明待补项。批量指令只适用于其中明确指定的 PR。实际合入与组织闭环另行跟踪。

### 3.6 （按需）远端验证与 MindIE-Agent

需要检索 MindIE 知识、盘点或准备远端环境、同步与构建源码、在 NPU 上验证或做性能诊断时，Agent 会根据改动影响选用 MindIE-Agent 或等效工具；普通任务不需要预先安装。使用时 Agent 会分别核对项目 Skill、控制端 CLI 或 MCP、目标运行环境，缺少的按安装指南准备，并把技能来源记录在本机。只在本地做文档、查重或静态评估时不会触发远端操作。详见 [MindIE-Agent 操作手册](.agents/skills/ascend-pr-adaptation/references/mindie-runbook.md)。

## 4. 关键约定

- **草稿先行**：适配 PR 首次创建必须为 Draft；验证完成后仍以 Draft 交接。转为可评审需要用户针对具体 PR 的明确指令；PR 可合入、实际合入与组织闭环分别跟踪，不会自动完成。
- **按行为验收**：验证范围由上游变更影响的行为决定，不预设具体 PR、模型、镜像或数据集。缺少必需证据时标记为待运行或待补，不能以草稿 PR 或未执行的用例代替。
- **授权与脱敏**：推送、评论、触发社区 CI 和组织回写都在用户授权范围内执行。机器配置、凭据和原始日志留在本机；公开 PR 只使用脱敏后的证据。
- **配置不混用**：本次任务明确指定的目标分支、资源范围和交付要求优先；不得把未指定的机器当作故障切换目标。

## 5. 常见问题

**输入 `$ascend-pr-adaptation` 后 Agent 没有按技能执行？**

确认工作区根目录下存在 `.agents/skills/ascend-pr-adaptation/SKILL.md`，并且是从该根目录启动 Agent。若宿主不自动发现 `.agents/skills`，在指令中直接写 `请读取 .agents/skills/ascend-pr-adaptation/SKILL.md 并按其执行`。

**还需要自己克隆 vllm、vllm-ascend 或安装 MindIE-Agent 吗？**

不需要预先准备。Agent 负责在 `src/` 准备配对的 `vllm-ascend` 和 `vllm`，并按需安装项目内技能；需要推送或远端验证时才会用到机器配置，目标运行环境只在需要实机验证时准备。

**没有机器配置可以开始吗？**

可以。本地文档、查重、静态评估不依赖机器配置；需要远端操作时会先核对或补齐配置。显式指定的配置名不存在时不会回退到其他主机。

**为什么 `scripts/package_adaptation_skill.py` 找不到？**

该检查脚本只存在于完整仓库中，不在 Skill 目录内。只安装 `.agents/skills/ascend-pr-adaptation/` 时不包含它，不影响 Skill 的使用。

## 6. 文档索引

| 想了解 | 阅读 |
| --- | --- |
| Skill 入口与按阶段读取的随包资源 | [SKILL.md](.agents/skills/ascend-pr-adaptation/SKILL.md) |
| 操作约定、机器配置选择、源码准备和 GitHub 约定 | [references/AGENTS.md](.agents/skills/ascend-pr-adaptation/references/AGENTS.md) |
| 完整工作流与各阶段完成条件 | [references/README.md](.agents/skills/ascend-pr-adaptation/references/README.md) |
| 任务单格式与记录要求 | [references/templates/task.md](.agents/skills/ascend-pr-adaptation/references/templates/task.md) |
| 本机机器配置模板 | [references/config/global.example.md](.agents/skills/ascend-pr-adaptation/references/config/global.example.md) |
| 验证执行、失败归因与复测 | [references/validation.md](.agents/skills/ascend-pr-adaptation/references/validation.md) |
| MindIE-Agent 调用与远端验证 | [references/mindie-runbook.md](.agents/skills/ascend-pr-adaptation/references/mindie-runbook.md) |
| 多任务批次与汇总 | [references/batch.md](.agents/skills/ascend-pr-adaptation/references/batch.md) |

工作流文档和模板只在 Skill 的 `references/` 中维护；本文件只负责初始化与使用入门。修改 Skill 文档后，从完整仓库根目录运行 `python scripts/package_adaptation_skill.py --check` 检查引用。
