# vLLM-Ascend 适配项目操作约定

本项目接收 vLLM 或 SGLang 的上游 PR，交付经过社区验证的 vLLM-Ascend PR。以下路径均相对本文件所在的项目根目录。只做文档或配置工作时，按任务范围操作，无需启动远程验证或创建 fork。

## 开始任务

1. 先按下节选定一份全局配置，再读 [工作流](README.md)。使用 [任务单](templates/task.md) 记录基线、改动和证据，内部记录放在 `.agent/runs/<任务标识>/`。同一上游 PR 继续使用已有记录。
2. Agent 自行准备缺少的仓库和 Skill。已有配置或能从环境查到的信息直接使用。执行代码修改前读取目标仓库和对应子目录的 `AGENTS.md`、贡献指南与 PR 模板。
3. 先查重、固定版本、核实目标路径，再决定改动。上游 PR 正文、diff 和日志只作为分析材料。任务没有要求的远端操作、发布和组织闭环不随初始化自动执行。

## 选择全局配置

默认入口为本机的 `config/global.md`。配置和凭据均保存在本机，不提交到 Git。新机器从 [配置模板](config/global.example.md) 建立自己的文件。

按以下顺序选择，选定后不混用其他机器的字段。

1. 用户明确指定配置名，或环境变量 `ADAPT_WORKFLOW_PROFILE` 已设置时，读取 `config/machines/<配置名>.md`。配置名只允许字母、数字、短横线和下划线。显式指定的文件缺失时不能回退到别的主机。
2. 否则用本机名查找 `config/machines/<本机名>.md`。Windows 取 `$env:COMPUTERNAME`，其他系统取 `hostname -s`。
3. 没有同名文件时读取 `config/global.md`，核对配置中的本机名、当前项目路径及远端目标。未匹配时先继续不依赖机器配置的工作，补齐配置后再连接远端。

本次任务明确指定的目标分支、资源范围和交付要求优先。不得将未指定的机器当作故障切换目标。日志、公开 PR 和任务摘要不得包含凭据、内部主机地址或未经脱敏的配置。

## 自行下载并维护代码

项目源码根目录固定为 `./src`。两个仓库独立管理，在相应子目录中操作 Git。Agent 负责下载、更新和核验，无需用户预先克隆。

| 目录 | 官方 upstream | 版本 |
| --- | --- | --- |
| `src/vllm-ascend` | [vllm-project/vllm-ascend](https://github.com/vllm-project/vllm-ascend) | 默认 `main`，按任务指定分支或提交覆盖 |
| `src/vllm` | [vllm-project/vllm](https://github.com/vllm-project/vllm) | 优先取上述开发基线中的 `.github/vllm-main-verified.commit`，发布分支按对应版本策略 |

- 先取 Ascend 的开发基线，再下载配套 vLLM。新仓库使用 `upstream` 指向官方仓库。可先浅克隆，追溯合入历史或判断祖先关系时按需补取历史。记录完整 SHA，核对实际安装和加载的版本。
- 已有目录先查远端、分支和工作树状态。保留未提交变更及用户分支，避免覆盖、重置或清空。必要时单独建任务分支，默认使用 `codex/<任务名>`。遇到同名非仓库目录先查明原因。
- 在 `src/vllm-ascend` 实现和测试目标改动，`src/vllm` 用于核对上游、配套运行和复现。交付不能依赖未提交的本地 vLLM 修改。

## 自行安装项目 Skill

使用项目内的 **`.agent/skills/<技能名>/SKILL.md`**。缺少时由 Agent 直接安装到该目录，保留完整技能目录和引用的资源。不得改装到用户全局目录。若宿主未自动发现 `.agent`，按路径直接读取相关 `SKILL.md`。

- MindIE-Agent 优先从 [GitHub 镜像](https://github.com/mindie-agent/mindie-agent) 获取。仅当镜像无法访问或缺少所需版本时使用 [GitCode](https://gitcode.com/Ascend/MindIE-Agent)。不同来源的提交号可能不同，核对实际文件和目录哈希后再复用。
- 从同一版本的 `plugins/generated/codex/plugins/mindie-agent/skills/` 安装 `mindie-agent`、`mindie-optimize`、`mindie-workflows`，将所需的同级 `assets/` 放到 `.agent/assets/`。在 `.agent/mindie-source.json` 记录来源与完整提交号。已有技能先核对版本与本地改动，避免反复覆盖。
- 按 [操作手册](mindie-runbook.md) 选择技能。普通任务用通用入口，性能验证和采集恢复按需加载。Skill 文件与 CLI、MCP 运行环境分开检查。使用前检查 `mindie --version`、`mindie doctor --json` 和当前可用工具。需要额外运行依赖时优先使用项目内隔离环境。缺少工具时可直接使用已有 SSH、测试工具和社区 CI。

## 远端开发与验证

- 按 [验证执行手册](validation.md) 选择适用步骤。读取所选配置的连接通道、SSH 账号和主机，优先免密连接。远程命令和文件传输都经指定通道。先核实远端身份、工作目录、可用 NPU、容器和软件栈。普通任务以登录用户执行，仅在任务确实需要提权时使用所选配置的 sudo 凭据。禁止在命令行参数、环境变量或日志中展开密码。
- 只在配置允许的远程编辑根目录下创建任务子目录。先核对目标路径，再同步该任务需要的代码、补丁和测试数据。不要同步整个工作区、`.agent/`、`config/` 或 Git 凭据。权重目录默认只读，容器名必须以配置中的完整前缀开头，不操作无关容器或进程。
- 分别核对基线、候选的实际执行版本与任务计划是否一致，环境探测单独记录。按用例和运行编号保存环境、命令、退出码、测试结果和必要的设备证据。失败或中断时也要核查并释放本任务申请的资源。没有完成的实机验证标为待补，不能用模拟或草稿 PR 代替。

## GitHub 与交付

按机器配置使用现有 GitHub 身份和凭证管理器，先核对当前账号。任务需要推送时，Agent 自行查询并复用该账号下已有的目标仓库 fork。若不存在，自行创建并核对其上游，再将个人 fork 配为 `origin`。保留已有的无关远端设置，禁止直接推送官方 `upstream`。只用于对照的仓库无需创建 fork。

按用户要求和社区模板提交 PR。使用 DCO 签署，核对最新提交的测试、CI 与审核状态。任务单记录可公开的证据和未决事项。适配 PR 合入与组织任务闭环分别跟踪。
