"""Run the game contracts through one persistent Dockerized MCP session."""

import asyncio
import json
import os
import time
from pathlib import Path

from mcp import Client

from codex_galene_swarm.server import mcp


ROOT = Path('/pilot')
ARTIFACTS = ROOT / 'artifacts'


def structured(response):
    payload = response.structured_content
    if isinstance(payload, dict) and set(payload) == {'result'}:
        return payload['result']
    return payload


async def main():
    contract_file = os.environ.get('PILOT_CONTRACT_FILE', 'contracts.json')
    result_prefix = os.environ.get('PILOT_RESULT_PREFIX', '')
    request = json.loads((ROOT / contract_file).read_text())
    ARTIFACTS.mkdir(exist_ok=True)
    if contract_file == 'repair-contracts.json':
        for task in request['tasks']:
            original_id = task['task_id'].removesuffix('_repair')
            task['context'] += '\nPrevious candidate for repair:\n' + (
                ARTIFACTS / f'{original_id}.js').read_text()
    async with Client(mcp) as client:
        started = structured(await client.call_tool('swarm_start', request))
        run_id = started['run_id']
        print(json.dumps({'run_id': run_id, 'event': 'started'}), flush=True)
        deadline = time.monotonic() + 420
        last_report = 0
        while time.monotonic() < deadline:
            status = structured(await client.call_tool('swarm_status', {'run_id': run_id}))
            if status['status'] in {'completed', 'failed', 'cancelled'}:
                break
            if time.monotonic() - last_report > 15:
                print(json.dumps({'run_id': run_id, 'states':
                    {task['task_id']: task['status'] for task in status['tasks']}}), flush=True)
                last_report = time.monotonic()
            await asyncio.sleep(0.5)
        else:
            raise TimeoutError('swarm run exceeded seven minutes')
        result = structured(await client.call_tool('swarm_result', {'run_id': run_id}))
    summary = {'run_id': run_id, 'run_status': result['status'], 'tasks': []}
    for task in result['tasks']:
        evidence = task.get('result') or {}
        candidate = evidence.get('candidate')
        if isinstance(candidate, str):
            (ARTIFACTS / f"{result_prefix}{task['task_id']}.js").write_text(candidate)
        provider = evidence.get('provider') or {}
        summary['tasks'].append({
            'task_id': task['task_id'], 'status': task['status'],
            'error': task.get('error'), 'candidate_saved': isinstance(candidate, str),
            'provider': {key: value for key, value in provider.items() if key != 'content'},
            'jev': evidence.get('jev'), 'repair_hint': evidence.get('repair_hint'),
        })
    (ARTIFACTS / f'{result_prefix}summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps({'run_id': run_id, 'run_status': result['status'],
        'tasks': [{'task_id': task['task_id'], 'status': task['status'],
                   'candidate_saved': task['candidate_saved'],
                   'jev_status': (task['jev'] or {}).get('status')}
                  for task in summary['tasks']]}), flush=True)


if __name__ == '__main__':
    asyncio.run(main())
