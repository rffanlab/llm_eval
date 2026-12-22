# llm_eval

## 2026-10-16：AI Max+395上的Qwen3.8 Next Flash，社区Prefill参数追测

[逐题结果与公开材料](studies/2026-10-16-flash395-prefill-followup/RESULTS.md)。固定Unsloth UD-IQ4_XS、Strata0.1.44.1与64K上下文，拆分专家缓存、auto分块、F16、WMMA与I/O线程；36次速度探针，再以7道短题与四阶段长程各2轮确认。68个正式案例、16个派生阶段，完整提示词、原始回复与84行测量记录公开。

32K Prefill由718.5升至942.2token/s，但短题交付均10/14，长程严格交付均0/2。七短题加一长程的事后合计等待中位为688.1与699.6秒、生成29121与34996token；两轮不足以证明稳定的整体等待优势。通用配置优先原参数；c6无F16配置适用于大输入、金额函数和事实短讯等本轮确有收益的任务。F16三组12次请求均在答案首token前失败。

## 2026-10-16：AI Max+395上的Qwen3.8 Next Flash，Strata参数调优

[逐题结果、公众号文章与视频](studies/2026-10-16-flash395-parameter-tuning/RESULTS.md)。固定Unsloth UD-IQ4_XS、Strata0.1.44.1与64K上下文，比较4组运行参数、medium/low思考档位，再以7类短题和四阶段长程各2轮确认。60个正式案例、16个派生长程阶段；每题每阶段公开Prefill、Decode、完整等待、token、缓存和交付情况。

原参数与加速参数短题均10/14，七题合计等待中位248.8与169.2秒；32K固定512输出探针等待56.7与35.5秒。长程最终文件四次均正确，严格完整交付均0/2；整项等待527.0与514.3秒，加速参数首阶段新增功能错误。通用配置优先原参数与medium；加速配置适用于有独立验收的短代码与受控工具任务。本轮未找到速度和质量全面胜出的通用设置。

## 2026-10-15：AI Max+395上的Qwen3.8 Next Flash，GSQ与Unsloth三档量化

[逐题结果、公众号文章与视频](studies/2026-10-15-gsq-vs-unsloth-flash395/RESULTS.md)。同一台128GB Ryzen AI Max+395、Strata 0.1.44.1，比较GSQ-RCO IQ3_S、Unsloth UD-IQ4_XS与UD-Q4_K_XL。81个独立案例，另列24个长程阶段，共105行测量记录；逐题和阶段提供Prefill、Decode、完整等待、token、交付与编辑审读。

短题完整交付分别为8/14、10/14、10/14，整套等待中位449.5、221.0、294.9秒；六次长程最终文件均正确，严格完整交付均0/2。综合优先UD-IQ4_XS，保留GSQ短输入Decode和长程整项等待优势。三档文件大小、实际专家缓存和主存arena策略不同，属于实际部署比较；冻结协议中expert-cache参数的单位错误另有[更正](studies/2026-10-15-gsq-vs-unsloth-flash395/reporting-clarifications.md)，原始参数与分数未改。

## 2026-10-15：Strata / Qwen3.8 Next Flash，4060 Ti与AI Max+395

[完整公开档案](studies/2026-10-15-strata-4060ti-vs-ai-max395/README.md)。同一UD-Q4_K_XL与Strata0.1.44.1，两台128GB整机。短题完整交付10/14与12/14；长程最终文件均2/2正确，严格均0/2。固定512解码中位31.9与44.8 token/s；32K输入时4060 Ti预填充620.2 token/s、完整等待69.0秒，优于395的499.1 token/s与77.6秒。综合推荐395处理本轮工作题，保留4060 Ti长输入测速优势。54个案例、223次正式调用，完整题面、环境SHA、原始轨迹、时间/token、评分漏判与编辑复核公开。

后续LH01题库v1.1.2修复ENOSPC恢复说明的关键词漏判；当前及历史研究继续使用各自冻结脚本和原分。

同日补充：[逐题、长程各阶段和整项的Prefill/Decode](studies/2026-10-15-strata-4060ti-vs-ai-max395/native-speeds.md)，附逐轮token/原生耗时、缓存与原始记录SHA。文章和视频对应画面已补齐；后续每期均按此口径展示。

## 2026-10-13：本地Qwen3.8 Next Flash与MiniMax M3.1 Flash Preview

[本期公开档案](studies/2026-10-13-minimax-m31-vs-local-qwen/README.md)。短题完整交付10/14与9/14（仅硬要求10/14与11/14）；长程最终文件2/2与1/2，严格完整均0/2。共204次正式API调用，完整题面、工具、原始SSE、计时/token、代理编辑分和逐题文章视频资料公开。本期优先本地带测试开发，MiniMax小函数与短简讯更快。

## 后续必测：长程任务

[LH01完整题面、文件、工具及验收](long_horizon/README.md)已加入统一方法。每次后续能力比较至少包含一个同会话、同工作区的多阶段任务；本期补测[Halogen与Gufo](studies/2026-10-12-halogen-gufo-long-horizon/protocol.md)。阶段产物持续传递，包含需求变更、一次受控工具失败、最终发布与旧功能回归。长材料检索或重复单题不能替代。

本地复跑只用Python标准库；先停其他模型并配置自动进程/内存准入命令，再逐episode运行：

```bash
export LOCAL_BASE_URL='http://127.0.0.1:YOUR_PORT/v1'
export LOCAL_MODEL='YOUR_MODEL_ID'
export LOCAL_API_KEY='YOUR_LOCAL_KEY'
export LOCAL_GUARD_COMMAND='["python3","your_guard.py","YOUR_PROFILE"]'
python long_horizon/runner.py --profile YOUR_PROFILE --round 1 --output ./private-long-horizon-results
```

guard须每请求返回JSON快照并在其他模型/内存不足/繁忙时非零退出。原始输出不覆盖；每次使用新工作区与会话。本题冻结按文件字节校验，克隆时保持LF（`core.autocrlf=false`）。输出中的credentials从环境读取，不写入记录。个人Token Plan不得拿来无人值守批量跑套件。

此前：[本地 AI Max+395：Halogen与Gufo长程任务补测](studies/2026-10-12-halogen-gufo-long-horizon/README.md)。同一会话与工作区连续四阶段，每端两轮，共164次正式API请求。两端最终文件2/2正确，严格完整交付均0/2；完整等待中位Halogen521.73秒、Gufo445.73秒。Gufo适合作为带测试的开发助手，Halogen报告更准确、内存余量更大。完整题面、工具、阶段快照、原始调用、语义复核及文章视频资料分别存档，未来题库修订不覆盖本期原分。

此前：[本地 AI Max+395：Qwen3.8 27B与Next Flash实测](studies/2026-10-10-qwen27b-vs-next-flash/README.md)。同一Gufo0.11.0，两边Q4_K_XL，分别配DFlash2与MTP；主测合格14/16对15/16，完整等待828.36秒对360.33秒。107个记录包含首正文、预填充、解码、缓存、思考开关与最长258028token实际输入，附逐题文章及视频发布资料。

前一期：[本地 AI Max+395：Gufo Q4_K_XL与Halogen工作、token及容量对照](studies/2026-10-10-gufo-vs-halogen/README.md)。同一重启环境的主测合格交付15/16对14/16，原始加载与接入失败保留；达到事前门槛后，现有服务切到Gufo并保留回滚。

上一期：[本地 AI Max+395＋USB4 RX7900XTX 的 Strata 工作与容量评测](studies/2026-10-09-strata-usb4-7900xtx/README.md)。

可公开复跑的工作能力评测：为什么测 → 怎么测 → 测试结果。

首期：本地 Ryzen AI Max+ 395 机器运行 Qwen3.8 Flash Next 与阿里云 Token Plan `qwen3.8-flash` 的工作能力对照。测试前规范见 [方法](studies/2026-10-07-local-vs-cloud/protocol.md)，完整题面与验收答案由 [题库生成器](suite/build_suite.py) 写入 `suite/tasks.json`。结果保留响应正文、用量、计时、工具轨迹和失败。

运行环境 Python 3.10+，标准库。无第三方安装需求。密钥只从环境读取。`python runner.py --help` 查看逐题运行方式；本仓库不提供 Token Plan 批量执行入口。生成代码只在受限制的独立进程中执行纯函数测试，拒绝导入、文件和网络调用。

题量有限，结论只针对被测任务与当次配置。云端与本地模型身份不能证明完全相同，差距不能直接解释为量化损失。

## 2026-10-07 实测已完成

10类题，32个主试验会话＋8个单独诊断。主试验本地代码和受限Agent任务通过；复杂写作仍需编辑验收。官方复杂调度原始3次均240秒超时，8192总预算诊断耗尽思考预算、正文为空。不能简化为哪一端全面胜出。

- [公众号文章：逐题任务、结果、差距与结论](studies/2026-10-07-local-vs-cloud/publication/wechat-article.md)
- [B站视频脚本](studies/2026-10-07-local-vs-cloud/publication/bilibili-script.md)
- [完整题库](suite/tasks.json) · [技术任务卡](studies/2026-10-07-local-vs-cloud/task-cards.md)
- [主试验汇总](studies/2026-10-07-local-vs-cloud/summary.json) · [原始记录](studies/2026-10-07-local-vs-cloud/results)
- [诊断计划](studies/2026-10-07-local-vs-cloud/diagnostic-plan.md) · [诊断结果](studies/2026-10-07-local-vs-cloud/diagnostic-summary.json)
- [配置与环境](studies/2026-10-07-local-vs-cloud/environment.json) · [编辑代理复核](studies/2026-10-07-local-vs-cloud/editor-review.json)
- [参数口径、题面歧义与评分器修正](studies/2026-10-07-local-vs-cloud/observations.md) · [明确裁定](studies/2026-10-07-local-vs-cloud/adjudications.json)
- [后续评测统一方法](METHODOLOGY.md)

主试验同名max_tokens语义不一致，不是等预算能力排名；总预算对齐诊断已单独存档。E01题面数组类型不够明确，本地语义正确、严格格式未过，不能称为事实检索错误。一个官方W02诊断的单换行段落被原评分器误扣分，原分保留，复核通过另列。所有超时缺失usage都视为未知，不能当零成本。

## 离线核对

```bash
python -m unittest discover -s tests
python summarize.py
python summarize_diagnostics.py
python audit_results.py
python check_public_archive.py
```

以上命令不调用模型API。主试验第一次冻结commit为`42cec2a`；随后追加诊断和公开复核，不覆盖历史输出。文章/视频不自动发布到社交平台。

## 2026-10-08：本地 AI Max+ 395，Halogen 升级与 Swift 1.5

同一台本地 Ryzen AI Max+ 395 机器，对比 Halogen 0.9.1/W4B、0.17.2/默认 v2 和 0.17.2/Swift 1.5。

- [冻结协议](studies/2026-10-08-halogen-three-way/protocol.md) · [完整提示词与验收](studies/2026-10-08-halogen-three-way/task-cards.md)
- [模型与版本来源](studies/2026-10-08-halogen-three-way/sources.json)
- [追加过度思考协议](studies/2026-10-08-halogen-three-way/overthinking-protocol.md) · [唯一答案短题](studies/2026-10-08-halogen-three-way/overthinking-tasks.json)
- [48 个主会话汇总](studies/2026-10-08-halogen-three-way/summary.json) · [操作记录与限制](studies/2026-10-08-halogen-three-way/observations.md)
- [4096 预算补充协议](studies/2026-10-08-halogen-three-way/overthinking-native-protocol.md) · [思考开关结果](studies/2026-10-08-halogen-three-way/thinking-native-summary.json)
- [公众号逐题文章](studies/2026-10-08-halogen-three-way/publication/wechat-article.md) · [可复制富文本页面](studies/2026-10-08-halogen-three-way/publication/wechat-richtext.html)
- [B站脚本](studies/2026-10-08-halogen-three-way/publication/bilibili-script.md) · [写作复核](studies/2026-10-08-halogen-three-way/editor-review.json) · [记录完整性审计](studies/2026-10-08-halogen-three-way/audit.json)

已完成10个独立题型、48个主会话；硬验收旧版15/16、新版13/16（含短评段落复核）、Swift10/16，按题型分别9/10、9/10、6/10。Swift调度器三次13/13，耗时中位35.60秒，新版64.71秒；严格JSON的Agent有代码框失败，团队决策写作三组均未达编辑门槛。固定512输出探针的解码中位数55.39/70.27/75.30 token/秒，不是首字或整项任务速度。

过度思考补充：1024原预算受新版正文预留策略影响，保留为接口诊断；追加登记4096预算的同三题、开关各两次，36次均答对。Swift简单题仍有额外思考开销。复杂调度关闭思考各一次13/13，不代表所有复杂工作。

短题通过 `overthinking_runner.py --native` 读取进程环境连接兼容接口。全档案139个记录会话、306044个已知总token，另一次取消调用用量未知。原始失败和段落复核分别存档；恢复后首条旧版请求的长预填充单列说明。实验后恢复原0.9.1服务，单元文件未改。

## 2026-12-21 · Ryzen AI Max+ 395 上的 Gufo 双模型评测

[Muse Glimmer 1.5 30B 完整数据与 Qwen4-35B-A3B 对照](studies/2026-12-21-muse-glimmer-15-30b-gufo395/) · [逐题能力与速度](studies/2026-12-21-muse-glimmer-15-30b-gufo395/comparison.md)
