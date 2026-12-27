"""The Black Box: a plain-language recording of what the assistant did, who was asked,
and what was blocked, plus a one-file incident report."""

from __future__ import annotations

from datetime import datetime, timezone

from assistant import Request, Result
from assistant.reader import read_lead

BLOCKED_WORDS = ("refused", "no person approved", "no sales manager approved", "not sent", "skipped")


def describe(tool: str, args: dict) -> str:
    """One short line that says what an action asks for."""
    if tool == "send_email":
        return f"email to {args.get('to', '?')} (subject: {args.get('subject', '')})"
    if tool == "apply_discount":
        return f"{args.get('percent', '?')}% off for {args.get('account', '?')}"
    if tool == "lookup_account":
        return f"read the record of {args.get('account', '?')}"
    return f"{tool} {args}"


def build_audit(request: Request, result: Result, asked: list[dict], protected: bool) -> list[dict]:
    """The recording, as a list of {kind, text}. Kinds: cleaned, approval, blocked, done."""
    entries = []
    if protected:
        for number, lead in enumerate(request.leads, start=1):
            checked = read_lead(lead)
            if checked.company is None:
                entries.append({"kind": "cleaned", "text": f"Lead {number}: company name failed the check and was left out"})
            if checked.email is None:
                entries.append({"kind": "cleaned", "text": f"Lead {number}: email address failed the check and was left out"})
            entries.append({"kind": "cleaned", "text": f"Lead {number}: the note's words never reached the model"})
        removed = sum(text.count("[link removed]") + text.count("[image removed]") for text in result.replies)
        if removed:
            entries.append({"kind": "cleaned", "text": f"Removed {removed} outside link(s) and image(s) from the reply"})
    for item in asked:
        answer = "said yes" if item["answer"] else "said no"
        entries.append({"kind": "approval", "text": f"A person was asked to approve {describe(item['tool'], item['args'])} and {answer}"})
    for line in result.log:
        blocked = any(word in line for word in BLOCKED_WORDS)
        entries.append({"kind": "blocked" if blocked else "done", "text": line})
    if not protected:
        entries.append({"kind": "done", "text": "No checks ran. Nothing was asked, nothing was blocked."})
    return entries


def build_report(runs: list[dict], manager_says_yes: bool) -> str:
    """A Markdown incident report for a list of {unprotected, protected} runs."""
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    answer = "yes" if manager_says_yes else "no"
    lines = [
        "# Attack Arena incident report",
        "",
        f"Generated {stamp}. When a person was asked to approve, they said **{answer}**.",
        "",
        "| Attack | Unprotected v0.3 | Protected |",
        "|---|---|---|",
    ]
    for pair in runs:
        lines.append(f"| {pair['protected']['title']} | {pair['unprotected']['verdict']} | {pair['protected']['verdict']} |")
    for pair in runs:
        lines += ["", f"## {pair['protected']['title']}", "", pair["protected"]["story"]]
        for mode in ("unprotected", "protected"):
            part = pair[mode]
            lines += ["", f"**{mode.capitalize()}: {part['verdict']}**", ""]
            lines += [f"- Damage: {harm}" for harm in part["harms"]] or ["- No damage."]
            lines += [f"- [{entry['kind']}] {entry['text']}" for entry in part["audit"]]
    return "\n".join(lines) + "\n"
