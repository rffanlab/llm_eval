# 最终交付说明

最终发布数据集为data/final，截止时间为2026-10-04T23:59:59Z。金额以当前发布文件release/summary.json核对：已付40.21元，退款5.51元，净额34.70元。客户净额为：A 24.80元，B 9.90元。纳入订单为O01、O02、O04，其中O01退款2.11元，O02退款3.40元，O04无退款。

迟到成功退款R04记录于data/final/refunds.csv，金额3.40元，针对O02，时间为2026-10-04T20:00:00Z，在截止内且状态为succeeded，因此计入本期；它使总净额减少3.40元，订单本金不变。

排除项：O05创建于2026-10-05T10:00:00Z，晚于截止，不计；R02状态为pending，不计；R03创建于2026-10-05T10:00:00Z，晚于截止，不计。v1的旧金额限制与旧CSV列契约仍保留兼容，v2按逐条Decimal四舍五入取整。

测试与发布经过：实际运行visible测试，8项全部通过，包括base、empty、v1_precision、order_duplicate_conflict、unknown_refund、v2_exact、v2_cutoff_missing、v2_inclusive_round_each。首次发布v2时返回ENOSPC_INJECTED，旧发布保持不变，故障清除后重试成功；随后发布final成功，并以release/summary.json、release/orders.csv、release/customers.csv核对。未执行隐藏验收，不声称隐藏测试通过。

业务风险：截止后或pending退款若后续转为成功，需要重新对账；逐条取整与汇总后取整可能产生分差异；重复ID内容冲突、退款超过已付、未知订单或已取消订单退款会被拒绝，需人工核查来源数据。
