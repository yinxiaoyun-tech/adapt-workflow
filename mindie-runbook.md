# 用 MindIE-Agent 执行适配与验证

配合[工作流](README.md)、[验证执行手册](validation.md)和[任务单](templates/task.md)使用。按用例选读，行内子命令省略 `mindie` 前缀，Bash 示例给出完整调用。

## 调用顺序

| 时机 | 先做什么 | 继续条件与异常处理 |
| --- | --- | --- |
| 首次使用或工具版本变化 | 按 [README](README.md) 核对运行环境 | 记下技能来源、CLI 版本与本次需要的子命令或 MCP 工具 |
| ② 分析缺口 | 检索知识并核对源码。涉及 CANN 算子接口时用 `profiler inspect-op-abi` | 核对目标版本的接口签名，运行行为另做实测 |
| ③ 准备基线 | 盘点环境。部署规模不确定时用 `sim predict` 或 `sim sweep` 预估 | 选定部署及复用方案。仿真结果仅用于规划 |
| ④ 每次部署 A 或 B | 传输并核验文件，按需构建，重启并核对实际加载 | 版本匹配才进入对应验收。错版先修复，保留原记录 |
| ④⑤ 执行验证 | 预检、分配设备、最小功能、专项用例、按需采集 | 使用实验账本时先执行⑤的 `exp gate` 再申请设备。正式计分关闭采集 |
| ⑤⑥ 交付或提交变化 | 按用例核对结果与最终 HEAD | 缺证据只补对应项。依赖、构建或运行配置变化时重新判断 A/B 可比性 |

## 按任务选择技能

项目现有三技能布局对应 [GitHub 镜像 `de92a28`](https://github.com/mindie-agent/mindie-agent/tree/de92a2890e56b763c642fbf5742f090e94a0d5fe/plugins/generated/codex/plugins/mindie-agent/skills)。按 `.agents/mindie-source.json` 和 `.agents/skills/` 核对实际版本。

| 项目技能 | 按需读取的内容 |
| --- | --- |
| [`mindie-agent`](https://github.com/mindie-agent/mindie-agent/blob/de92a2890e56b763c642fbf5742f090e94a0d5fe/plugins/generated/codex/plugins/mindie-agent/skills/mindie-agent/SKILL.md) | 入口、知识检索、远端文件及作业、环境诊断 |
| [`mindie-optimize`](https://github.com/mindie-agent/mindie-agent/blob/de92a2890e56b763c642fbf5742f090e94a0d5fe/skills/mindie-optimize/SKILL.md) | 性能假设、正确性验证、基线和候选对照 |
| [`mindie-workflows`](https://github.com/mindie-agent/mindie-agent/blob/de92a2890e56b763c642fbf5742f090e94a0d5fe/skills/mindie-workflows/SKILL.md) | 采集、诊断、查询进度和恢复中断任务 |

命令示例参照 [CLI 与 MCP 文档 `4de10f1`](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/docs/cli-and-mcp.md)。该提交的 [Codex 技能目录](https://github.com/mindie-agent/mindie-agent/tree/4de10f15400d0381d3e02a3accf353f506b0a12e/plugins/generated/codex/plugins/mindie-agent/skills) 提供 `mindie-agent` 和手动调用的 `mindie-swarm`。以实际子命令帮助和返回字段为准。

## 准备本次记录目录

在控制端的项目根目录执行。`TASK_ID` 使用已有任务目录名，`RUN_ID` 使用本次运行编号，两者均为单个目录名。每次新执行或重试先创建新目录，将编号记入任务单。续查已有作业时直接将 `RUN_DIR` 设为原目录，保留旧回执。

```bash
for name in "${TASK_ID:?请设置任务标识}" "${RUN_ID:?请设置本次运行编号}"
do
  case "$name" in .|..|*/*|*\\*) exit 1 ;; esac
done
TASK_DIR="$PWD/.agents/runs/$TASK_ID"
RUN_DIR="$TASK_DIR/$RUN_ID"
test -f "$TASK_DIR/task.md" || exit 1
mkdir -- "$RUN_DIR" || exit 1
printf '本轮记录目录 %s\n' "$RUN_DIR"
```

## ② 查找与当前缺口相关的知识

已有适用的源码和测试证据时可跳过检索。需要查限制或排错时，先取索引，再读匹配条目。

```bash
mindie kb query "${QUERY:?请填写模块、接口或症状}" \
  --conditions '{"framework":"vllm-ascend"}' \
  --navigation-only --token-budget 2000 --json > "$RUN_DIR/kb.json"
cat "$RUN_DIR/kb.json"
```

选择与目标版本、设备、路径匹配的条目，将回执中带修订号的引用填入 `KB_REF`，再读取正文。MCP 可用时对应 `kb_query` 和 `kb_explain`。

```bash
mindie kb explain "${KB_REF:?填写查询返回的引用及@修订号}" \
  --intent reference --json > "$RUN_DIR/kb-detail.json"
```

| 遇到的问题 | 可直接阅读的知识条目 | 回到目标代码要核对什么 |
| --- | --- | --- |
| 上游已改，Ascend 还需改哪里 | [补丁层级与上游迁移](https://github.com/mindie-agent/mindie-agent/blob/de92a2890e56b763c642fbf5742f090e94a0d5fe/corpora/nodes/vllm-ascend/architecture/platform-and-patch/monkey-patch-hierarchy/unit-vllm-ascend-patch-hierarchy-and-upstream-migration-sop.md) | 哪个进程加载替换实现，接口签名是否变化，关闭特性是否回退，何时能移除补丁 |
| 编译或加载与预期不符 | [构建入口与芯片识别](https://github.com/mindie-agent/mindie-agent/blob/de92a2890e56b763c642fbf5742f090e94a0d5fe/corpora/nodes/infer-ops-compat/deployment/vllm-ascend/unit-vllm-ascend-build-entrypoint-and-soc-probe.md) | 编译目标、加载的包及动态库是否来自待测版本 |
| 输出正确但怀疑缓存或状态异常 | [状态一致性验证](https://github.com/mindie-agent/mindie-agent/blob/de92a2890e56b763c642fbf5742f090e94a0d5fe/corpora/nodes/vllm-ascend/_common/unit-vllm-ascend-verification-and-state-parity-gates.md) | 对受影响状态逐项断言，按需比较 eager 与图回放、多卡各进程结果 |
| 精度对照不稳定 | [确定性与评测条件](https://github.com/mindie-agent/mindie-agent/blob/de92a2890e56b763c642fbf5742f090e94a0d5fe/corpora/nodes/vllm-ascend/_common/unit-vllm-ascend-deterministic-batch-invariance-and-eval-axioms.md) | 固定批次、种子、数据切分和采样参数，排除截断与执行配置差异 |

知识条目有各自的适用条件和来源版本。只把能在本次基线核实的限制转成验收项，保留支持判断的源码链接。未命中时继续检索源码和测试。

## ③ 盘点目标，决定是否复用

先读任务单和可复用的[批次记录](batch.md)。本地逻辑检查、静态分析和已有 CI 取证只做相关步骤。工具缺失时按项目约定使用同一授权通道的等效命令，记录所用工具和仍无法核实的项。

需要自管远端时执行。`HOST_ALIAS` 是机器配置对应的主机别名。先用 `mindie host show "$HOST_ALIAS" --json` 在本机核实账号、主机和默认容器，避免把私有字段写入日志。尚未登记时按 `mindie host add --help` 用新别名登记所选目标，复核后再连接。

1. 有设备需求时用 `mindie probe "$HOST_ALIAS" --refresh --json` 检查容量及共享负载。实际启动前按机器配置复查物理编号和资源条件，首次探测不代表设备已经分配。
2. 需要容器时先用 `mindie container list "$HOST_ALIAS" --json`，再对本任务容器执行 `mindie container inspect "$HOST_ALIAS" --name "$NAME" --json`。核对归属、镜像 ID、挂载和设备。无容器时先检查宿主机，准备任务目录后再部署，容器启动后重新盘点。
3. `TARGET` 指向实际执行环境。显式选择 `<别名>-host` 或 `<别名>/<任务容器名>`。从宿主机切换到容器时更新 `TARGET`，使用新的运行编号重新执行以下检查。后续构建和测试沿用同一执行目标。

```bash
export MINDIE_TASK_TARGET="${TARGET:?指定本轮执行目标}"
mindie check env --target "$TARGET" --framework vllm-ascend --json \
  > "${RUN_DIR:?}/env.json"
```

从 [`stack_inventory`](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/mindie_agent/check/env_check.py#L1006-L1063) 提取两套包的 `version`、`location`、`editable` 和 `git_head`，对照 A 或 B 的 Ascend 提交及对应 vLLM 版本。字段缺失时从源码或构建记录补证。包元数据只能说明安装情况，实际进程加载情况在④核验。

| 发现的差异 | 处理方式 | 进入测试的条件 |
| --- | --- | --- |
| 版本、依赖和已有产物一致 | 复用环境，跳过传输和构建 | 进程加载路径及目标分支符合本次计划 |
| 只变更 Python 逻辑 | 同步完整的待测包，按项目安装方式使用源码挂载或可编辑安装，重启相关进程 | 确认新源码生效，原生扩展仍兼容 |
| 配套 vLLM 不符 | 根据当前 Ascend 提交的配套策略准备匹配版本，检查依赖并重新安装 | 两套实际版本与任务单匹配 |
| 包入口、依赖、原生算子或构建配置变动 | 重新安装受影响的包，涉及原生产物时重新构建 | 构建成功且实际加载对应产物 |
| 基础软件栈不兼容或来源无法确认 | 另选兼容的任务环境或重建，保留旧环境检查结果 | 新环境重新通过盘点和加载核验 |

多项同时命中时一并处理。确认会影响依赖或原生产物时，仅覆盖 Python 源码不足以验收。

把可复用的结果与实时读数分开保存。环境记录列出所用工具版本、镜像或构建标识、源码树与依赖、入口、参数和输入摘要，并附检查时间、结果和证据位置。匹配时引用原记录并说明相同项。按[预检和复测规则](validation.md)列出本次变化与失效项。设备占用、可见映射、租约和运行进程需要重新核实。

## ④ 同步、构建和核实加载

### 1. 需要替换源码时再传输

`LOCAL_STAGE` 是按用例准备的本地传输目录，排除仓库元数据、凭据、机器配置和旧构建产物。调试时记录工作树差异，正式验收从固定提交准备干净快照。把 A、B 放在不同的任务子目录下。`TRANSFER_TARGET` 为接收文件的宿主机或任务容器，`REMOTE_STAGE` 为该目标视角下已核实的任务路径。

```bash
mindie remote artifact push --target "${TRANSFER_TARGET:?}" \
  --local-path "${LOCAL_STAGE:?}" --remote-path "${REMOTE_STAGE:?}" \
  --json > "${RUN_DIR:?}/push.json" &&
mindie remote artifact manifest --target "$TRANSFER_TARGET" \
  --remote-path "$REMOTE_STAGE" --json > "$RUN_DIR/manifest.json"
```

对照本地清单逐项核对相对路径、大小和 SHA-256，同时检查有无多余文件。[增量上传](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/mindie_agent/remote/artifact_stream.py#L1560-L1631) 会跳过相同文件，远端独有的文件会保留。发生删除、改名或来源不明时改用新的空目录。传输目标是宿主机时，另核对容器内挂载路径和文件摘要。

### 2. 按差异部署或构建

- 新建容器前检查 `mindie container create --help`。指定任务前缀、镜像、授权设备和挂载，按需使用 `--no-bind`、`--no-privileged` 和 `--mount`。所查版本[默认启用特权](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/mindie_agent/coord/cli.py#L885-L916)，[启动命令使用宿主网络](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/mindie_agent/coord/container_provision.py#L685-L748)。需要隔离网络时按任务环境的容器启动方式创建，避免套用这些默认值。
- 用 `mindie guide show stack` 查看安装来源的核查方法。参照 [bootstrap 指南](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/mindie_agent/_guides/bootstrap.md#L27-L29)，按源码、补丁及配置摘要隔离编译缓存。工具链变化后重新核验缓存适用性。
- 仅在需要无卡构建且采用 MindIE 调度时执行下例。`ASCEND_DIR` 是执行环境中的源码目录，`BUILD_SCRIPT` 是按目标分支要求准备并核对过的远端构建脚本绝对路径。`lease compile` 只分配编译资源，具体构建和安装命令由脚本提供。

```bash
mindie lease compile "${TARGET:?}" --slots 1 --cwd "${ASCEND_DIR:?}" \
  --json -- bash "${BUILD_SCRIPT:?}" > "${RUN_DIR:?}/build.json"
```

检查实际构建退出码、安装位置及产物摘要。失败时保留首个错误，不能继续使用旧产物给本轮计分。

### 3. 检查实际加载的代码

在目标环境执行。保留 Git 元数据的两套源码分别核对 `git rev-parse HEAD` 和 `git status --short`。快照或 wheel 用提交、文件清单和构建记录建立对应关系。用与测试一致的工作目录、解释器和环境变量做导入检查。导入需要设备时，将这一步放在下一节的设备分配之后。

```bash
"${REMOTE_PYTHON:?实际测试解释器}" -c \
  'import sys, vllm, vllm_ascend; print(sys.executable, vllm.__file__, vllm_ascend.__file__)'
```

服务或多进程用例还要在启动后核对实际工作进程。对改动模块检查加载路径和文件摘要，涉及原生库时核对进程实际加载的动态库路径和摘要。用断言、调用记录或单独的诊断采集证明命中改动分支。若导入的是旧包或走了回退路径，排查搜索路径、挂载、旧进程和缓存，修正后重新部署并复测。

## ④⑤ 预检并执行目标 NPU 测试

先完成[分配设备前的预检](validation.md#分配设备前的预检)。按用例核对归档和补丁、测试收集、离线依赖、原生组件、探针与挂载。控制端的工具预检结果与实际用例分别记录。对需要设备才能完成的检查，在分配后先做最小调用。依赖或运行参数发生变化时重新预检。

```bash
mindie check preflight --target "${TARGET:?}" --framework vllm-ascend \
  --json > "${RUN_DIR:?}/preflight.json"
```

| 触发条件 | 按需调用 | 核对内容 |
| --- | --- | --- |
| 使用权重 | `check checkpoint`，或给上述预检追加 `--model "$MODEL_DIR" --tp "$TP" --ep "$EP"` | 分片、格式和显存预算。预检已覆盖时跳过单独检查 |
| 多卡或多机 | `check comm --target "$TARGET"`，跨节点加 `--multi-node` | rank、网卡和通信配置，随后实测通信路径 |
| 算子或融合改动 | `guide show replay` | 先在代表性形状、精度和最小通信组上复现，再扩大验证范围 |
| 图模式异常 | `dbg aclgraph guard` 或 `dbg aclgraph replay` | 由捕获记录排查限制，核对回放事件 |

使用 MindIE 管理的共享设备时，`ASCEND_DIR` 和 `REMOTE_PYTHON` 填执行环境内的绝对路径，`E2E_PATH` 填实际用例或 pytest 节点。以下示例允许调度器按数量 `DIES` 分配。限定物理设备时改用 `--devices "$PHY_IDS"` 指定符合条件的编号。已有调度器分配资源时在对应环境直接执行测试，避免重复申请。

```bash
(
  rc=0
  mindie lease run "${TARGET:?}" --count "${DIES:?}" --cwd "${ASCEND_DIR:?}" \
    --json -- "${REMOTE_PYTHON:?}" -m pytest -sv "${E2E_PATH:?}" \
    > "${RUN_DIR:?}/e2e.json" 2> "$RUN_DIR/e2e.stderr" || rc=$?
  printf 'CLI exit=%s\n' "$rc" | tee "$RUN_DIR/e2e.exit"
  exit "$rc"
)
```

分别记录 CLI 和远端退出码，核对用例数、失败和跳过原因、实际路径及租约释放情况。调度成功、空选集或全部跳过均不能判为通过。批量执行时保存用例标识和分项结果，供各任务引用同一次作业中的对应部分。

### 数值对照与异常处理

在能读取两份张量产物的环境中，用任务单约定的容差对照相同输入。出现偏差时用 `dbg compare-traces` 定位首个不一致的中间结果。

```bash
mindie dbg precision "${BASE_TENSOR:?}" "${CAND_TENSOR:?}" \
  --atol "${ATOL:?}" --rtol "${RTOL:?}" --fail-on-divergence --json
```

- **远端长任务**。中断后用 `remote job list` 找回本任务的 `job_id`，在原目标按 ID 用 `status` 查状态、`output --cursor` 读新增日志、`wait` 等待完成。状态未知时避免重复提交。
- **设备故障**。先用 `dbg triage "$TARGET" --root "$LOG_DIR" --json` 分析本次 plog，再用 `dbg decode-code "$ERROR_CODE"` 解码，按需回②检索。
- **重试或恢复**。先保留首个异常、作业 ID、实际版本和已完成的用例，按[失败归因表](validation.md#决定是否重试)判断。恢复同一作业时追加状态和日志游标，新执行另建运行目录并注明原编号和变化。因主动停止而取消的作业不自动恢复。任何退出路径均核查进程、容器和租约。

## ⑤ 性能验证与问题定位

### 先做无采集对照

按需查阅 `guide show bootstrap` 和 `guide show verify`。功能与适用的精度验证通过后，在同一场景关闭 Profiling 运行 A/B，按[验证执行手册](validation.md)核对工作量并复算。缩小规模的排错结果只代表已测范围。

### 多轮 A/B 实验（可选）

单次对照直接记入任务单。候选版本或重复轮次较多时，按 [`exp` 参数定义](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/mindie_agent/exp/cli.py#L317-L458) 组织实验。

1. 用 `exp init` 设置指标、方向和判据，`exp propose` 登记源码与配置。
2. 申请设备前执行 [`exp gate`](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/mindie_agent/exp/ledger.py#L1237-L1365)。仅 `submit` 进入设备申请，`duplicate` 查原实验，其他结果核查预算或筛选原因。
3. 测后用 `exp record` 关联 A/B 证据，`exp verify` 复核。原生库可追加 `--worker-load-receipt` 并用 `--require-loaded-so` 核验。最终按任务单判定。

```bash
mindie exp gate --campaign "${CAMPAIGN:?}" --exp-id "${EXP_ID:?}" \
  --slots "${SLOTS:?本轮卡数}" --duration-seconds "${SECONDS_LIMIT:?本轮时长上限}" --json
```

### 服务压测日志对照（可选）

按[客户端日志格式](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/docs/cli-and-mcp.md#L282-L301)记录稳定的 `key`、`prompt_sha256`、`token_ids`、结束原因、请求起止时间及分块计时。先用 `profiler inventory --request-kind` 检查单份日志，再对照 A/B。

```bash
mindie profiler compare --target "${DATA_HOST:?}" "${BASE_LOG:?}" "${CAND_LOG:?}" \
  --request-kind "${REQUEST_KIND:?}" --output "${REPORT:?数据端报告路径}"
```

`not_comparable` 时先对齐负载，`review_required` 时复核输出差异。按本项目整轮吞吐口径取 `e2e_tok_s`，勿直接套用共同输出区间的 `observed_ratio`。

### 需要归因时再采集

先查是否已有同一版本、配置和负载的有效数据。覆盖目标阶段即可直接分析。所查版本的 [`workflow` 子命令](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/mindie_agent/workflows/cli.py#L91-L101) 已不含旧版 `profile-capture`，新采集按 [`profiler capture`](https://github.com/mindie-agent/mindie-agent/blob/4de10f15400d0381d3e02a3accf353f506b0a12e/mindie_agent/profiler/cli/capture.py#L396-L545) 的实际接口执行。

**离线复现**。在已分配设备且具备采集工具的目标环境中执行。`PHY_IDS` 为本次获准使用的物理编号，`WORKLOAD_SCRIPT` 为已跑通的负载脚本，`TRACE_DIR` 为本次采集输出目录。预演仅检查参数和计划。另行核实实际设备与工作进程数，多进程时设置匹配的 `--expected-workers`，再在同一 Bash 会话中执行第二条。

```bash
capture=(mindie profiler capture --devices "${PHY_IDS:?}" --output-dir "${TRACE_DIR:?}")
"${capture[@]}" --dry-run -- bash "${WORKLOAD_SCRIPT:?}"
```

```bash
"${capture[@]}" -- bash "${WORKLOAD_SCRIPT:?}"
```

**在线服务**。仅对本任务支持采集控制的实例，在预热后调用 `mindie profiler capture http start`，结束时用同一 `--endpoint` 和 `--receipt` 调用 `mindie profiler capture http stop`。请求成功后仍需检查采集产物。

**按产物选择分析方法**。原生 MSPTI 数据可在采集端用 `mindie profiler capture summarize --root "$TRACE_DIR"` 汇总。已有分析数据库时，在控制端执行以下命令，`TARGET` 和 `TRACE_DIR` 指向实际存放数据库的环境和路径。

```bash
mindie profiler inventory --target "${TARGET:?}" --root "${TRACE_DIR:?}" \
  --phases --json > "${RUN_DIR:?}/phases.json"
mindie profiler analyze --target "$TARGET" --root "$TRACE_DIR" \
  --auto-step --json > "$RUN_DIR/analysis.json"
```

### 已有工作流中断时

只对已返回 `campaign_id` 且原版本支持的工作流执行。直接运行 `profiler capture` 时按作业 ID、采集回执和产物核实进度。新版本或新负载另开记录。

```bash
mindie workflow status "${CAMPAIGN_ID:?填写回执中的任务 ID}" --json
mindie workflow inspect "$CAMPAIGN_ID" --failed-only --json
```

- 已完成时复用有效产物。确认失败且允许重试时使用 `mindie workflow resume "$CAMPAIGN_ID" --retry-failed --json`。
- 若显示 `UNKNOWN_EXTERNAL`，先核对远端进程、服务和回执，按真实结果用 `workflow reconcile` 记录证据后再决定是否续跑。若只是锁忙，先等待资源释放。
- 发现问题后回到开发阶段，修复并重新运行无采集对照。将脱敏后的结果写入社区 PR，保留原始数据供复核。

## ⑤⑥ 验收与复测

回收容器前先保存易失证据。用 `remote artifact pull` 取回本轮结果并核对 SHA-256，及时释放本任务的进程、容器和租约。按[任务单](templates/task.md)的用例编号关联运行编号及证据。

| 验收项 | 可接受的证据 | 需要返回的步骤 |
| --- | --- | --- |
| 版本与部署 | 计划 SHA、配套版本、传输或构建清单与进程加载证据一致 | 错版、旧进程或残留文件回④。依赖或环境变化回③ |
| 功能与精度 | 目标用例实际运行，命中预期分支，断言和适用的精度判据通过 | 非预期失败回开发，跳过或未触发的必需项回④补测 |
| 性能收益 | 同场景无采集 A/B、实际工作量、分轮波动和复算结果支持结论 | 负载不可比回⑤重测，改善落在噪声内时注明未观察到稳定改善 |
| 最终提交 | 实测版本对应最终 HEAD，或有差异分析及复用依据。资源已回收，公开证据已脱敏 | 复测受影响项，按主流程另查最新提交的 CI 与审批 |

提交前用 `kb redact --check --paths "$PR_TEXT"` 扫描拟公开的文本，再人工复核。缺少该命令时仍须检查凭据、内网信息、机器配置和原始日志。

## 复用排查经验

对重复故障或能区分不同根因的验证方法，先查已有条目。把可复核的结论写在原任务目录的 `lesson.md` 中，其他任务引用原记录。若安装版本支持，使用 `kb distill --input-file "$LESSON" --dry-run` 预览脱敏后的文件，再按需写入项目本地知识库。预览不代表已经收录，不自动对外发布。

| 内容 | 记录要点 |
| --- | --- |
| 触发条件和适用边界 | 组件、版本范围、分支条件、症状和排除项，避免绑定一次运行的模型名或设备编号 |
| 区分方法 | 最小输入、首个异常、预期与实测、排除其他解释的对照。未确认的解释标为假设 |
| 处理与复核 | 改变的条件、复测判据、原始与恢复运行编号、未解决问题 |
| 失效条件 | 哪些接口、依赖、硬件能力或构建方式变化后要重查，何时修订或停用旧结论 |

下次命中时先比对适用条件，再用本次源码或最小实验核实。只有经复查仍成立的结论才用于本轮决策。
