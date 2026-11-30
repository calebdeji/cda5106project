import unittest
from simulator import run_tools
from policies import fcfs,shortest_execution,student_tool_policy
JOBS=[{'id':f'j{i}', 'arrival_ms':i*15,'tool_type':f't{i%3}',
       'setup_ms':30,'execute_ms':40+i*5} for i in range(9)]
class Tests(unittest.TestCase):
    def test_all(self):
        for fn in (fcfs,shortest_execution,student_tool_policy):
            r=run_tools(JOBS,fn)
            self.assertEqual(r['completed'],len(JOBS))
            self.assertGreater(r['p95_completion_ms'],0)
    def test_bad_policy(self):
        with self.assertRaises(ValueError):run_tools(JOBS,lambda w,t,n:'NOT_IN_QUEUE')
    def test_one_worker(self):
        self.assertEqual(run_tools(JOBS,fcfs,workers=1)['completed'],len(JOBS))
if __name__=='__main__':unittest.main()
