# Kelvin inbox review

An offline, read-only replay of a fictional appliance support inbox. Start with the [client note](CLIENT.md), then try the queue.

## Run

From this folder with Python 3.10+ and no packages or API keys:

```sh
python3 review.py
```

Open the printed file URL in a browser. The generated [index.html](index.html) also works directly after downloading the repository. [results.json](results.json) has one decision per input message, in arrival order. Run `python3 -m unittest -v` for the six tests.

## Try a review

1. The burning microwave (m11) comes first. The instruction is for an agent. No notification or reply is sent.
2. Select **Draft**, then **m22**. Compare the proposed window with the ticket record. The earlier m12 has no separate draft. Matching references suggest related mail but do not prove common ownership.
3. Choose **Needs correction**, enter the change and save. Export decisions before closing or reloading. This demo stores saved decisions in tab memory only. Keep the original inbox open for context. The queue omits message bodies, contact details and attachments.

| Disposition | Messages | Example |
|---|---:|---|
| Urgent | 6 | Three dispatch chasers, a repeat leak, a safety report and a conduct complaint |
| Restricted | 1 | Identity document |
| Review | 6 | Two refunds, cancellation, short ID, missing ticket, installation |
| Draft | 8 | Six future visits, one unassigned ticket, one part pending |
| Route | 2 | Supplier invoice and vendor pitch |
| Linked | 1 | Earlier scheduling query |

## Decision boundaries

[review.py](review.py) checks subject and body for high-priority signals first. It normalizes case and separators but requires a complete five-digit service reference. Only familiar status phrases with a unique, consistent record on the message day get a template. Dates are absolute in IST. Same-day arrival promises are excluded. The replay uses message time, so historical drafts are never current confirmations. A second pass suppresses redundant drafts within this batch.

No model is used. Exact lookups and fixed templates make every date traceable without exposing the inbox to another service. The rules are tuned to this sample, including two Romanized Hindi examples. Keywords can miss hazards or flag harmless wording. Restricted is a routing recommendation only. This static file provides no access controls. The [input](client-inbox.json) is entirely invented. Never put real inbox data in this public repo.

The tests check sample decisions, mutated mixed requests, conflicting evidence, repeat ordering, ticket windows and known personal data strings. These are regression checks, not measured accuracy on unseen mail. My next change would be to evaluate the rules on a separate week labeled by two agents, especially multilingual safety reports, before expanding coverage.

## At 1,800 messages per week

Use a read-only mailbox listener, a durable queue keyed by mailbox message ID, a live ticket lookup and a shared review log with restricted access. Recheck ownership and freshness at approval. Route failures to people, alert on safety cases and queue age, and reconcile counts against the mailbox daily. Keep attachments in the source system. Audit decisions and rule versions without logging raw bodies.

Budget assumptions, not a vendor quote: no model fees. Allow $10–30/month for a small worker and storage if existing mail and ticket APIs are included, excluding integration and support. At 30 seconds to check each suggestion, review alone takes 15 team hours/week, or five per agent. At an illustrative ₹300/hour that is ₹4,500/week before case resolution. Measure actual time saved against normal handling before committing to spend.
