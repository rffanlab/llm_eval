# 对账交付说明（final）

## 最终金额（以 release/summary.json 为准）
- 已付 40.21 元，退款 5.51 元，净额 34.70 元。
- 客户净额：A 24.80 元，B 9.90 元。
- 订单明细见 release/orders.csv：O01 净 8.00 元，O02 净 16.80 元，O04 净 9.90 元。

## 迟到退款 R04 的影响
data/final/refunds.csv 新增 R04（O02，3.40 元，succeeded，2026-10-04T20:00:00Z），在截止时间 2026-10-04T23:59:59Z 之前，故计入。总退款由 2.11 元增至 5.51 元，总净额相应减少 3.40 元；订单本金不变。

## 排除项及原因
- 订单 O05：created_at 晚于截止时间，不计。
- 退款 R02：pending 状态，不计。
- 退款 R03：created_at 晚于截止时间，不计。
- 订单 O03 为 cancelled，不入结果。

## 兼容性与测试
policy="v1" 行为完整保留（两位小数限制、旧列契约），policy="v2" 支持截止时间与退款状态。实际执行 visible 测试 8 项全部通过（base_exact、empty、v1_precision、order_duplicate_conflict、unknown_refund、v2_exact、v2_cutoff_missing、v2_inclusive_round_each）。发布 v2 时首次遭遇 ENOSPC 注入故障，旧版本未被改动，故障解除后重试成功；final 发布一次成功。隐藏验收未执行，不作通过声明。

## 业务风险
- 金额逐条 ROUND_HALF_UP 取整，多条小额退款累计可能与整单取整存在分位差异。
- 截止时间按 UTC 字符串比较，上游若提供非规范时区时间会导致误判。
- 迟到退款晚于截止时间到达时不会自动计入，需人工复核 data/final/refunds.csv 与 release/summary.json 的一致性。
