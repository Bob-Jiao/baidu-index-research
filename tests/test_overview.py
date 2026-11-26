import unittest
from overview import parse_table


class OverviewTests(unittest.TestCase):
    def setUp(self):
        self.text = '关键词\t整体日均值\t移动日均值\t整体同比\t整体环比\t移动同比\t移动环比\ndeepseek\t27,797\t6,025\t-18% \t20% \t-18% \t19% '

    def test_real_observed_row(self):
        row = parse_table(self.text, 'DeepSeek', '北京', '2026-10-27 ~ 2026-11-25')
        self.assertEqual(row['overall_daily_mean'], 27797)
        self.assertEqual(row['mobile_daily_mean'], 6025)
        self.assertEqual(row['overall_yoy'], '-18%')

    def test_missing_mean_rejected(self):
        with self.assertRaises(ValueError):
            parse_table(self.text.replace('27,797', '--'), 'deepseek', '北京', '2026-10-27 ~ 2026-11-25')

    def test_wrong_keyword_rejected(self):
        with self.assertRaises(ValueError):
            parse_table(self.text, 'ChatGPT', '北京', '2026-10-27 ~ 2026-11-25')

    def test_invalid_period_rejected(self):
        with self.assertRaises(ValueError):
            parse_table(self.text, 'deepseek', '北京', '近30天')
