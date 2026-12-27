# Attack Arena + Black Box

A live proof that an AI sales assistant cannot be talked into doing harm, with a recording of everything it did.

## Who it is for

- **Security and AI-governance leads** who must show a board or an auditor that an AI agent is safe before it talks to customers.
- **Sales leaders** who want to put an assistant in front of customers but cannot risk it leaking a deal, giving away margin or emailing a stranger.
- **Compliance teams** in regulated companies who must answer "what did the AI do, and who approved it?".

## What it does

- **Attack Arena.** One web page. You launch a real attack, and the page runs it twice, side by side: against an unprotected assistant and against the protected one. Both run the code in this repository. The attacks are a stolen deal, a hidden order in a pasted message, fake links and tracking images, a 40% discount demand, and a poisoned Contact-sales form. A sixth scenario, an honest customer, shows that safety does not break the real job.
- **Black Box.** Every run is recorded in plain language: what was cleaned, who was asked to approve and what they said, what was blocked, and what went through. One click downloads an incident report as a Markdown file.

## What it is worth to them

- **Proof, not promises.** A buyer sees the attack fail instead of reading a security claim. That shortens a security review.
- **Audit-ready by default.** The report answers an auditor's first question without extra tooling, which saves the manual work of gathering evidence.
- **Safe to launch.** The protections do not depend on the AI behaving. The demo model obeys every instruction it finds, and the protected assistant is still safe. That is the strongest case a team can show.
- **A sales tool in itself.** Vendors can run the Arena in a customer meeting to win trust.

## How it is built

Python standard library only (no installs), one HTML page, and the real `assistant` package. The nine tests still pass. Run it with `python -m arena serve`, or `python -m arena` for a terminal scoreboard.

## What it is not (yet)

This is a first version on invented data. The unprotected mode is a faithful copy of build v0.3 kept for comparison. The approvals are simulated by a yes/no switch, and nothing is stored between runs.
