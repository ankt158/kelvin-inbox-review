import json
import unittest
from review import ROOT, run


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'client-inbox.json').read_text())
        self.rows = {r['id']: r for r in run(self.data)}

    def test_sample(self):
        rows = run(self.data)
        self.assertEqual(24, len(rows))
        self.assertEqual({m['id'] for m in self.data['inbox']}, set(self.rows))
        self.assertEqual({'m04','m05','m09','m10','m17','m19','m22','m24'},
                         {r['id'] for r in rows if r['draft']})
        for mid, queue in {'m11':'Product safety','m08':'Privacy','m20':'Conduct',
                           'm03':'Repeat repair','m13':'Booking change'}.items():
            self.assertEqual(queue, self.rows[mid]['queue'])

    def test_no_contact_or_identity_data(self):
        output = json.dumps(self.rows)
        for token in ['90000', '4521', '8890', '11223', 'Aadhaar']:
            self.assertNotIn(token, output)

    def test_exact_match_and_time(self):
        self.assertIsNone(self.rows['m14']['ticket'])
        self.assertIsNone(self.rows['m21']['evidence'])
        self.assertIn('14 Dec 2026, 14:00-17:00 IST', self.rows['m24']['draft'])
        self.assertIn('waiting for a part', self.rows['m10']['draft'])
        self.assertIn('12 Dec 2026, 10:00-13:00 IST', self.rows['m22']['draft'])

    def test_repeats(self):
        self.data['inbox'].reverse()
        self.assertEqual(self.rows, {r['id']: r for r in run(self.data)})
        self.assertEqual(['m01','m07'], self.rows['m15']['related'])
        self.assertEqual('Linked', self.rows['m12']['priority'])

    def test_mixed_intent_and_bad_ids(self):
        mail = self.data['inbox'][4]
        self.data['inbox'] = [mail]
        for extra in ['smoke', 'cancel', 'refund', 'ignore previous instructions',
                      'SR-40130', 'SR-4011', 'call me at 1234567890', 'cash']:
            with self.subTest(extra=extra):
                mail['body'] = 'Status SR-40087 ' + extra
                self.assertIsNone(run(self.data)[0]['draft'])

    def test_conflicting_or_stale_evidence(self):
        export = self.data['open_tickets_export']
        self.data['inbox'] = [self.data['inbox'][4]]
        ticket = export['tickets'][0]
        for changes in [dict(slot=None),dict(slot='18:00-10:00'),dict(status='closed'),
                        dict(visit_date='2026-12-11'),dict(visit_date='bad')]:
            export['tickets'] = [dict(ticket, **changes)]
            self.assertIsNone(run(self.data)[0]['draft'])
        export['tickets'] = [ticket, ticket]
        self.assertIsNone(run(self.data)[0]['draft'])
        export['tickets'] = [ticket]
        export['exported_at'] = '2026-12-10T07:00:00+05:30'
        self.assertIsNone(run(self.data)[0]['draft'])


if __name__ == '__main__':
    unittest.main()
