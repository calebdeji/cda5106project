import csv,json
from simulator import run_tools
from policies import fcfs,shortest_execution,student_tool_policy
rows=[]
for trace in ('repeated_tools','mixed_tools','bursty_tools'):
    with open(f'{trace}.json',encoding='utf8') as f: jobs=json.load(f)
    for name,fn in [('fcfs',fcfs),('shortest_execution',shortest_execution),('student',student_tool_policy)]:
        row={'trace':trace,'policy':name,**run_tools(jobs,fn)}
        rows.append(row)
        print(trace,name,row['p95_completion_ms'],row['cold_start_count'])
with open('tool_results.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print('Wrote tool_results.csv')
