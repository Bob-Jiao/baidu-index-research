import unittest
from datetime import date
from collect import decode_rows


class DecodeTests(unittest.TestCase):
    def payload(self, data='a,b'):
        series = dict(startDate='2026-11-19', endDate='2026-11-20', data=data)
        return {'data': {'userIndexes': [{k: dict(series) for k in ('all','pc','wise')}]}}

    def test_missing_and_zero_are_distinct(self):
        rows = decode_rows(self.payload('a,'), 'ab,01,', 'synthetic', 'test', date(2026,11,19), date(2026,11,20))
        self.assertEqual(rows[0]['search_index'], '0')
        self.assertEqual(rows[0]['missing'], 0)
        self.assertEqual(rows[1]['search_index'], '')
        self.assertEqual(rows[1]['missing'], 1)

    def test_short_series_rejected(self):
        with self.assertRaises(ValueError):
            decode_rows(self.payload('a'), 'ab,01,', 'synthetic', 'test', date(2026,11,19), date(2026,11,20))

    def test_date_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            decode_rows(self.payload(), 'ab,01,', 'synthetic', 'test', date(2026,11,18), date(2026,11,20))


if __name__ == '__main__':
    unittest.main()
