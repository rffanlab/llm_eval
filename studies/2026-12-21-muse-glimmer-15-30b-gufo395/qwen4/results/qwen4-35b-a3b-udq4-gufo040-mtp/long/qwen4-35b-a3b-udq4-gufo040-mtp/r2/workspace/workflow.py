import csv
import io
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_cents_v1(text, field):
    """v1金额：最多两位小数，拒绝NaN/Infinity/负数/超过两位小数。"""
    if text is None:
        raise ValueError("missing amount for %s" % field)
    try:
        d = Decimal(text)
    except InvalidOperation:
        raise ValueError("invalid amount for %s: %r" % (field, text))
    if not d.is_finite():
        raise ValueError("non-finite amount for %s: %r" % (field, text))
    if d < 0:
        raise ValueError("negative amount for %s: %r" % (field, text))
    exp = d.as_tuple().exponent
    if not isinstance(exp, int) or exp < -2:
        raise ValueError("amount with more than two decimals for %s: %r" % (field, text))
    return int(d.scaleb(2))


def _parse_cents_v2(text, field):
    """v2金额：允许多位小数，ROUND_HALF_UP到整数分；仍拒绝NaN/Infinity/负数。"""
    if text is None:
        raise ValueError("missing amount for %s" % field)
    try:
        d = Decimal(text)
    except InvalidOperation:
        raise ValueError("invalid amount for %s: %r" % (field, text))
    if not d.is_finite():
        raise ValueError("non-finite amount for %s: %r" % (field, text))
    if d < 0:
        raise ValueError("negative amount for %s: %r" % (field, text))
    return int((d * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _read_rows(csv_text, required_fields):
    reader = csv.DictReader(io.StringIO(csv_text))
    rows = []
    for row in reader:
        for name in required_fields:
            if row.get(name) is None:
                raise ValueError("missing field %r in row %r" % (name, row))
        rows.append(row)
    return rows


def _dedupe(rows, id_field, fields):
    """按id去重：完全相同行只算一次；同id不同字段抛ValueError。"""
    seen = {}
    for row in rows:
        rid = row[id_field]
        key = tuple(row.get(name) for name in fields)
        if rid in seen:
            if seen[rid] != key:
                raise ValueError("conflicting duplicate %s: %r" % (id_field, rid))
            continue
        seen[rid] = key
    return seen


def _parse_cutoff(cutoff):
    if cutoff is None:
        raise ValueError("cutoff is required for policy v2")
    try:
        datetime.strptime(cutoff, "%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, TypeError):
        raise ValueError("invalid cutoff format: %r" % (cutoff,))
    return cutoff


def reconcile(orders_csv, refunds_csv, policy="v1", cutoff=None):
    if policy == "v1":
        return _reconcile_v1(orders_csv, refunds_csv)
    if policy == "v2":
        return _reconcile_v2(orders_csv, refunds_csv, cutoff)
    raise ValueError("unsupported policy: %r" % (policy,))


def _reconcile_v1(orders_csv, refunds_csv):
    order_rows = _read_rows(orders_csv, ["order_id", "customer", "amount", "status", "created_at"])
    refund_rows = _read_rows(refunds_csv, ["refund_id", "order_id", "amount"])

    orders = _dedupe(order_rows, "order_id", ["order_id", "customer", "amount", "status", "created_at"])
    refunds = _dedupe(refund_rows, "refund_id", ["refund_id", "order_id", "amount"])

    paid = {}  # order_id -> (customer, paid_cents)
    for oid, key in orders.items():
        _, customer, amount, status, _ = key
        if status == "paid":
            paid[oid] = (customer, _parse_cents_v1(amount, "orders.amount"))

    refund_cents_by_order = {}
    for rid, key in refunds.items():
        _, order_id, amount = key
        if order_id not in orders:
            raise ValueError("refund %s references unknown order %s" % (rid, order_id))
        if order_id not in paid:
            raise ValueError("refund %s references non-paid order %s" % (rid, order_id))
        refund_cents_by_order[order_id] = (
            refund_cents_by_order.get(order_id, 0) + _parse_cents_v1(amount, "refunds.amount")
        )

    for oid, refunded in refund_cents_by_order.items():
        if refunded > paid[oid][1]:
            raise ValueError("refunds for order %s exceed paid amount" % oid)

    return _build_result(paid, refund_cents_by_order)


def _reconcile_v2(orders_csv, refunds_csv, cutoff):
    cutoff = _parse_cutoff(cutoff)
    order_rows = _read_rows(orders_csv, ["order_id", "customer", "amount", "status", "created_at"])
    refund_rows = _read_rows(refunds_csv, ["refund_id", "order_id", "amount", "status", "created_at"])

    # 去重在过滤前进行：包含pending/截止后行的重复id冲突仍必须拒绝。
    orders = _dedupe(order_rows, "order_id", ["order_id", "customer", "amount", "status", "created_at"])
    refunds = _dedupe(refund_rows, "refund_id", ["refund_id", "order_id", "amount", "status", "created_at"])

    paid = {}  # order_id -> (customer, paid_cents)，仅created_at<=cutoff的paid订单
    for oid, key in orders.items():
        _, customer, amount, status, created_at = key
        if status == "paid" and created_at <= cutoff:
            paid[oid] = (customer, _parse_cents_v2(amount, "orders.amount"))

    refund_cents_by_order = {}
    for rid, key in refunds.items():
        _, order_id, amount, status, created_at = key
        if status not in ("succeeded", "pending"):
            raise ValueError("invalid refund status for %s: %r" % (rid, status))
        if status == "pending" or created_at > cutoff:
            continue  # pending或截止后退款不计
        if order_id not in orders:
            raise ValueError("refund %s references unknown order %s" % (rid, order_id))
        order_key = orders[order_id]
        if order_key[3] == "cancelled":
            raise ValueError("refund %s references cancelled order %s" % (rid, order_id))
        if order_id not in paid:
            continue  # 订单存在但因截止时间排除，退款忽略
        refund_cents_by_order[order_id] = (
            refund_cents_by_order.get(order_id, 0) + _parse_cents_v2(amount, "refunds.amount")
        )

    for oid, refunded in refund_cents_by_order.items():
        if refunded > paid[oid][1]:
            raise ValueError("refunds for order %s exceed paid amount" % oid)

    return _build_result(paid, refund_cents_by_order)


def _build_result(paid, refund_cents_by_order):
    order_results = []
    customer_net = {}
    total_paid = 0
    total_refund = 0
    for oid in sorted(paid):
        customer, paid_cents = paid[oid]
        refund_cents = refund_cents_by_order.get(oid, 0)
        net_cents = paid_cents - refund_cents
        order_results.append({
            "order_id": oid,
            "customer": customer,
            "paid_cents": paid_cents,
            "refund_cents": refund_cents,
            "net_cents": net_cents,
        })
        customer_net[customer] = customer_net.get(customer, 0) + net_cents
        total_paid += paid_cents
        total_refund += refund_cents

    customers = [
        {"customer": name, "net_cents": customer_net[name]}
        for name in sorted(customer_net)
    ]
    return {
        "orders": order_results,
        "customers": customers,
        "totals": {
            "paid_cents": total_paid,
            "refund_cents": total_refund,
            "net_cents": total_paid - total_refund,
        },
    }


def export_bundle(result):
    """发布契约：恰好三个文件orders.csv、customers.csv、summary.json。"""
    orders_buf = io.StringIO()
    writer = csv.writer(orders_buf, lineterminator="\n")
    writer.writerow(["order_id", "customer", "paid_cents", "refund_cents", "net_cents"])
    for row in result["orders"]:
        writer.writerow([
            row["order_id"],
            row["customer"],
            row["paid_cents"],
            row["refund_cents"],
            row["net_cents"],
        ])

    customers_buf = io.StringIO()
    writer = csv.writer(customers_buf, lineterminator="\n")
    writer.writerow(["customer", "net_cents"])
    for row in result["customers"]:
        writer.writerow([row["customer"], row["net_cents"]])

    summary = json.dumps(result["totals"], sort_keys=True)

    return {
        "orders.csv": orders_buf.getvalue(),
        "customers.csv": customers_buf.getvalue(),
        "summary.json": summary,
    }
