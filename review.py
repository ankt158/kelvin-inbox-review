"""Offline replay of Kelvin's inbox. No mail transport or model calls."""
import json
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))
REF = re.compile(r'\bsr[- ]?(\d{5})\b(?![-/]\w)', re.I)
# First match wins. Look at both subject and body before consulting tickets.
ROUTES = [
    (r'burn|smok|spark|shock|fire|safe to use|gas leak', 'Urgent', 'Product safety',
     'Page the safety lead now. Use the approved incident procedure.'),
    (r'aadhaa?r|passport|identity|\bpan card\b|\d{4}\s?\d{4}\s?\d{4}', 'Restricted', 'Privacy',
     'Restrict the original and attachments. Ask the privacy lead to check the document request.'),
    (r'cash|rude|behavio[u]?r|bribe', 'Urgent', 'Conduct',
     'Escalate to a supervisor independent of the technician. Check the charge and visit record.'),
    (r'consumer forum|leaking|third visit|complaint', 'Urgent', 'Repeat repair',
     'Have a supervisor check repair history and arrange a verified callback, even if marked closed.'),
    (r'refund|money back|\bkh-\d+', 'Review', 'Returns',
     'Verify the order and check the payments ledger before quoting a refund date.'),
    (r'overdue|payment reminder', 'Route', 'Accounts payable',
     'Forward internally for vendor and invoice verification.'),
    (r'partnership|support platform', 'Route', 'Vendor pitch',
     'Move to vendor enquiries. No service response needed.'),
    (r'cancel|reschedule', 'Review', 'Booking change',
     'Verify ownership and update dispatch before confirming any change.'),
    (r'installation|install\b', 'Review', 'Installation',
     'Check installation eligibility and the booking process for this sales channel.'),
    (r'nobody|disappointed|took the day off', 'Urgent', 'Dispatch',
     'Check live dispatch and prior replies. Do not infer arrival from a booked window.'),
]

# Narrow phrase grammar. Unknown clauses, including mixed intents, abstain.
PHRASES = re.compile(
    r'\b(?:hi|thanks|please|could you share the status of|status(?: of my service request)?|'
    r'service request|service date|when will my service happen|ticket|confirm the date|'
    r'technician kab aayega|bhaiya mera fridge repair ka ticket|hai|kal se wait kar rahe hain|'
    r'can you tell me when|is scheduled|i need to take leave from work|technician visit|'
    r'my service|is it confirmed for tomorrow|any update|when is the visit|'
    r'again|is it tomorrow or not|kab hoga|batao)\b', re.I)


def decide(message, records, stamp):
    text = message['subject'] + '\n' + message['body']
    ids = {'SR-' + n for n in REF.findall(text)}
    key = next(iter(ids)) if len(ids) == 1 else None
    matches = records.get(key, [])
    ticket = matches[0] if len(matches) == 1 else None
    row = dict(id=message['id'], received=message['received'], ticket=key,
               evidence=ticket, snapshot=stamp.isoformat(), draft=None)

    def result(priority, queue, reason, draft=None):
        return dict(row, priority=priority, queue=queue, reason=reason, draft=draft)

    def hold(reason):
        return result('Review', 'Service desk', reason)

    for pattern, priority, queue, action in ROUTES:
        if re.search(pattern, text, re.I):
            return result(priority, queue, action)
    if not key:
        return hold('Request one complete service ID. Never guess a partial or ambiguous match.')
    if not matches:
        return hold('Absent from export. Verify the reference in the live system.')
    if not ticket:
        return hold('Multiple records for this ticket. Resolve the conflict.')
    remainder = PHRASES.sub(' ', REF.sub(' ', text))
    if re.search(r'[^\s.,?!-]', remainder) or not re.search(
            r'status|when|kab|update|confirm|tomorrow|scheduled', text, re.I):
        return hold('Unrecognized wording. Read the original before responding.')
    now = datetime.fromisoformat(message['received']).astimezone(IST)
    if stamp > now or stamp.date() != now.date():
        return hold('Snapshot is outside the message day. Refresh it.')
    hindi = bool(re.search(r'\bkab\b', text, re.I))
    state, day, slot = (ticket.get(k) for k in ('status','visit_date','slot'))
    if state == 'scheduled':
        try:
            visit = date.fromisoformat(day)
            start, end = slot.split('-')
            if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d-(?:[01]\d|2[0-3]):[0-5]\d', slot) or start >= end:
                raise ValueError
        except (ValueError, TypeError, AttributeError):
            return hold('Invalid visit date or window. Check dispatch.')
        if visit <= now.date():
            return hold('Same-day or past visit. Check dispatch for actual progress.')
        if 'tomorrow' in text.lower() and visit != now.date() + timedelta(days=1):
            return hold('Requested date differs from the export. Check dispatch.')
        detail = f'{visit:%d %b %Y}, {slot} IST'
        fact = f'visit ka time {detail} dikh raha tha' if hindi else f'the visit was listed for {detail}'
    elif state in ('unassigned', 'awaiting_part') and day is None and slot is None:
        fact = {
            'unassigned': ('technician assign nahi hua tha', 'no technician had been assigned'),
            'awaiting_part': ('part ka intezaar tha', 'the repair was waiting for a part')
        }[state][0 if hindi else 1]
    else:
        return hold('Unsupported or inconsistent status. Check the current record.')
    asof = f'{stamp:%d %b %Y, %H:%M} IST'
    draft = (f'Namaste, {asof} ke record mein {key} ke liye {fact}. Abhi ka status confirm nahi hai.'
             if hindi else f'Hello, our record for {key} as of {asof} showed that {fact}. This is a snapshot, not a live confirmation.')
    return result('Draft', 'Status', 'Verify sender, current ticket and reply history before using this draft.', draft)


def run(data):
    export = data['open_tickets_export']
    stamp = datetime.fromisoformat(export['exported_at']).astimezone(IST)
    records = {}
    for ticket in export['tickets']:
        records.setdefault(ticket['ticket'], []).append(ticket)
    rows = [decide(m, records, stamp) for m in sorted(data['inbox'], key=lambda m: datetime.fromisoformat(m['received']))]
    groups = {}
    for row in rows:
        groups.setdefault(row['ticket'] or row['id'], []).append(row)
    for group in groups.values():
        for row in group:
            row['related'] = [r['id'] for r in group if r is not row]
        if len(group) > 1:
            for row in group:
                if row['draft'] and (row is not group[-1] or any(r['priority'] not in ('Draft','Linked') for r in group)):
                    row.update(priority='Linked', draft=None, reason='Check related mail together. Verify that the senders match before combining.')
    return rows


if __name__ == '__main__':
    rows = run(json.loads((ROOT / 'client-inbox.json').read_text()))
    payload = json.dumps(rows, indent=2, ensure_ascii=False)
    (ROOT / 'results.json').write_text(payload + '\n')
    template = (ROOT / 'template.html').read_text()
    (ROOT / 'index.html').write_text(template.replace('/*DATA*/', payload.replace('<', r'\u003c')))
    print(len(rows), 'messages', dict(Counter(r['priority'] for r in rows)))
    print((ROOT / 'index.html').as_uri())
