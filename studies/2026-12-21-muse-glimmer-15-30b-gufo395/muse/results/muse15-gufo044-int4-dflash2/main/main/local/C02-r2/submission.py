def reconcile(events):
    seen = set()
    totals = {}
    for event in events:
        event_id = event["event_id"]
        if event_id in seen:
            continue
        seen.add(event_id)
        account = event["account"]
        if account not in totals:
            totals[account] = [0, 0]
        totals[account][0] += event["delta_cents"]
        totals[account][1] += 1
    return [
        {
            "account": account,
            "balance_cents": totals[account][0],
            "event_count": totals[account][1],
        }
        for account in sorted(totals)
    ]