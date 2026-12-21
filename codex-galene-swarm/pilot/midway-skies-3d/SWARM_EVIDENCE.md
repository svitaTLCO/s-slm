# Swarm evidence

The first direct Codex MCP run `806af34e3a7644e8ad150316956a83be` started
two tasks, then both failed with `Interrupted by server restart` when the stdio
server process ended between tool calls. No candidate was produced. This
triggered an opt-in bounded wait mode for short-lived MCP connections; the
default asynchronous service behavior is unchanged.

A later direct Codex MCP smoke run `d58d7b4f770642528ec1bf2741873e43`
completed one small Galene task and passed mandatory Jev through
start/status/result calls. `swarm_start` returned `running`, so this session
still used asynchronous behavior and did not verify that its updated
`SWARM_START_WAIT_SECONDS` setting was loaded. A fresh Codex connection is
needed to check that mode.

The persistent Dockerized MCP client then ran both bounded contracts
concurrently in run `3099e1ed007e4252b0221e62410cc38e` with mandatory Jev.
Galene returned both complete modules. Jev rejected the models task (spec
0.56, scope 0.81; exports missing) and the rules task (spec 0.13, scope 0.46;
special did not clear enemy bullets and game rules were incomplete). The raw
rules module passed 4/5 frozen Node checks.

Run `5c93b5869829493197d837328e15564d` sent each worker its prior candidate
and review defects. Both replacement modules were again rejected by Jev:
models spec 0.25/scope 0.58, rules spec 0.09/scope 0.25. The model replacement
did export its factories. The rules replacement fixed the frozen special test
but still had a fleeing, non-firing carrier, a nonfunctional weapon upgrade,
and one shot per Space press. Codex reviewed and repaired those behaviors in
`src/game.js`, then integrated both modules with a Three.js scene, HUD,
controls, synthesized effects, and browser flow.

**Gate status: rejected.** This is a Codex-reviewed integration of swarm
candidates, not a Jev-approved autonomous implementation. The service never
granted workers file or shell access. Candidate bodies and metadata remain in
ignored local `artifacts/`; no raw candidate was printed in the report.

Dockerized verification after integration: 8/8 Node game tests, production
Vite build, 1/1 Chromium browser playthrough, and the swarm service's full
45-test suite. The first browser test exposed a negative first-frame delta;
clamping the renderer delta fixed it. The second fixed-delay movement assertion
was too short for software WebGL startup; it now polls for observed movement.
These checks prove the named interactions and a rendered 3D frame, not a full
arcade campaign or production performance on every device.
