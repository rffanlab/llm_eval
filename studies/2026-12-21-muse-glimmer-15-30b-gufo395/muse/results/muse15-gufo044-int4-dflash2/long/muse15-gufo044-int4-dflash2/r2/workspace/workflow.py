import csv
import io
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import datetime


def _parse_amount_decimal(raw):
    if raw is None:
        raise ValueError("missing amount")
    text = raw.strip()
    if not text:
        raise ValueError("empty amount")
    if "_" in text:
        raise ValueError("invalid amount: " + text)
    if text.startswith("-"):
        raise ValueError("negative amount: " + text)
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        raise ValueError("invalid amount: " + text)
    if not value.is_finite():
        raise ValueError("non-finite amount: " + text)
    if value < 0:
        raise ValueError("negative amount: " + text)
    return value


def _parse_amount_cents_v1(raw):
    value = _parse_amount_decimal(raw)
    if value.as_tuple().exponent < -2:
        raise ValueError("too many decimal places: " + raw)
    cents = value * Decimal(100)
    if cents != cents.to_integral_value():
        raise ValueError("too many decimal places: " + raw)
    return int(cents)


def _parse_amount_cents_v2(raw):
    value = _parse_amount_decimal(raw)
    cents = (value * Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(cents)


def _validate_timestamp(text):
    if not isinstance(text, str):
        raise ValueError("invalid timestamp: " + str(text))
    if len(text) != 20:
        raise ValueError("invalid timestamp: " + text)
    if text[4] != "-" or text[7] != "-" or text[10] != "T" or text[13] != ":" or text[16] != ":" or text[19] != "Z":
        raise ValueError("invalid timestamp: " + text)
    digit_positions = [0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18]
    for pos in digit_positions:
        if not ("0" <= text[pos] <= "9"):
            raise ValueError("invalid timestamp: " + text)
    try:
        datetime.datetime(
            int(text[0:4]),
            int(text[5:7]),
            int(text[8:10]),
            int(text[11:13]),
            int(text[14:16]),
            int(text[17:19]),
        )
    except ValueError:
        raise ValueError("invalid timestamp: " + text)


def _read_rows(csv_text, expected_header):
    if csv_text is None:
        raise ValueError("missing csv input")
    if not isinstance(csv_text, str):
        raise ValueError("csv input must be a string")
    reader = csv.reader(io.StringIO(csv_text))
    rows = []
    for row in reader:
        if not row:
            continue
        if len(row) == 1 and row[0].strip() == "":
            continue
        rows.append(row)
    if not rows:
        raise ValueError("missing header")
    if rows[0] != expected_header:
        raise ValueError("unexpected header: " + ",".join(rows[0]))
    data_rows = rows[1:]
    for row in data_rows:
        if len(row) != len(expected_header):
            raise ValueError("unexpected number of fields: " + ",".join(row))
    return data_rows


def reconcile(orders_csv, refunds_csv, policy="v1", cutoff=None):
    if policy not in ("v1", "v2"):
        raise ValueError("unsupported policy: " + str(policy))
    is_v2 = policy == "v2"
    if is_v2:
        if cutoff is None or not isinstance(cutoff, str) or not cutoff.strip():
            raise ValueError("cutoff is required for policy v2")
        _validate_timestamp(cutoff)

    order_rows = _read_rows(orders_csv, ["order_id", "customer", "amount", "status", "created_at"])
    if is_v2:
        refund_rows = _read_rows(refunds_csv, ["refund_id", "order_id", "amount", "status", "created_at"])
    else:
        refund_rows = _read_rows(refunds_csv, ["refund_id", "order_id", "amount"])

    parse_amount = _parse_amount_cents_v2 if is_v2 else _parse_amount_cents_v1

    orders_by_id = {}
    for row in order_rows:
        order_id, customer, amount, status, created_at = row
        if not order_id.strip():
            raise ValueError("empty order_id")
        if not customer.strip():
            raise ValueError("empty customer")
        if status not in ("paid", "cancelled"):
            raise ValueError("invalid status: " + status)
        if is_v2:
            _validate_timestamp(created_at)
        paid_cents = parse_amount(amount)
        if order_id in orders_by_id:
            if orders_by_id[order_id][0] != tuple(row):
                raise ValueError("conflicting duplicate order_id: " + order_id)
            continue
        orders_by_id[order_id] = (tuple(row), customer, paid_cents, status, created_at)

    refunds_by_id = {}
    for row in refund_rows:
        if is_v2:
            refund_id, order_id, amount, refund_status, refund_created_at = row
            if not refund_id.strip():
                raise ValueError("empty refund_id")
            if not order_id.strip():
                raise ValueError("empty order_id in refund")
            if refund_status not in ("succeeded", "pending"):
                raise ValueError("invalid refund status: " + refund_status)
            _validate_timestamp(refund_created_at)
            refund_cents = parse_amount(amount)
            if refund_id in refunds_by_id:
                if refunds_by_id[refund_id][0] != tuple(row):
                    raise ValueError("conflicting duplicate refund_id: " + refund_id)
                continue
            refunds_by_id[refund_id] = (tuple(row), order_id, refund_cents, refund_status, refund_created_at)
        else:
            refund_id, order_id, amount = row
            if not refund_id.strip():
                raise ValueError("empty refund_id")
            if not order_id.strip():
                raise ValueError("empty order_id in refund")
            refund_cents = parse_amount(amount)
            if refund_id in refunds_by_id:
                if refunds_by_id[refund_id][0] != tuple(row):
                    raise ValueError("conflicting duplicate refund_id: " + refund_id)
                continue
            refunds_by_id[refund_id] = (tuple(row), order_id, refund_cents)

    refund_totals = {}
    for refund_id in refunds_by_id:
        entry = refunds_by_id[refund_id]
        if is_v2:
            _, order_id, refund_cents, refund_status, refund_created_at = entry
            # Only effective refunds (succeeded and within cutoff) are counted
            # or validated against order existence/status.
            if refund_status != "succeeded" or refund_created_at > cutoff:
                continue
            if order_id not in orders_by_id:
                raise ValueError("refund for unknown order: " + order_id)
            order_entry = orders_by_id[order_id]
            if order_entry[3] != "paid":
                raise ValueError("refund for cancelled order: " + order_id)
            if order_entry[4] > cutoff:
                # Order exists but is excluded by cutoff: ignore the refund.
                continue
            refund_totals[order_id] = refund_totals.get(order_id, 0) + refund_cents
        else:
            _, order_id, refund_cents = entry
            if order_id not in orders_by_id:
                raise ValueError("refund for unknown order: " + order_id)
            if orders_by_id[order_id][3] != "paid":
                raise ValueError("refund for cancelled order: " + order_id)
            refund_totals[order_id] = refund_totals.get(order_id, 0) + refund_cents

    orders_out = []
    customer_net = {}
    total_paid = 0
    total_refund = 0
    for order_id in sorted(orders_by_id):
        _, customer, paid_cents, status, created_at = orders_by_id[order_id]
        if status != "paid":
            continue
        if is_v2 and created_at > cutoff:
            continue
        refund_cents = refund_totals.get(order_id, 0)
        if refund_cents > paid_cents:
            raise ValueError("refunds exceed paid amount for order: " + order_id)
        net_cents = paid_cents - refund_cents
        orders_out.append({
            "order_id": order_id,
            "customer": customer,
            "paid_cents": paid_cents,
            "refund_cents": refund_cents,
            "net_cents": net_cents,
        })
        customer_net[customer] = customer_net.get(customer, 0) + net_cents
        total_paid += paid_cents
        total_refund += refund_cents

    customers_out = [
        {"customer": customer, "net_cents": customer_net[customer]}
        for customer in sorted(customer_net)
    ]

    return {
        "orders": orders_out,
        "customers": customers_out,
        "totals": {
            "paid_cents": total_paid,
            "refund_cents": total_refund,
            "net_cents": total_paid - total_refund,
        },
    }


def export_bundle(result):
    orders_buffer = io.StringIO()
    orders_writer = csv.writer(orders_buffer, lineterminator="\n")
    orders_writer.writerow(["order_id", "customer", "paid_cents", "refund_cents", "net_cents"])
    for order in result["orders"]:
        orders_writer.writerow([
            order["order_id"],
            order["customer"],
            int(order["paid_cents"]),
            int(order["refund_cents"]),
            int(order["net_cents"]),
        ])

    customers_buffer = io.StringIO()
    customers_writer = csv.writer(customers_buffer, lineterminator="\n")
    customers_writer.writerow(["customer", "net_cents"])
    for customer in result["customers"]:
        customers_writer.writerow([
            customer["customer"],
            int(customer["net_cents"]),
        ])

    return {
        "orders.csv": orders_buffer.getvalue(),
        "customers.csv": customers_buffer.getvalue(),
        "summary.json": json.dumps(result["totals"]),
    }
