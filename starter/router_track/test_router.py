import unittest
from simulator import run_router
from policies import round_robin,least_backlog,student_router
REQ=[{'id':f'test_{i}','arrival_ms':i*10,'prompt_tokens':128,
       'output_tokens':2,'prefix':f'sys{i%2}','prefix_tokens':64} for i in range(8)]
class Tests(unittest.TestCase):
    def test_baselines(self):
        for policy in (round_robin,least_backlog,student_router):
            r=run_router(REQ,policy)
            self.assertEqual(r['completed'],8)
            self.assertGreater(r['p95_ttft_ms'],0)
    def test_bad_policy(self):
        with self.assertRaises(ValueError):run_router(REQ,lambda r,s:99)
    def test_single_replica(self):
        r=run_router(REQ,least_backlog,replicas=1)
        self.assertEqual(r['completed'],8)


class StudentRouterTests(unittest.TestCase):
    def test_routing_decisions(self):
        # Each scenario specifies backlogs, indices with a matching prefix,
        # the threshold, and the expected selected replica index.
        cases = [
            ('idle beats busy cache hit', [0, 10, 100], [1], 100, 0),
            ('prefer matching idle replica', [0, 0, 100], [1], 25, 1),
            ('idle ties use lowest index', [10, 0, 0], [], 25, 1),
            ('reuse within threshold', [100, 120, 300], [1, 2], 30, 1),
            ('reject reuse beyond threshold', [100, 120, 300], [1, 2], 10, 0),
            ('include exact threshold', [100, 125, 300], [1], 25, 1),
            ('choose shortest matching backlog', [100, 125, 120], [1, 2], 25, 2),
            ('fallback uses global minimum', [130, 100, 120], [0], 25, 1),
            ('matching ties use lowest index', [100, 120, 120], [1, 2], 25, 1),
            ('zero threshold permits prefix tie break', [100, 100, 120], [1], 0, 1),
            ('one replica', [100], [], 25, 0),
        ]
        for name, backlogs, hits, threshold, expected in cases:
            with self.subTest(name=name):
                states = [{'replica': i, 'queued_work_ms': backlog,
                           'projected_prefixes': ('shared',) if i in hits else ()}
                          for i, backlog in enumerate(backlogs)]
                self.assertEqual(student_router({'prefix': 'shared'}, states,
                                                threshold_ms=threshold), expected)

    def test_invalid_threshold(self):
        states = [{'replica': 0, 'queued_work_ms': 0, 'projected_prefixes': ()}]
        for threshold in (-1, float('nan'), float('inf'), -float('inf')):
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    student_router({'prefix': 'shared'}, states, threshold_ms=threshold)

if __name__=='__main__':unittest.main()
