# Midway Skies 3D

A playable, original Three.js arcade air-combat stage inspired by the loop of
Capcom's *1943: The Battle of Midway*. The [arcade manual](https://manuals.plus/m/bbd88ffd696665540b98e0927864daab582def20540685f90688f76f15a7cbb1)
informed shoot, special, loop, and pickup controls. This project contains no
original game sprites, audio, ROM data, or copied source. It is one 3D stage,
not a full recreation of the arcade game's stage list or two-player mode.

## Play

From the swarm project root, after the Dockerized build:

```bash
rtk docker run --rm -p 4175:4173 -v "$PWD/pilot/midway-skies-3d":/work:ro -w /work mcr.microsoft.com/playwright:v1.63.0-noble sh -lc 'npm run preview -- --host 0.0.0.0 --port 4173'
```

Open `http://localhost:4175` and choose **Start Sortie**. WASD or arrows move,
Space fires, X triggers a limited special, C loops for brief protection, P
pauses, and R restarts. Shoot the carrier after roughly 30 seconds to win.

## Validate

All application code, installs, builds, and browser tests run in Docker:

```bash
rtk docker run --rm -v "$PWD/pilot/midway-skies-3d":/work -w /work mcr.microsoft.com/playwright:v1.63.0-noble sh -lc 'npm ci --no-audit --no-fund && npm test && npm run build && npm run test:e2e'
```

The [implementation contract](CONTRACT.md) describes the two swarm-owned
modules. `contracts.json` and `repair-contracts.json` record the bounded worker
requests. `run_swarm.py` keeps an MCP session alive across start/status/result,
because a short-lived stdio server interrupted background work in the first
direct Codex MCP attempt. Raw candidates and the SQLite ledger remain in
ignored `artifacts/`. See [SWARM_EVIDENCE.md](SWARM_EVIDENCE.md) for the run
outcomes and Codex integration changes.
