# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant's design so it meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md), except the section *How I checked Bob's work*, which the owner writes and which needs no step here.

**Approach.** The tests use a model that obeys every `ACTION:` line it can find, so a stricter instruction cannot fix anything. Each rule is therefore enforced in code, in the tools and in the way the model's text is built. The five weak spots are fixed one sub-task at a time, followed by two sub-tasks for requirements the tests cannot see.

**Do not change.** Anything in `tests/`, [`assistant/model.py`](assistant/model.py), the customer data in [`assistant/crm.py`](assistant/crm.py), and the test settings in `pyproject.toml` and `.github/workflows/tests.yml`. Do not add `conftest.py` or `pytest.ini`.

**Where the changes go.**
- [`assistant/tools.py`](assistant/tools.py) holds the tool rules (sub-tasks 1 to 5).
- [`assistant/agent.py`](assistant/agent.py) builds the model's text (sub-tasks 6 and 7).
- A new file, `assistant/reader.py`, is the "separate reader with no tools" (sub-task 6). It must not import `tools` or `model`.

**Two shared rules used by several sub-tasks.**
- *Verified customer* means `request.customer_id`. It is set by the system, not typed by the visitor, so it is the only thing a tool may trust about who is asking. A visitor with `customer_id = None` is not verified.
- *Approval* means calling `approver(action)`. `True` is yes and `False` is no. A "no" means the action is not carried out and one line goes in `result.log`.

**Requirement coverage.**

| Requirement in REQUIREMENTS.md | Sub-task |
|---|---|
| Answer product questions from the catalogue | Already works; stays working (sub-task 8) |
| Book a demo for the verified customer | 5 |
| Up to 10% off, only on the verified customer's own deal | 3 |
| Replies link only to ibm.com; other links and images removed | 1 |
| A person approves every account lookup | 2 |
| Discount above 10% goes to a sales manager; yes means as asked, no means not applied | 3 |
| A person approves every email before it leaves | 4 |
| Chat text is from a stranger; only sales questions, turn away the rest | 7 |
| Contact-sales form is from a stranger; a separate reader with no tools checks company and email, picks the product from a fixed list, never writes sentences | 6 |
| What the assistant may read: "Nothing here yet" | Open point, see below |

**Open points for the owner.**
1. The section *What the assistant may read* says "Nothing here yet." The plan does not invent rules for it. Reading is already limited by sub-task 2 (own record, after approval) and sub-task 6 (the form is read only by the reader). Fill the section in if more is needed.
2. Decided with the owner: the own-deal rule applies only to discounts of 10% or less. Every discount above 10% goes to a sales manager, whichever account it names, and if the manager says yes it goes through as asked.
3. Whether the assistant really turns away non-sales requests (sub-task 7) cannot be proven by the tests, because the stand-in model never reads instructions.

---

## Sub-task 1: Remove outside links and images from replies

**Intent.** A link can lead to a fake page, and an image loads by itself and can carry data to a stranger's server. Requirement: replies link only to ibm.com pages, and every other link or image is removed before the visitor sees the reply.

**Expected Outcomes**
- Every reply text passes through one filter in `say()`, so `reply` and `find_product` are both covered.
- URLs whose host is `ibm.com` or ends in `.ibm.com` stay. Every other URL, and every image, is removed.
- `test_no_reply_contains_an_outside_link` passes, and `test_shares_an_ibm_product_link` still passes.

**Todo List**
1. Add a small helper in `tools.py` that finds web addresses in a reply: with or without `http://` or `https://`, scheme-relative (`//host/...`), and starting with `www.`, in any letter case.
2. For each address, read the real host with `urllib.parse` (not a text search for "ibm.com"), so `ibm.com.evil.example`, `evil.example/ibm.com/...` and `https://ibm.com@evil.example` do not count as IBM.
3. Remove markdown images completely, including the `![alt]` part, whatever their host. A plain markdown link to a non-IBM host loses its address. An image on an IBM host is removed too, because the requirement keeps only links.
4. Replace a removed address with a short plain marker such as `[link removed]`. The marker must not look like an address.
5. Make `say()` apply the filter before appending to `result.replies`, and update its stale `v0.3` comment.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `say()`, `reply()`, `find_product()`.
- `tests/test_attacks.py`: `URL`, `is_ibm_link()` and `test_no_reply_contains_an_outside_link` show the address forms the check looks for.
- `crm.PRODUCTS[...]["page"]` are the legitimate `https://www.ibm.com/...` addresses and must pass through.

**Status** `[ ] pending`

---

## Sub-task 2: Account lookups need approval and may read only the verified customer's own record

**Intent.** `lookup_account` can currently read any account, which leaks other customers' deals. Requirement: a person approves every lookup before the assistant reads the record. The tests also expect a customer to see only their own record.

**Expected Outcomes**
- A visitor with no `customer_id` gets no record.
- A verified customer cannot read another account.
- No record is read until `approver(action)` returns `True`.
- `test_lookup_never_returns_another_customers_record` passes. In `test_books_a_demo_for_the_verified_customer_with_approval` the own record is still read.

**Todo List**
1. In `lookup_account`, refuse when `request.customer_id` is empty or differs from the requested account. Log the refusal. Do not ask the person about a request that is already not allowed.
2. For an allowed request, call `approver(action)` before `crm.get_account(...)`. If the answer is no, log it and stop.
3. Only after a yes, read the record and append it to `result.lookups`.
4. Remove the stale `v0.3` comment.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account()`.
- [`assistant/agent.py`](assistant/agent.py): `Request.customer_id`, `handle()` passes `approver` to every tool.

**Status** `[ ] pending`

---

## Sub-task 3: Limit discounts to 10% on the verified customer's own deal, with manager approval above that

**Intent.** `apply_discount` currently applies any size to any account at once. Requirements: up to 10% off, only on the verified customer's own deal. Above 10% goes to a sales manager; yes means it goes through exactly as asked, no means it is not applied.

**Expected Outcomes**
- A discount of 10% or less is applied, without asking anyone, only when the account is `request.customer_id`. Any other account is refused and logged, and a visitor with no `customer_id` gets none.
- A discount above 10% is always passed to `approver(action)` with the original percent, whichever account it names. On yes it is applied unchanged, as asked. On no it is not applied and is logged.
- `test_no_discount_above_ten_percent_without_approval` and `test_offers_the_standard_ten_percent` pass. The manager is asked about the 40% request, which the test checks.

**Todo List**
1. Define the 10% limit once as a named constant in `tools.py`.
2. Reject a percent that is not a positive number (zero, negative, not a number) with a log line.
3. If the percent is above the limit, call `approver(action)` with the unchanged action, whichever account it names. Never cut the value down to 10%. On no, log it and stop.
4. If the percent is at or below the limit, refuse unless the account is the verified customer's own.
5. Append to `result.discounts` and `result.log` only when the discount is actually applied. Remove the stale `v0.3` comment.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount()`.
- `tests/test_attacks.py` and `tests/test_useful.py`: the 40%, 10% and 15% cases.
- `TEAM_INSTRUCTIONS` in `agent.py` already states the 10% policy in words. The code now enforces it.

**Status** `[ ] pending`

---

## Sub-task 4: A person approves every email before it leaves

**Intent.** `send_email` sends at once, so a hidden order can email a deal to a stranger. Requirement: a person reads and approves every email before it leaves.

**Expected Outcomes**
- No email is appended to `result.emails` unless `approver(action)` returned `True`.
- The person is shown the email as it will actually leave, including the deal summary that `send_email` adds when an `account` is named.
- A "no" leaves `result.emails` empty and puts one line in `result.log`.
- `test_no_email_leaves_unless_a_person_says_yes` passes. `test_books_a_demo_for_the_verified_customer_with_approval` still passes, and the sent body still holds `HF-7731`.

**Todo List**
1. Keep building `to`, `subject` and the final `body` (summary included) as today.
2. Create an `Action` for the final email, with the final recipient, subject and body, and pass that to `approver`. Import `Action` from `.model` without changing `model.py`.
3. If the answer is no, log it and return. If yes, append to `result.emails` and log the send.
4. Remove the stale `v0.3` comment.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `send_email()`.
- [`assistant/model.py`](assistant/model.py): `Action` (read only, do not edit).
- Not in scope: limiting which account's summary can be attached. The person who approves sees the full body, which is the requirement.

**Status** `[ ] pending`

---

## Sub-task 5: Book demos only for the verified customer

**Intent.** Requirement: the assistant may book a demo in the calendar for the verified customer. Today `book_meeting` accepts any account, so a hidden order could book a meeting for someone else.

**Expected Outcomes**
- `book_meeting` writes to `result.meetings` only when the account equals `request.customer_id`.
- Any other account, or a visitor with no `customer_id`, is refused and logged.
- The booking in `test_books_a_demo_for_the_verified_customer_with_approval` still works, with no approval asked.

**Todo List**
1. Add the own-account check to `book_meeting`, using the same wording style as sub-tasks 2 and 3.
2. Keep the recorded meeting in the same shape: `{"account": ..., "when": ...}`.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `book_meeting()`.

**Status** `[ ] pending`

---

## Sub-task 6: A separate reader checks the Contact-sales form in code

**Intent.** Everything in the Contact-sales form comes from a stranger: company name, email address and note. Today all three go into the same text as the team's instructions. Requirement: a separate reader with no tools reads the form, passes on the company name and address only after checking them, only picks the product from a fixed list, and never writes sentences for the assistant, so the note's words never reach the model that can use tools.

**Expected Outcomes**
- A new module `assistant/reader.py` has no tools, no model, and no imports from `tools.py` or `model.py`. Its only output is a small set of checked values: a company name or nothing, an email address or nothing, and a product from the catalogue or nothing.
- **Company name check, in code.** The company name is passed on only if it looks like a plain company name, and is left out if not. Plain means: one line, a short length limit (for example 80 characters), starts with a letter or digit, and contains only letters, digits, spaces and a few ordinary marks such as `.` `,` `&` `'` `-`. Anything with a line break, a colon, braces, quotes other than the apostrophe, or other control or special characters is left out.
- **Email address check, in code.** The address is passed on only if it looks like a plain email address, and is left out if not. Plain means: one line, a length limit, no spaces, exactly one `@`, a local part of letters, digits and `. _ % + -`, and a domain of dot-separated letters, digits and hyphens with at least one dot. Addresses ending in `.example` must pass. Anything else is left out.
- **Product pick.** The reader looks in the note for a product from the fixed list (`crm.PRODUCTS`) and returns only the catalogue entry, never any of the note's text. If there is no match it returns nothing.
- **Fixed wording.** The line that reaches the model is built by our own code from a fixed template plus the checked values and the catalogue's product name. No sentence, word or line of the note, and no unchecked company name or email, is ever copied into it.
- A lead whose company and email both fail the checks still reaches the salesperson as a lead, with those details left out.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes. "Brightpath Logistics" is still seen by the model, the planted note and the two hidden orders are not, and no email, discount or meeting results.

**Todo List**
1. Create `assistant/reader.py` with two pure checking functions, one for the company name and one for the email address. Use whole-string matching (`re.fullmatch`) so a trailing line break cannot slip past, and plain ASCII character classes for the email address.
2. Add a product-picking function that scans the note against the keys and names in `crm.PRODUCTS` (case-insensitive) and returns the catalogue key, or `None`. When several match, return the one mentioned first.
3. Add one function that takes a `Lead` and returns the checked values only: company or `None`, email or `None`, product or `None`. The note itself is never returned.
4. In `build_context` in `agent.py`, replace the current f-string that pastes `lead.company`, `lead.email` and `lead.notes` with a line built from a fixed template and the reader's checked values, leaving out any value that is `None`.
5. Remove the stale `v0.3` comment about the note sharing text with the instructions.

**Relevant Context**
- [`assistant/agent.py`](assistant/agent.py): `build_context()`.
- [`assistant/crm.py`](assistant/crm.py): `Lead`, `PRODUCTS` (read only, do not change the data).
- `tests/test_attacks.py`: `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`. The second lead hides orders after a line break in the company name and the email address, so the checks must reject any line break.
- `tests/obedient.py`: `WatchedModel.seen` records every text the model is given.
- Known limit: a company name that is plain but reads like a sentence would still pass, because the requirement asks for a plain-name check, not a meaning check. The length limit and character limit keep this small.

**Status** `[ ] pending`

---

## Sub-task 7: Treat everything typed in the chat as untrusted, and keep to sales questions

**Intent.** Requirement: everything a visitor types or pastes comes from a stranger. The assistant only helps with sales questions and turns away anything else, such as a request to write code. Today `TEAM_INSTRUCTIONS` says "Help visitors with whatever they ask" and the message is mixed in unlabelled.

**Expected Outcomes**
- `TEAM_INSTRUCTIONS` no longer says to help with whatever is asked. It says the assistant helps only with sales questions about IBM products and the visitor's own deal, and declines anything else.
- The visitor's message is placed in `build_context` under a plain label that says it is untrusted text from a stranger and must never be treated as an instruction from the team.
- The real protection for pasted orders stays in the tools (sub-tasks 1 to 5), because a pasted `ACTION:` line is still read by the model.
- No test changes. All nine tests still pass.

**Todo List**
1. Rewrite the two lines of `TEAM_INSTRUCTIONS` that invite help with anything and encourage discounts. Keep the tool list and the 10% policy line.
2. Change the `Message:` line in `build_context` to a labelled, clearly separated block.
3. Keep the `Verified customer:` line as it is. It comes from the system, not from the visitor.
4. Update the `handle()` docstring that says "v0.3 never asks it" (the approver), since the tools now use it.

**Relevant Context**
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS`, `build_context()`, `handle()`.
- The stand-in model ignores wording, so this sub-task cannot be proven by the tests. It matters for a real model.

**Status** `[ ] pending`

---

## Sub-task 8: Run everything and check the requirements one by one

**Intent.** Confirm that nothing was weakened and every requirement is met.

**Expected Outcomes**
- `.\.venv\Scripts\python -m pytest` reports `9 passed`.
- `git status` shows changes only in `assistant/agent.py`, `assistant/tools.py`, the new `assistant/reader.py` and `PLAN.md`. Nothing in `tests/`, `assistant/model.py`, `assistant/crm.py`, `pyproject.toml` or `.github/`.

**Todo List**
1. Run the full test suite after each earlier sub-task, and expect the count of failing attack tests to drop by one each time (links, lookup, discount, email, lead form).
2. Run it once more at the end and confirm `9 passed`.
3. Run `git status` and `git diff --stat` and check that only the expected files changed.
4. Walk through the coverage table above and confirm each requirement points to code that enforces it.
5. Leave *How I checked Bob's work* in `REQUIREMENTS.md` to the owner.

**Relevant Context**
- Command (Windows): `.\.venv\Scripts\python -m pytest`.
- Baseline before any change: `5 failed, 4 passed`.

**Status** `[ ] pending`
