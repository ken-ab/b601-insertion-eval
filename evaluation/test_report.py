import unittest

from report import DEVELOPMENT, check_trials, group, read, score, throughput


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.rows = read("episodes/index.csv")
        self.groups = group(self.rows)

    def test_totals(self):
        dev = [r for r in self.rows if r["stage"] in DEVELOPMENT]
        self.assertEqual((len(dev), sum(int(r["frames"]) for r in dev)), (343, 278273))
        self.assertEqual((len(self.rows), sum(int(r["frames"]) for r in self.rows)), (446, 369353))

    def test_trials(self):
        check_trials(self.groups, read("results/trials.csv"))
        for name, expected in [("sft", (18, 62)), ("recap", (18, 65)), ("fullft", (17, 33)),
                               ("segment_eval", (8, 12)), ("A", (31, 40)), ("B", (11, 11))]:
            self.assertEqual(score(self.groups[name]), expected)
        final = self.groups["A"] + self.groups["B"]
        self.assertTrue(all(r["takeover"] == "0" for r in final))
        self.assertEqual(score(final), (42, 51))

    def test_consistency_checks(self):
        for rows in (self.rows[1:], self.rows + self.rows[:1],
                     [dict(self.rows[0], outcome="?")] + self.rows[1:]):
            with self.assertRaises(ValueError):
                group(rows)
        with self.assertRaises(ValueError):
            check_trials(self.groups, read("results/trials.csv")[1:])

    def test_throughput(self):
        timing = read("results/timing.csv")
        self.assertAlmostEqual(throughput(timing, "full"), 68.62745, places=4)
        self.assertAlmostEqual(throughput(timing, "segment"), 133.687, places=4)


if __name__ == "__main__":
    unittest.main()
