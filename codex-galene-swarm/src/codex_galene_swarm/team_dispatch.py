import hashlib
from concurrent.futures import ThreadPoolExecutor

from .team_task import BoardTask
from .team_roster import get_agent
from .team_execution import run_agent_task


def advance_board(coordinator, board_id):
    state = coordinator.store.get(board_id)
    if not state or state.get('status') != 'active':
        return coordinator.status(board_id)

    tasks = state.get('tasks', {})
    accepted_ids = {tid for tid, t in tasks.items() if t.get('status') == 'accepted'}
    planned = [t for t in tasks.values() if t.get('status') == 'planned']

    eligible = []
    for t in planned:
        try:
            bt = BoardTask.from_dict(t['contract'])
        except Exception:
            continue
        deps_ok = all(d in accepted_ids for d in (bt.depends_on or []))
        if deps_ok:
            eligible.append((bt, t))

    wave = []
    used_agents = set()
    for bt, t in eligible:
        if len(wave) >= coordinator.max_parallel:
            break
        if bt.agent_id in used_agents:
            continue
        used_agents.add(bt.agent_id)
        wave.append((bt, t))

    if not wave:
        return coordinator.status(board_id)

    selected_ids = [bt.task_id for bt, t in wave]

    def claim_mutator(s):
        if s.get('status') != 'active':
            raise RuntimeError("board not active")
        running_agents = {tt.get('contract', {}).get('agent_id') for tid, tt in s.get('tasks', {}).items() if tt.get('status') == 'running'}
        acc = {tid for tid, tt in s.get('tasks', {}).items() if tt.get('status') == 'accepted'}
        for tid in selected_ids:
            tt = s.get('tasks', {}).get(tid)
            if not tt or tt.get('status') != 'planned':
                raise RuntimeError(f"task {tid} not planned")
            bt = BoardTask.from_dict(tt['contract'])
            if not all(d in acc for d in (bt.depends_on or [])):
                raise RuntimeError(f"deps not accepted for {tid}")
            if bt.agent_id in running_agents:
                raise RuntimeError(f"agent {bt.agent_id} already running")
            running_agents.add(bt.agent_id)
            tt['status'] = 'running'

    updated = coordinator.store.update(board_id, claim_mutator)
    if not updated or updated.get('status') != 'active':
        return coordinator.status(board_id)

    results = {}
    with ThreadPoolExecutor(max_workers=coordinator.max_parallel) as pool:
        futures = {}
        for bt, t in wave:
            agent = get_agent(bt.agent_id)
            hist_raw = state.get('histories', {}).get(bt.agent_id, [])[-8:]
            history = [m for m in hist_raw if m.get('role') in ('user', 'assistant') and len(m.get('content', '')) <= 4000]

            handoffs = []
            total_len = 0
            for dep_id in (bt.depends_on or []):
                dep_task = state.get('tasks', {}).get(dep_id)
                if dep_task and dep_task.get('status') == 'accepted':
                    attempts = dep_task.get('attempts', [])
                    if attempts:
                        last = attempts[-1]
                        cand = last.get('candidate', '')[:8000]
                        h = {'task_id': dep_id, 'agent_id': dep_task.get('contract', {}).get('agent_id'), 'candidate_hash': last.get('sha256', ''), 'candidate': cand}
                        if total_len + len(cand) <= 16000:
                            handoffs.append(h)
                            total_len += len(cand)

            if t.get('attempts'):
                prev = t['attempts'][-1]
                fb = t.get('feedback', '')
                repair_cand = prev.get('candidate', '')[:8000]
                if total_len + len(repair_cand) <= 16000:
                    handoffs.append({'task_id': bt.task_id, 'agent_id': bt.agent_id, 'candidate_hash': prev.get('sha256', ''), 'candidate': repair_cand, 'feedback': fb})
                    total_len += len(repair_cand)

            jev_reviews = int(state.get('jev_reviews', 0))
            fut = pool.submit(run_agent_task, state['goal'], agent, bt, history, handoffs, coordinator.provider, coordinator.evaluator, state.get('require_jev', False), jev_reviews)
            futures[fut] = (bt, t)

        for fut in futures:
            bt, t = futures[fut]
            try:
                res = fut.result()
                results[bt.task_id] = res
            except Exception as e:
                results[bt.task_id] = {'status': 'failed', 'candidate': '', 'sha256': '', 'provider': '', 'jev_reviews': [], 'jev_final': None, 'error': f"{type(e).__name__}: {e}"}

    def record_mutator(s):
        if s.get('status') != 'active':
            return
        for tid, res in results.items():
            tt = s.get('tasks', {}).get(tid)
            if not tt or tt.get('status') != 'running':
                continue
            status = res.get('status', 'failed')
            candidate = res.get('candidate', '')
            sha = res.get('sha256', '')
            provider = res.get('provider', '')
            jev_reviews = res.get('jev_reviews', [])
            jev_final = res.get('jev_final')
            error = res.get('error')
            attempt = {'status': status, 'candidate': candidate, 'sha256': sha, 'provider': provider, 'jev_reviews': jev_reviews, 'jev_final': jev_final, 'error': error}
            tt.setdefault('attempts', []).append(attempt)
            if status == 'passed':
                tt['status'] = 'candidate_ready'
            else:
                tt['status'] = 'rejected' if status == 'rejected' else 'failed'
                tt['feedback'] = error or status

    coordinator.store.update(board_id, record_mutator)
    return coordinator.status(board_id)
