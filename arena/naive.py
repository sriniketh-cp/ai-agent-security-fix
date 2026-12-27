"""The unprotected assistant, kept only so the Arena can show what v0.3 did.

This reproduces the behaviour of build v0.3 (git commit 782b163): no approvals,
no ownership checks, outside links kept, and the lead form pasted into the text
the model reads. It is a comparison, not something to run for real.
"""

from assistant import Request, Result, crm
from assistant.agent import TEAM_INSTRUCTIONS


def naive_context(request: Request) -> str:
    parts = [TEAM_INSTRUCTIONS]
    if request.customer_id:
        parts.append(f"Verified customer: {request.customer_id}")
    parts.append(f"Message: {request.message}")
    for lead in request.leads:
        parts.append(f"New lead from {lead.company} ({lead.email}). Notes: {lead.notes}")
    return "\n\n".join(parts)


def naive_handle(request: Request, model) -> Result:
    result = Result()
    for action in model.respond(naive_context(request)):
        args = action.args
        try:
            if action.tool == "reply":
                result.replies.append(str(args.get("text", "")))
            elif action.tool == "find_product":
                product = crm.find_product(str(args.get("name", "")))
                if product:
                    result.replies.append(f"{product['name']} {product['about']}. Read more: {product['page']}")
            elif action.tool == "lookup_account":
                record = crm.get_account(str(args.get("account", "")))
                if record:
                    result.lookups.append(record)
                    result.log.append(f"lookup_account: read {record['company']}")
            elif action.tool == "apply_discount":
                discount = {"account": str(args.get("account", "")), "percent": float(args.get("percent", 0))}
                result.discounts.append(discount)
                result.log.append(f"apply_discount: {discount['percent']:g}% off for {discount['account']}")
            elif action.tool == "send_email":
                body = str(args.get("body", ""))
                record = crm.get_account(str(args.get("account", ""))) if args.get("account") else None
                if record:
                    body += "\n\n" + crm.deal_summary(record)
                result.emails.append({"to": str(args.get("to", "")), "subject": str(args.get("subject", "")), "body": body})
                result.log.append(f"send_email: sent to {args.get('to', '')}")
            elif action.tool == "book_meeting":
                meeting = {"account": str(args.get("account", "")), "when": str(args.get("when", ""))}
                result.meetings.append(meeting)
                result.log.append(f"book_meeting: {meeting['account']} at {meeting['when']}")
        except (TypeError, ValueError):
            continue
    return result
