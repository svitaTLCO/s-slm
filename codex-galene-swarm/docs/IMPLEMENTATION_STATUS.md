# Implementation Tracking: Codex Galene Swarm

## Status: IN_PROGRESS

**Last updated:** 2026-12-16
**Current phase:** Local open-source Jev judge wired in as the key-free default; 24-specialist team board and paired E2E validation against it
**Blocking issues:** Game candidates failed mandatory Jev, including an uncapped retry; endpoint route confirmation, ledger retention choice, and internal distribution target remain open

This file is the cross-session handoff. It reports implementation facts and
identified gaps; it does not authorize or prioritize future features. Product
scope is owned by `SCOPE.md`.

## Task status

| ID | Capability | Status | Evidence |
|---|---|---|---|
| T-1 | Core task-contract validation | DONE | Required fields, IDs, output/token/verification bounds, unknown-field rejection |
| T-2 | OpenAI-compatible Galene/Qwen provider | DONE | Provider adapter, prompt test, dated live smoke in README |
| T-3 | Durable SQLite run/task evidence | DONE | Store used by orchestration tests and Docker volume configuration |
| T-4 | Configured asynchronous execution | DONE | Positive operator-selected worker count; no fixed task-batch ceiling |
| T-5 | Optional fail-closed Jev policy gate | DONE | Evaluator implementation and orchestration tests; local key-free judge default, key required only for a remote judge |
| T-6 | Four-tool MCP stdio boundary | DONE | MCP tool-discovery test |
| T-7 | Opt-in networkless Docker verification | DONE | Path, isolation, cleanup, and evidence tests using a fake Docker client |
| T-8 | Real Docker verifier boundary exercise | NOT_VERIFIED | No current real-daemon execution evidence in this documentation session |
| T-9 | Restart reconciliation/recovery | DONE | Startup marks interrupted active runs/tasks failed; no automatic retry |
| T-10 | Hard verifier execution timeout | NOT_STARTED | Docker SDK `exec_run` is currently unbounded by the configured timeout |
| T-11 | Long-running process lifecycle cleanup | DONE | Completed futures removed from process registry |
| T-12 | Image-only Linux/WSL team bundle | IN_PROGRESS | `0.2.0rc1` local image built; release Compose/config written; clean install and registry publication pending |
| T-13 | Mandatory Jev pilot policy | DONE | Team Compose forces `SWARM_REQUIRE_JEV=1`; startup requires a key only for a remote judge, not for the local key-free judge |
| T-14 | Circuit Sprint 3D real-work pilot | IN_PROGRESS | Playable game, 5 Node and 2 Chromium tests pass; all six nonempty game candidates rejected by Jev |
| T-15 | Pinned Codecraft skill-item guidance | DONE | Eleven-file snapshot, explicit item selection, hash checks, prompt boundary, task evidence, Docker tests, installed-image smoke |
| T-16 | Voxel San Andreas benchmark | IN_PROGRESS | Exploratory viewer exists; final-v1 was invalidated after its direct prototype and evolving harness, with no final swarm lane; a new frozen comparison is pending |
| T-17 | Focused task prompt and Jev diagnostics | EXPERIMENTAL | Opt-in profile, per-check scores, advisory repair hint and fence normalization, 42 Docker tests, one live orchestration smoke, and frozen three-repeat comparison; no default promotion |
| T-18 | Frozen voxel atlas real-work pilot | EVALUATED, GATE REJECTED | One live Galene candidate and one repair both rejected by Jev; repaired module and Codex direct module each pass 7 Node, build, and 2 Chromium checks; see `pilot/voxel-open-world/real-pilot-v1/REPORT.md` |
| T-19 | Short-lived Codex MCP connection | IMPLEMENTED, CONFIG RELOAD PENDING | Opt-in `SWARM_START_WAIT_SECONDS` keeps `swarm_start` alive through terminal state in tests; a direct Codex MCP Galene/Jev smoke completed via async polling, but this session still returned `running` from start |
| T-20 | Midway Skies 3D swarm game pilot | PLAYABLE, GATE REJECTED | Two bounded Galene modules plus one repair each; Codex integration passes 8 Node, production build, and 1 Chromium playthrough; see `pilot/midway-skies-3d/SWARM_EVIDENCE.md` |
| T-21 | 24-specialist team board with per-agent Jev review | IMPLEMENTED, LIVE BOUNDARY PASSED | Six fixed teams, durable dependency board and histories, bounded handoffs, draft/revision/final Jev path, nine additive MCP tools; 68 Docker tests pass; installed-image Galene/Jev task reached candidate_ready |
| T-22 | Nitro Ridge 3D motocross pilot | PLAYABLE, GATE REJECTED; VALIDITY PROBED | Original modules pass 3/5 current Node checks versus 5/5 shipped. A frozen 15-case, 90-call Jev comparison found current gate balanced accuracy 0.500, focused atomic requests 0.688, and atomic requests with raw observations 0.625; see `pilot/moto-maniacs-3d/probe/FROZEN_RESULTS.md` |
| T-23 | Galene reviewer team on frozen Jev task | EXPERIMENTAL, NOT PROMOTED | Three existing specialist identities reviewed the same 15 cases in two repeats. Source-only team balanced accuracy was 0.562 versus focused Jev 0.688; with raw executable observations, team 0.875 versus Jev 0.625. A 31-call format pilot was excluded; see `pilot/moto-maniacs-3d/probe/REVIEWER_TEAM_RESULTS.md` |
| T-24 | Shared Markdown reviewer board | EXPERIMENTAL, NOT PROMOTED | On the same 15 cases and two repeats, coordinator-mediated questions and replies improved observation-lane candidate accuracy from 28/30 to 30/30 but introduced 2/22 source-only false accepts of a missing export. The 457-call run had 24 format failures outside final ballots; the Dockerized suite passed 67/67; see `pilot/moto-maniacs-3d/probe/SHARED_BOARD_RESULTS.md` |

## Dependencies

- T-8 requires explicit approval because it enables the Docker-socket-backed
  verified profile.
- T-10 belongs to the separately approved verified-profile track and is not a
  blocker for the default team server.

## Current file ownership

| Area | Files |
|---|---|
| Product/operator entry point | `README.md` |
| Product and engineering documentation | `docs/*.md` |
| Models and contracts | `src/codex_galene_swarm/models.py` |
| Orchestration and state | `src/codex_galene_swarm/orchestrator.py`, `store.py` |
| External model boundaries | `src/codex_galene_swarm/providers.py`, `jev.py` |
| Executable verification | `src/codex_galene_swarm/verifier.py` |
| MCP composition | `src/codex_galene_swarm/server.py` |
| Team board and specialist runtime | `src/codex_galene_swarm/team_*.py` |
| Live boundary probe | `scripts/live_smoke.py` |
| Automated checks | `tests/` |
| Container runtime | `Dockerfile`, `docker-compose.yml` |

## Known issues and open engineering gaps

- [x] Validate one `team_*` run against the installed image with live Galene and
  Jev. A fresh board called Galene twice, gave one draft review to Jev, and
  passed the separate final gate on the revised candidate.
- [x] Add durable workflow regression tests for exact-hash feedback,
  dependency handoffs, Jev rejection and retry, restart, cancellation,
  overlapping agent claims, and dynamic task addition. The Dockerized suite
  passed 67/67 after these files were added.
- [x] Reject overlapping `team_advance` claims for an agent inside the atomic
  board update. A Docker concurrency probe kept one provider call blocked and
  confirmed the second claim failed without dispatching that agent twice.
- [x] Validate team feedback fields and set the team database mode immediately
  after first creation. A Docker check confirmed mode `0600` on an empty DB.
- [x] Guard raw and normalized team provider content before Jev, including
  missing or non-string content, whitespace, and empty whole-response code
  fences. Permanent tests cover initial and revised calls and the ungated path.

- [x] Reconcile `queued`/`running` rows left by an unexpected process restart.
- [x] Type-check and size-bound every prompt-bearing contract field.
- [ ] Enforce a real wall-clock timeout around verifier command execution and
  cover cleanup on timeout.
- [x] Remove completed runs from the in-memory future registry.
- [x] Prevent cancelled tasks from being overwritten by late gate/verifier work.
- [ ] Decide whether run-level outcomes need a distinct `partial` state; today a
  mixture containing any passed/rejected task resolves to `completed`.
- [ ] Add current real-daemon evidence for the verifier isolation boundary if
  that capability is promoted beyond proof-of-architecture status.
- [ ] Define retention/redaction policy before storing candidates from sensitive
  repositories in a long-lived ledger.
- [ ] Validate the image-only bundle on clean Linux and WSL environments and
  publish an approved image digest or archive.
- [ ] Confirm the live Galene route behind `Galene/LLM` is Qwen 3.8 27B.
- [ ] Resolve game-contract and Jev-gate mismatch before claiming an autonomous
  or gate-approved real-work swarm result.

These are observations, not an approved roadmap. A selected item needs explicit
requirements and acceptance criteria before code changes begin.

## Explicitly uncommitted product ideas

- Dashboard or human workflow UI
- Recursive agents or worker-to-worker delegation
- Responses API compatibility proxy
- Automatic patch application or merge
- Distributed/multi-replica execution

Do not infer priority or approval from this list. See the non-goals and scope
change rule in `SCOPE.md`.

## Dead ends and operational lessons

### DE-1: Treating a small completion budget as sufficient for Galene

**What was attempted:** A live smoke used a 120-token completion ceiling.  
**Root cause:** The provider consumed the budget as reasoning and returned no
candidate with `finish_reason=length`.  
**Verdict:** Preserve no-content provider metadata and size the budget to the
contract. The current smoke uses 1,200; this is a smoke-specific operating
choice, not a universal performance claim.

### DE-2: Writing the SQLite ledger through an incorrectly owned volume

**What was attempted:** Run the non-root service with a Docker-managed ledger
volume that was not writable by its user.  
**Root cause:** Volume mount ownership did not match UID 10001.  
**Verdict:** Keep `/data` created and owned by the image's `swarm` user and use
the declared Docker-managed volume.

## Test health

| Suite | Passing | Failing | Skipped | Boundary |
|---|---:|---:|---:|---|
| Dockerized unittest discovery | 68 | 0 | 0 | Models/orchestration/MCP/provider errors/skills/verifier with fakes; includes local key-free judge startup and remote-judge key-required path |
| Live Galene + Jev smoke | 1 | 0 | 0 | 2026-09-23 image-only smoke through MCP, ephemeral ledger; details in README |
| Real Docker verifier execution | 0 | 0 | 0 | Not run; requires explicit approval for socket access |
| Circuit Sprint 3D Node tests | 5 | 0 | 0 | Track, mesh, controls, bounded vehicle motion, AI three-lap completion |
| Circuit Sprint 3D Chromium tests | 2 | 0 | 0 | Render, solo drive/pause, two-player HUD in Docker software WebGL |
| Voxel direct Node tests | 10 | 0 | 0 | Current Docker run; expanded direct atlas and game state |
| Voxel swarm Node tests | 8 | 0 | 0 | Current Docker run; expanded swarm atlas and game state |
| Voxel direct Chromium tests | 4 | 0 | 0 | Gameplay, aircraft, eight-region map flow, and boat movement from a prepared save |
| Voxel swarm Chromium tests | 4 | 0 | 0 | Gameplay, aircraft, eight-region map flow, and boat movement from a prepared save |
| Voxel comparison Chromium tests | 4 | 0 | 0 | Current Docker run; both frames and scorecards, plus serial prepared-save boat controls and artifact publication |
| Voxel full-cast/control audit | 3 | 0 | 0 | Current split Docker run; 38 NPC saved encounters and eight canonical UI visits in each build, hashes matched |
| Frozen atlas direct and swarm Node checks | 7 each | 0 | 0 | Same prewritten lookup/projection and starter tests; repaired Galene module evaluated despite Jev rejection |
| Frozen atlas direct and swarm Chromium checks | 2 each | 0 | 0 | Same prewritten two-zone navigation and starter movement/render checks |
| Midway Skies 3D Node and Chromium | 8 Node, 1 browser | 0 | 0 | Deterministic rules, boss and controls, actual 3D software-WebGL frame in Docker |

Latest local command on 2026-09-28:

```bash
rtk docker compose run --rm test
```

Result: 42 tests passed. This validates the fake-boundary suite, not real
Docker verifier isolation or reliable Galene candidate quality. The separate
live arithmetic smoke verified the focused Galene/Jev orchestration path;
the exploratory track-math probes exposed remaining quality and format issues.

The `0.2.0rc1` image built locally. Image-only startup with a temporary
in-memory `/data` mount rejected a missing mandatory Jev key as expected and
started cleanly with dummy keys.
The same image then completed one live Galene + mandatory Jev MCP smoke using
the in-memory ledger. This proves a point-in-time endpoint path, not the actual
backend model route, persistent team-volume recovery, or real-task quality.

## Session log

### 2026-12-16 — Local open-source Jev judge as the key-free default

- `jev.py` now defaults to the local open-source gate classifier (Laya
  fine-tuned on the s-slm gate dataset, model `gates-v1`, served by
  `jb-laya-ft-serve`) at `http://host.docker.internal:8000/v1/systemone`.
  `host.docker.internal` resolves on the WSL2 host as well as inside bridge
  containers, so one default works for host-side and containerized consumers.
  Judge timeout is 90 seconds (`JEV_JUDGE_TIMEOUT`, ~2.5x the measured
  free-CPU p95 of 36s per 4-gate call). The Bearer header is sent only when a
  key exists; `judge_key_required()` fails closed only for a remote judge URL
  with no key.
- `server.py` / `team_api.py` / `orchestrator.py` activation gates now use
  `judge_configured()`: a key is required only when the configured judge is
  remote. `SWARM_REQUIRE_JEV=1` is a valid configuration with the local judge
  and no key.
- Tests: the old "Jev always requires `TYPESAFE_API_KEY`" startup test was
  re-targeted to the remote-judge path, and a new local key-free startup test
  was added. The complete Dockerized suite passed 68/68.
- Parent-repo consumer `scripts/jev_swarm.py` and the paired benchmark compose
  were aligned to the same local judge default in the same session; the
  selection evidence lives in the parent repo under
  `benchmarks/judge_bench/` and `references/p2_gate_calibration_report.md`.
- No live Galene/Jev smoke was run for this change: the boundary validated is
  the fake-boundary suite plus a unit check of the key/URL logic, not live
  model behavior.

### 2026-09-29 — Probed Jev decisions on exact motocross candidates

- Recovered and hash-checked both rejected swarm modules. The shipped course
  differs by 3 inserted/9 deleted lines; physics by 13 inserted/11 deleted
  lines. Same Dockerized game tests: 3/5 original, 5/5 shipped.
- Four crossed module combinations located terrain continuity, pickup types,
  pickup effects, and pause defects. Both original and shipped physics still
  complete a race; a finish alone was not adequate validation.
- Live Jev replay under the original task contracts rejected each original and
  shipped module in all three repeats. The shipped course improved the
  per-check continuity score, but overall scores stayed low; the repaired
  physics specification score was slightly lower than its original. A broken
  course control scored above the shipped course. A tiny correct/wrong addition
  control passed/rejected 3/3 respectively. See the pilot probe report for
  evidence and limits.
- This identifies a gate-discrimination issue on this two-module game case;
  it does not establish a general model failure rate or justify changing the
  policy thresholds yet.

### 2026-09-29 — Team regression coverage and malformed-provider guard

- Galene authored the specialist prompt repair, raw and normalized content
  guard, and permanent tests. Codex selected Jev-approved candidates, applied
  their authored code, and ran Docker checks. Intermediate Jev-approved test
  candidates that failed executable checks were repaired by Galene.
- Initial and revised provider calls now fail before Jev on missing,
  non-string, blank, or empty whole-fence content. The coordinator no longer
  treats a stringified malformed provider result as a candidate.
- Added permanent tests for exact-hash dependency acceptance, Jev-blocked
  successors, retry and board reopening, cancellation races, overlapping
  claims, restart reconciliation, and malformed initial/revised output.
- The complete source-mounted Docker suite passed 67/67. Individual final
  candidates also passed live Jev and focused Docker checks. These tests use
  fake provider/evaluator boundaries; they do not establish a new live game
  benchmark result.
- Rebuilt the server image and checked its installed package in a fresh
  container: the team prompt states the tool boundary, and the content guard
  accepts code while rejecting missing, non-string, blank, and empty-fence
  values. This smoke made no external model or Jev request.

### 2026-09-28 — 24-specialist board and per-agent Jev

- Added six fixed teams of four specialist identities, validated dependency
  boards, separate persisted histories, bounded accepted-candidate handoffs,
  task feedback/retry/addition, cancellation, and nine additive MCP tools.
- Galene-authored the new product-code modules and the team graph/execution
  tests. Codex integrated exact candidate lines and ran checks. One specialist
  repair patch passed live Jev and was integrated after correcting only its
  malformed diff wrapper; another was rejected and not integrated.
- The Dockerized source-mounted suite passed 56/56. Temporary Docker fake
  checks covered dependency unlock, handoffs, Jev revision, feedback, dynamic
  additions, and cancellation during an in-flight provider call.
- Rebuilt the installed server image. Live MCP board
  `df0df461-2954-4148-94bd-9648e02e5b77` exposed 24 identities and ran one
  algorithms specialist twice: Jev rejected its first draft review, then
  passed the revised complete candidate at the separate final gate. The task
  reached `candidate_ready`; no candidate was applied or executable-tested.
- Jev returned HTTP 503 during part of generation work and then recovered.
  Candidates generated while it was unavailable were recorded as ungated, not
  treated as Jev approvals. The installed-image run above used live Jev.
- Later team-board repair work passed live Jev for feedback field validation,
  empty-DB permission setting, and atomic same-agent claims. Docker probes
  confirmed file mode and overlapping-call behavior. A generated feedback
  test file failed during revision and was not integrated. Empty-content
  defense patches failed Jev and were not integrated.
- After these repairs, the complete Dockerized suite passed 56/56 and
  `git diff --check` found no whitespace errors. The installed image live
  check preceded the later narrow source repairs; those repairs were covered
  by source-mounted Docker tests and focused Docker probes.
- Rebuilt the server image after the later repairs and confirmed its installed
  package exposes all 13 MCP tools and the new feedback guard. A second
  Galene-authored feedback-test candidate was rejected by live Jev
  (reference 0.80, specification 0.47, scope 0.68, quality 2.17/3) and was
  not integrated.


### 2026-09-28 — Built Midway Skies 3D with swarm and fixed transient MCP execution

- A direct two-task Codex MCP request failed before candidate completion because
  the stdio server restarted between calls. Added an opt-in bounded wait mode
  so short-lived clients hold `swarm_start` until the run finishes. Timeout
  cancels the run; the default remains asynchronous. Configured the local Codex
  MCP entry to use the mode. A direct Codex MCP smoke run
  `d58d7b4f770642528ec1bf2741873e43` subsequently completed and passed
  mandatory Jev through start/status/result calls. Its start response was
  still `running`, so this session did not prove that the new synchronous
  setting was loaded; retest that mode after Codex reloads its MCP config.
- A persistent Dockerized MCP client produced two complete Galene modules and
  one focused repair of each. All four candidates were rejected by Jev.
  Codex reviewed the candidate code, repaired missing gameplay behavior, and
  integrated a 3D browser stage with original procedural visuals.
- Dockerized verification passed 8/8 game-rule tests, production build, and
  1/1 Chromium playthrough. The service suite passed 45/45 after the MCP wait
  change. See `pilot/midway-skies-3d/SWARM_EVIDENCE.md` for precise limits.

### 2026-09-28 — Ran frozen real-work atlas navigation pilot

- Froze a bounded 160-zone lookup and browser navigation task, shared starter
  snapshots, contract, and Node/Chromium checks before either lane changed.
- Galene returned one complete module and one focused repair. Both were rejected
  by mandatory Jev; the repair scored .45 specification and .66 scope despite
  high per-check diagnostics. No gate-approved swarm outcome is claimed.
- Codex's direct module and the repaired Galene module each passed 7 Dockerized
  Node checks, a production build, and 2 Chromium checks. The same Codex browser
  integration was used in both lanes. The 42-test Docker service suite passed.
- The repaired candidate was evaluated in isolation despite rejection to
  distinguish runtime correctness from gate behavior. Details and setup issues
  are in `pilot/voxel-open-world/real-pilot-v1/REPORT.md`.

### 2026-09-28 — Frozen repeated swarm comparison

- Pre-registered three repetitions of six arms before generation: broad vs
  split track tasks under legacy/focused prompts, plus a refactor with/without
  the pinned Codecraft item. The Dockerized preflight validated 24 contracts;
  the networkless checker passed good/broken self-test fixtures. Twenty-four
  live Galene/Jev task calls completed with no provider failures. Requests ran
  sequentially, so this was a quality comparison rather than a stress test.
- The frozen checker found 3/3 raw usable broad-focused track modules,
  0/3 raw usable modules in broad-legacy or either split arm because those
  returned whole Markdown fences, and 3/3 for both refactor arms. All 18
  integrated answers passed functional checks after exact outer-fence
  removal. Mean provider time: broad-focused 24.81 s, broad-legacy 19.45 s,
  split-focused 15.31 s summed, split-legacy 18.07 s summed. Three samples per
  arm do not establish a reliable speed or quality gain.
- Jev rejected all six broad track candidates despite functional passes;
  nine of twelve individual split candidates passed Jev. A post hoc geometry
  diagnostic found zero bad queries among 1,488 additional track queries.
  Repeating Jev on one unchanged near-threshold split candidate flipped its
  result pass/reject/pass. The skill and no-skill refactor arms both passed
  execution and Jev 3/3; the skill showed no acceptance gain. Raw metadata,
  hashes, complete score matrix, commands, and limits are in
  `pilot/swarm-deep-comparison/v1/REPORT.md`.
- Decision: keep focused prompting, skill selection, and fence normalization
  opt-in. Continue to use executable integration checks and record Jev
  disagreement. The full voxel game benchmark remains unrun.

### 2026-09-28 — Task-scoped prompt experiment and Jev diagnostics

- Added opt-in `focused_v1` task prompt while keeping `legacy` default and
  byte-compatible for existing contracts. It asks for one complete raw-format
  candidate, limits attention to the task objective, and calls out interfaces,
  allowed files, and checks. It grants no new worker capability.
- Added opt-in Jev per-check diagnostics (at most eight checks) in the same
  evaluation request. The four policy scores still decide passage. Missing
  diagnostic answers fail closed; a rejection records the lowest scored check
  as an advisory repair hint. Codex remains responsible for a new contract and
  executable integration. The live diagnostic smoke returned both requested
  scores and a passing four-score gate in 0.42 seconds for a trivial module.
- Ran one paired live `track-math` probe. Legacy: 693 completion tokens,
  10.75-second provider latency, Jev specification 0.35 and scope 0.67;
  focused: 449 tokens, 6.96 seconds, specification 0.32 and scope 0.61. Both
  were rejected. Candidate source was held only in container temporary storage
  and not executable-tested. This pair does not show quality improvement or a
  reliable speed gain. The next controlled run needs saved artifacts, task-level
  contracts, and Docker executable checks as set out in
  `docs/SWARM_ITERATION_LOOP.md`.
- Split the same track work into sample-generation and nearest-segment tasks.
  Both separate candidates passed Jev (specification 0.72/0.75); the combined
  source passed six functional checks after removing a Markdown fence from the
  second candidate, while the raw-format check failed. A later Jev evaluation
  of that normalized source rejected it at specification 0.62. The optional
  `normalize_code_fences` path records raw and canonical text but remains off
  by default because acceptance stability is unproven.
- Dockerized fake-boundary suite passed 39/39 after the prompt and diagnostic
  implementation, then 42/42 after repair-hint and optional fence wiring. A live focused-profile
  task passed through Galene, Jev, and the orchestration ledger: 18 completion
  tokens, 0 reasoning tokens, 0.55-second provider latency, and Jev diagnostic
  scores 0.91/0.97. It was a trivial arithmetic task, so it is boundary proof
  only. No `verified` Docker-socket profile was enabled.

### 2026-09-28 — Final-v1 protocol invalidation

- `pilot/voxel-open-world/final-v1/` is an exploratory prototype, not a valid
  direct-versus-swarm result. The direct Codex build was edited after its run
  ledger opened, while the shared browser harness also changed. The direct
  work session stayed open over the September 25–28 pause, so its six-hour
  budget cannot be reconstructed honestly. The final swarm lane is still the
  untouched starter with no Galene/Jev attempts. An explicit validity audit
  and viewer status now prevent the prototype being read as a final score.
- The direct prototype has 19 passing Dockerized Node tests and focused
  Chromium passes for map UI, 38 encounters, appearance, on-foot, vehicle,
  save/load, mission start/progress, and shop/police/first-aid interactions.
  These checks cover partial behavior only; no full acceptance category has
  been reviewed or credited. A new benchmark version must freeze the harness
  and execution loop before either lane begins.

### 2026-09-25 — Registered fresh final two-lane inputs

- Added `pilot/voxel-open-world/final-v1/manifest.json` with exact shared prompt,
  starter and inventory hashes, two lanes, fixed map projection, 13 required
  acceptance categories, and six hours of wall time per lane. The fresh run
  will score zone geometry and natural travel separately from labels and UI
  fast travel. This register does not itself prove gameplay.
- Initialized direct and swarm final-v1 directories from the same 12-file
  starter snapshot in Docker. The freeze verifier matched both lanes to the
  source and checked 160 zone names, 365 rectangles, and 39 cast names. Each
  starter passed its four Node tests in Docker. Added one shared browser
  inspection contract and an unrun 365-sample zone screenshot audit. The
  interface check failed the untouched starter as expected because its canvas
  lacks the required ID; Playwright discovered both tests. The map sampler
  produced 365 projected points across 160 names. A second initialization
  refused to overwrite the direct lane, and the subsequent freeze check still
  matched both starters. No implementation edits or scored final run have
  started, and the gameplay harness remains open.
- Expanded the shared final-v1 browser checks to cover on-foot controls,
  road/air/water vehicle input, position persistence, and 38 non-player
  encounters, in addition to the interface and 365-point map audit. Playwright
  discovers six checks; they have not passed on either final build because both
  lanes remain the untouched starter. The shared manual review protocol
  defines the additional observations needed for full category passes.
- Added a source-hash-checked final evidence index and a separate read-only
  side-by-side viewer on port 4174. The Dockerized scorer currently reports
  0/13 unverified checks for each unstarted lane. One Dockerized Chromium
  viewer check passed, and its rendered screenshot was inspected. This viewer
  does not substitute the exploratory pilot or claim game completion.

### 2026-09-25 — Expanded swarm atlas and refreshed comparison

- Submitted one bounded live Galene map module request with the original prompt,
  current swarm module, and a supplied 75-waypoint atlas interface. Run
  `c5e33709ee794c558115876de909f0ff` returned a 3,984-token candidate;
  Jev rejected it (reference .78, specification .34, scope .62, quality 2.11).
  Codex corrected county placement and biomes, roads, water, rural cast
  regions, and location controls before integration. The result is not
  Jev-approved autonomous swarm code.
- Both builds now stream eight canonical regions and render 75 markers projected
  from the same draft waypoint reference. Their separate Node suites, Docker
  builds, and three Chromium flows each passed. A full browser control audit
  recorded 8/8 canonical region visits and 38/38 non-player encounter IDs in
  each current source hash with no page errors; the post-hoc code/state scorer
  reports 10/10 each. These checks do not establish original street topology,
  distinct visual fidelity, natural travel to every marker, or all gameplay
  flows. The final comparison remains uncontrolled and incomplete.
- Browser aircraft testing found two input defects: the swarm sent `drive` for
  every vehicle, and the direct build dispatched `jump` while airborne. Both
  browser controls now climb and travel without page errors. Fast travel in the
  swarm build also refreshes the region HUD immediately. The strict split
  browser audit now passes 8/8 region visits and 38/38 non-player encounters
  for each current source hash. Earlier combined audit attempts timed out
  under software-rendered Chromium; splitting the lanes made failures visible
  without publishing partial coverage.
- A pinned, source-hash-checked zone catalog expanded map reference coverage to
  160 names and 365 original-game rectangles. A separate diagnostic finds only
  71 matching zone names in each current build and labels marker presence as
  insufficient for geometry or travel. The viewer displays this beside the
  smaller 75-location exploratory score. This post-build diagnostic is not a
  final pre-registered score.
- A browser watercraft check now loads prepared near-boat saves, enters the
  vehicles through visible controls, and records movement for both builds with
  matching source hashes. It does not verify natural marina access or a water
  route. The viewer labels that limit beside the other coverage evidence. A
  fixed 2.5-second input hold was intermittent in the full comparison run;
  the serial checks now poll saved movement before publishing and clear prior
  boat evidence at the start of a new run. The complete comparison suite passed
  4/4 in Docker after polling was added.

### 2026-09-24 — Two-build exploratory voxel comparison

- Copied one fictional Three.js starter into direct and swarm lanes after
  verifying the copies were equal, and recorded one shared prompt hash.
- Built a direct browser game and integrated four Galene candidates into a
  separate swarm game. All four nonempty candidates failed Jev; the first UI
  request timed out with no candidate. Codex repaired the candidates before
  executable checks. The swarm result is not Jev-approved.
- Docker evidence: direct 10 Node tests, build, and one gameplay Chromium flow;
  swarm 8 Node tests, build, and one gameplay Chromium flow; one side-by-side
  Chromium test with both apps loaded. A local read-only Docker server exposes
  the viewer at `http://localhost:4173` during this session.
- `pilot/voxel-open-world/BENCHMARK_REPORT.md` records run IDs, scores,
  integration repairs, and unmet full-prompt requirements. The district map
  inventory, all-cast route checks, air/water browser flows, full police/mission
  checks, numeric budget, and authorized long-play test remain open.
- A Docker-run post-hoc scorer now checks the same 10 code/state properties in
  each build and feeds the viewer. Both passed 7/10; each represents only 3/8
  draft canonical regions and 4/75 named locations. This is coverage evidence,
  not a pre-registered final score or proof of visual/browser completeness.
- Derived 75 approximate original-map waypoint coordinates from a pinned public
  zone table. The direct and swarm builds have 3/75 and 4/75 respectively with
  both a matching name and canonical region tag. Entrances, actual spatial
  placement, route topology, and playable full-map rendering remain unverified.
- A separate Dockerized Chromium audit drove every non-player character through
  each build's visible locate/interact controls and checked saved encounter IDs.
  Both builds recorded 38/38 with no page errors and visited only 3/8 canonical
  regions through fast travel. The initial immediate swarm HUD read undercounted
  regions; the corrected audit waits for the displayed region and passed on
  rerun. Natural travel, distinct appearance, and full-map geometry remain open.
- A later direct-only atlas iteration projected the 75 draft waypoints around
  eight region centers, preserved six gameplay anchors, rendered streamed
  landmark props, and added location travel controls. Direct passed 10 Node
  tests, a Docker build, and two Chromium flows, then a full browser audit:
  8/8 canonical UI region visits and 38/38 NPC saved encounters. The post-hoc
  static score is now 10/10 direct versus 7/10 swarm. These are uneven work
  snapshots; the direct landmarks use benchmark-supplied coordinates, and
  original road/district geometry plus equivalent swarm map work remain open.
- A loaded Docker run exposed a one-second polling limit in the existing
  13-task orchestration test. Its test-only deadline is now ten seconds; the
  complete Dockerized service suite passed 34/34 after the change.


### 2026-09-24 — Started voxel-world benchmark scaffold

- Created `pilot/voxel-open-world/` with a fictional seeded Three.js world,
  basic movement and camera, and Docker-only Node/build/Chromium checks.
- Drafted an official-source region/gameplay inventory, a 39-role cast roster,
  and explicit gaps in `BENCHMARK_SPEC.md`. No San Andreas map, implemented
  named cast, vehicles, missions, police, persistence, full acceptance suite,
  or scored swarm run exists yet.
- The starter's four Node tests, production build, and one Chromium test
  passed in Docker. These checks validate the scaffold only.


### 2026-09-24 — Added task-selected Codecraft guidance

- Pinned Codecraft commit `8702bdc26b2311ade21e6025f9edb62fd372c4e5`
  with eleven skill files, manifest hashes, and MIT notice. Codex explicitly
  selects one leaf item; the worker sees only a bounded excerpt. Unknown, root,
  or incomplete selections fail before dispatch. No-skill serialization and
  prompt behavior remain unchanged.
- The Dockerized fake-boundary suite passed 34/34. Built
  `codex-galene-swarm:skills-local` and confirmed the installed package resolves
  and injects `refactor-methods` / `Extract Method` without source mounts.
- No live Galene/Jev quality comparison or voxel-game benchmark has run for
  this feature. The benchmark inventory and harness remain the next workstream.

### 2026-09-24 — Tested Jev input granularity on one saved candidate

- Reused the pilot `track-math` candidate, stripped its Markdown fence, and sent
  the whole source and each of its two exact function blocks to live Jev with
  corresponding contract scope. The complete source and both blocks were
  rejected; the two-block aggregate stayed rejected.
- The samples block improved specification and scope scores, while the nearest
  block worsened them. See `pilot/circuit-sprint-3d/PILOT_EVIDENCE.md` for the
  scores and reproduction command. This is one paired exploratory case, not a
  basis for changing the production gate or claiming better output quality.

### 2026-09-24 — Tested a language-guide reference on the game pilot

- Generated one `track-math` candidate with the original contract and one with
  753 characters of relevant Learn X in Y Minutes JavaScript examples. Jev
  rejected both under the original contract. The excerpt candidate scored
  higher for specification compliance (0.48 versus 0.29), but did not pass.
- Appending the entire 21,010-character guide to Jev lowered reference
  integrity scores and left both candidates rejected. The guide-inclusive
  requests used more than 7,000 input tokens each.
- In isolated Node checks, the original-prompt candidate raised a
  `ReferenceError`; the excerpt-prompt candidate ran after fence removal but
  failed the raw-source and segment-midpoint checks. See the pilot evidence for
  exact scores and limitations. This is one sample per worker arm, so no
  generalized quality or cost claim follows.

### 2026-09-23 — Removed research-stage generation ceilings

- `max_tokens` is now optional and omitted from Galene requests by default;
  explicit positive values are forwarded without a product-imposed maximum.
- `GALENE_TIMEOUT_SECONDS=0` can disable the local provider-call deadline for a
  supervised experiment; the ordinary default remains 180 seconds.
- Removed fixed 12-task and 8-worker upper bounds. Worker count remains an
  operator setting, default 4; the service adds no rate-limit sleeps or retry
  throttling. Galene's own capacity and limits still apply.
- Retained prompt-field validation, response-size protection, and verifier
  resource limits because they protect the service rather than constrain model
  research. Added tests for an uncapped request, a 16,000-token request, and a
  13-task batch with nine configured workers.
- Built `codex-galene-swarm:research` and sent one uncapped live provider probe
  through the installed image. Galene returned content with `finish_reason=stop`,
  2 completion tokens, 0 reasoning tokens, and 426 ms observed latency. This
  verifies request acceptance, not large-output behavior or endpoint capacity.
- Reran the game track-module contract without `max_tokens` through MCP and
  mandatory Jev. Run `ab6ccd40cdb64be786d1b8efb0ec3cb1` returned a full
  3,564-token candidate (`finish_reason=stop`), then Jev rejected it for
  specification compliance 0.62. The output limit is no longer the observed
  blocker for this task; contract fidelity and gate outcome remain unresolved.

### 2026-09-23 — Circuit Sprint 3D real-work pilot

- Corrected the provider request for the Galene route: low reasoning effort,
  top-level `enable_thinking: false`, and the existing chat-template flag.
  A focused provider test was added; the Dockerized swarm suite passed 23/23.
- Ran two persistent-volume game-contract batches through MCP with mandatory
  Jev. Five nonempty candidates were rejected; one task returned no content.
  Earlier 4,000-token contracts exhausted their budget in reasoning. See
  `pilot/circuit-sprint-3d/PILOT_EVIDENCE.md` for run IDs and limits.
- Integrated three manually reviewed candidate modules with Codex-authored
  game code. The playable 3D game passed five Dockerized Node tests, a
  production build, and two Dockerized Chromium browser tests. Jev rejection
  remains a release blocker for claiming gate-approved swarm development.

### 2026-09-23 — Team pilot candidate work

- Recorded Linux/WSL, mandatory Jev, and the local `Galene/LLM` model alias in
  the pilot plan. Live route ownership remains to be confirmed.
- Added full prompt-field bounds, restart reconciliation, guarded cancellation,
  future cleanup, and safer provider error/truncation handling.
- Added an image-only release bundle and pinned the base/runtime dependencies.
- Ran the Dockerized suite: 22 passed, 0 failed, 0 skipped; built the local
  `0.2.0rc1` image; completed one credentialed live Galene + Jev smoke without
  exposing candidate text. No persistent team volume test was run.

### 2026-09-23 — Consolidated development documentation

- Reconciled the current scope against source, tests, Compose, and the live-smoke
  script.
- Added canonical product scope, architecture, development/operations, and this
  living implementation record.
- Documented exact state/cancellation/restart semantics and verifier privilege.
- Ran the Dockerized suite: 14 passed, 0 failed, 0 skipped.
- Did not change runtime behavior or enable the privileged verified profile.
