"""Job selection; student changes ONLY student_tool_policy()."""

def fcfs(waiting, current_tool, now_ms):
    return min(waiting,key=lambda r:(r['arrival_ms'],r['id']))['id']

def shortest_execution(waiting, current_tool, now_ms):
    return min(waiting,key=lambda r:(r['execute_ms'],r['arrival_ms'],r['id']))['id']

def student_tool_policy(waiting, current_tool, now_ms):
    """Return the ID of one currently waiting job.

    Each job: id, arrival_ms, tool_type, setup_ms, execute_ms.
    current_tool is the last tool family used by this worker (or None).
    """
    # TODO: replace with a different policy; discuss starvation/fairness.
    return fcfs(waiting,current_tool,now_ms)
