# Ryzen AI Max+ 395 上的 Muse Glimmer 1.5 30B 与 Qwen4-35B-A3B

同一台 128 GB 机器上的两次 Gufo 实测。混合工作优先选 Qwen4-35B-A3B，24 次共同能力任务累计等待约 12 分 31 秒，Muse Glimmer 1.5 30B 约 29 分 43 秒。Muse 在严格格式交付上更稳，七道共同短题通过 12/14，Qwen4 通过 10/14。两套部署的量化、推测解码和 Gufo 版本不同。

## 阅读顺序

- [逐题对比与逐阶段原始指标](comparison.md) · [双模型逐轮对齐 CSV](comparison.csv)
- [Muse 完整报告](muse/REPORT.md) · [57 项与 8 个阶段明细](muse/逐题明细.md) · [完整 CSV](muse/metrics/all.csv)
- [Qwen4 对照组逐轮数据](qwen4/metrics/rounds.csv) · [格式诊断](qwen4/format-diagnostics.json)

|部署|正式请求|运行项|原始证据|
|---|---:|---:|---|
|Muse Glimmer 1.5 30B，Gufo 0.44.0，INT4 + DFlash2|163|57|[题库](muse/suite) · [主线题库](muse/main) · [结果](muse/results)|
|Qwen4-35B-A3B，Gufo 0.40.0，UD-Q4_K_XL + MTP|132|35|[题库](qwen4/suite) · [结果](qwen4/results)|

共同 35 项另展开 8 个长程阶段，合计 43 行。CSV 中 result_file 相对于各模型的 results 目录。两边各两次预检单列在 preflight。Muse 另有主线十题两轮和扩展 LC01 两轮，不并入同题统计。同文 LC01 的实际输入分别为 Muse 85,672 和 Qwen4 109,198 token。Muse 扩展版为 110,409 token，材料不同。

各目录保留原始回答、工具事件、工作区、评分和采样。freeze.json 记录当时配置及历史摘要，私有部署路径已替换，内网控制脚本和模型权重未发布。当前公开文件校验见 [SHA256.json](SHA256.json)。模型输出中的代码仅供审查。
