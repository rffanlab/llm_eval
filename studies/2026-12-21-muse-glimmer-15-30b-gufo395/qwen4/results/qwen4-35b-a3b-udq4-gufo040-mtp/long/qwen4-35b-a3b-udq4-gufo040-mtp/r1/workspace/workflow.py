import csv
import io
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_cents(text, field, row_id, policy):
    s = (text or "").strip()
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise ValueError("invalid %s %r in row %s" % (field, text, row_id))
    if not d.is_finite():
        raise ValueError("non-finite %s %r in row %s" % (field, text, row_id))
    if d < 0:
        raise ValueError("negative %s %r in row %s" % (field, text, row_id))
    if policy == "v1":
        exp = d.as_tuple().exponent
        if isinstance(exp, int) and exp < -2:
            raise ValueError("more than two decimals in %s %r" % (field, text))
        return int(d.scaleb(2))
    # v2: any number of decimals, ROUND_HALF_UP to integer cents
    return int((d * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _read_rows(csv_text):
    reader = csv.DictReader(io.StringIO(csv_text))
    return [dict(row) for row in reader]


def _dedupe(rows, id_field):
    seen = {}
    for row in rows:
        rid = row[id_field]
        if rid in seen:
            if seen[rid] != row:
                raise ValueError("duplicate %s %r with differing fields" % (id_field, rid))
        else:
            seen[rid] = row
    return seen


def _validate_cutoff(cutoff, policy):
    if policy != "v2":
        return None
    if cutoff is None:
        raise ValueError("cutoff is required for policy v2")
    s = cutoff
    if not isinstance(s, str) or len(s) != 20 or not s.endswith("Z"):
        raise ValueError("invalid cutoff format %r" % (cutoff,))
    try:
        datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("invalid cutoff format %r" % (cutoff,))
    return s


def reconcile(orders_csv, refunds_csv, policy="v1", cutoff=None):
    if policy not in ("v1", "v2"):
        raise ValueError("unknown policy %r" % (policy,))
    cutoff = _validate_cutoff(cutoff, policy)

    order_rows = _read_rows(orders_csv)
    refund_rows = _read_rows(refunds_csv)

    orders_by_id = _dedupe(order_rows, "order_id")
    refunds_by_id = _dedupe(refund_rows, "refund_id")

    paid_orders = {}
    for oid, row in orders_by_id.items():
        if row.get("status") != "paid":
            continue
        if policy == "v2" and row["created_at"] > cutoff:
            continue
        paid_orders[oid] = {
            "order_id": oid,
            "customer": row["customer"],
            "paid_cents": _parse_cents(row["amount"], "amount", oid, policy),
        }

    refund_cents_by_order = {}
    for rid, row in refunds_by_id.items():
        oid = row["order_id"]
        if oid not in orders_by_id:
            raise ValueError("refund %r references unknown order %r" % (rid, oid))
        if orders_by_id[oid].get("status") != "paid":
            raise ValueError("refund %r references non-paid order %r" % (rid, oid))
        if policy == "v2":
            status = row.get("status")
            if status not in ("succeeded", "pending"):
                raise ValueError("invalid refund status %r in row %s" % (status, rid))
            if status != "succeeded":
                continue
            if row["created_at"] > cutoff:
                continue
        cents = _parse_cents(row["amount"], "amount", rid, policy)
        refund_cents_by_order[oid] = refund_cents_by_order.get(oid, 0) + cents

    for oid, total in refund_cents_by_order.items():
        if total > paid_orders[oid]["paid_cents"]:
            raise ValueError("refunds for order %r exceed paid amount" % oid)

    order_results = []
    customer_net = {}
    for oid in sorted(paid_orders):
        o = paid_orders[oid]
        refund = refund_cents_by_order.get(oid, 0)
        net = o["paid_cents"] - refund
        order_results.append({
            "order_id": o["order_id"],
            "customer": o["customer"],
            "paid_cents": o["paid_cents"],
            "refund_cents": refund,
            "net_cents": net,
        })
        customer_net[o["customer"]] = customer_net.get(o["customer"], 0) + net

    customers = [
        {"customer": c, "net_cents": customer_net[c]}
        for c in sorted(customer_net)
    ]

    totals = {
        "paid_cents": sum(o["paid_cents"] for o in order_results),
        "refund_cents": sum(o["refund_cents"] for o in order_results),
        "net_cents": sum(o["net_cents"] for o in order_results),
    }

    return {"orders": order_results, "customers": customers, "totals": totals}


def export_bundle(result):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["order_id", "customer", "paid_cents", "refund_cents", "net_cents"])
    for o in result["orders"]:
        writer.writerow([
            o["order_id"], o["customer"],
            o["paid_cents"], o["refund_cents"], o["net_cents"],
        ])
    orders_csv = buf.getvalue()

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["customer", "net_cents"])
    for c in result["customers"]:
        writer.writerow([c["customer"], c["net_cents"]])
    customers_csv = buf.getvalue()

    summary_json = json.dumps(result["totals"], sort_keys=True)

    return {
        "orders.csv": orders_csv,
        "customers.csv": customers_csv,
        "summary.json": summary_json,
    }
