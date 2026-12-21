# Circuit Sprint 3D pilot evidence

**Date:** 2026-09-23. **Status:** playable first slice; swarm quality gate did
not pass the game contracts.

## Swarm runs

Codex sent bounded JavaScript contracts through the installed MCP service to
the internal Galene `Galene/LLM` route. The service used the mandatory Jev gate
and stored responses in the dedicated local Docker volume
`circuit-sprint-swarm-ledger`. The endpoint owner has not independently
confirmed which deployment backs that route.

| Run ID | Contracts | Result |
|---|---|---|
| `6419e618df6044609494ba86f8e5c64a` | Race loop, track world, vehicle physics | Two candidates rejected by Jev; vehicle physics returned no content |
| `0a2b2202b2094b4a810179f4772ad8bf` | Car mesh, keyboard input, track math | Three candidates rejected by Jev |
| `ab6ccd40cdb64be786d1b8efb0ec3cb1` | Track module, no task token ceiling | Full 3,564-token candidate returned; Jev rejected |

The first larger contracts were also tried with a 4,000-token ceiling and
returned no usable content after consuming the budget as reasoning. A direct
provider probe showed that top-level `enable_thinking: false`, together with
the existing chat-template flag, produced answer text on this route. The
provider now requests low reasoning effort and sets both nonthinking flags.
The adapter change has a focused unit test and the full swarm suite passes.

After removing the product's fixed token ceiling, the track task returned a
12,309-character candidate with `finish_reason=stop`, 3,564 completion tokens,
zero reasoning tokens, and about 80 seconds provider latency. Jev reported
reference integrity 0.85, specification compliance 0.62, scope control 0.82,
and quality 2.4/3. The gate failed on specification compliance. This shows the
ceiling was a real research constraint, but its removal alone did not make the
track candidate acceptable. The endpoint may still impose its own limits.

Jev rejected all six nonempty game candidates. Codex manually inspected the
smaller car-mesh, keyboard-input, and track-math candidates, stripped response
fences, and used them as starting points for three modules. Codex implemented
the track, vehicle physics, race rules, UI, and integration, then validated the
whole game. **No game candidate passed the mandatory Jev gate; this is not an
autonomous swarm success or a gate-approved promotion.** The experiment
demonstrates model output and orchestration, while identifying task sizing,
contract fidelity, and gate calibration as release blockers for this workload.

## Jev block-size probe (2026-09-24)

To test whether a smaller input changes the gate result without generating a
different candidate, `scripts/compare_jev_blocks.py` re-read the original
`track-math` candidate from the pilot ledger. It removed the enclosing Markdown
fence for every new request, evaluated the complete source against the original
contract, then evaluated each of its two exported functions against the subset
of that contract specific to the function. The source was split without changing
its code. The pilot ledger was mounted read-only; no candidate text was logged.
This was three external Jev requests, one per variant.

| Variant | Characters | Reference | Specification | Scope | Quality / 3 | Gate |
|---|---:|---:|---:|---:|---:|---|
| Complete source, fence removed | 1,826 | 0.95 | 0.35 | 0.65 | 1.82 | Rejected |
| `makeTrackSamples` block | 552 | 0.93 | 0.64 | 0.86 | 2.24 | Rejected |
| `nearestTrackPoint` block | 1,272 | 0.92 | 0.32 | 0.47 | 1.38 | Rejected |

Both block gates must pass for the task to pass; the aggregate remained
rejected. The original, fenced pilot evaluation scored 0.33 for specification
and 0.67 for scope. Removing the fence did not materially change its rejection.
The samples block improved two scores, but the nearest-point block got worse.
This single candidate and one call per variant do not establish a general
effect of block size. The block contracts also narrow the evaluation question,
so the scores are not a direct code-quality comparison. No production Jev policy
or orchestrator behavior was changed.

Reproduce with the existing `codex-galene-swarm:research` image and the pilot
ledger volume; `.env` must contain a valid TypeSafe API key. This makes three
external, potentially billable Jev requests:

```bash
rtk docker run --rm --env-file .env \
  --mount type=volume,source=circuit-sprint-swarm-ledger,target=/ledger,readonly \
  --mount type=bind,source="$PWD/scripts/compare_jev_blocks.py",target=/app/scripts/compare_jev_blocks.py,readonly \
  --entrypoint python codex-galene-swarm:research \
  /app/scripts/compare_jev_blocks.py --live
```

## Learn X in Y Minutes reference probe (2026-09-24)

`scripts/probe_learnx_reference.py` fetched the English JavaScript guide from
[the source repository](https://github.com/adambard/learnxinyminutes-docs/blob/master/javascript.md)
and used four short, exact excerpts about arrays, objects, loops, and functions
(753 characters) in one worker prompt. It generated a second candidate from the
same `track-math` contract without excerpts. Both candidates were evaluated
against the **original contract** with the normal Jev request and again with
the full guide appended as untrusted reference data. The fetched guide had
21,010 characters and SHA-256
`35060656a3c929e41d4d0359db59604d4b4e53dbccfc0b57c17c72db2f83ffc9`.
The guide is [CC BY-SA 3.0](https://github.com/adambard/learnxinyminutes-docs/blob/master/LICENSE.txt);
it was not copied into this repository.

| Worker prompt | Jev reference | Reference | Specification | Scope | Quality / 3 | Gate |
|---|---|---:|---:|---:|---:|---|
| Original | Contract only | 0.93 | 0.29 | 0.61 | 1.79 | Rejected |
| Original | Full guide | 0.72 | 0.30 | 0.62 | 1.81 | Rejected |
| Short excerpts | Contract only | 0.94 | 0.48 | 0.72 | 1.96 | Rejected |
| Short excerpts | Full guide | 0.73 | 0.30 | 0.58 | 1.79 | Rejected |

The full-guide Jev requests used 7,339 and 7,171 input tokens, respectively.
Each worker prompt was sampled once, so candidate differences may reflect
sampling variation. No arm passed the Jev policy.

`scripts/check_track_math_probe.mjs` then ran each candidate in its own
read-only, networkless Node container. The original-prompt candidate was raw
source but raised a `ReferenceError`. The excerpt-prompt candidate required
removing a Markdown fence; afterward it passed the sample-count and finite
query checks, but failed a segment-midpoint nearest-point check. Neither
candidate satisfied the full task contract. The raw candidates remain only in
the ignored local `data/` directory; neither text nor credentials were logged.
The experiment did not change the worker, Jev gate, or task policy.

## Executable evidence

| Check | Result | Boundary |
|---|---|---|
| Swarm Docker suite | 23 passed | Contract, provider, MCP, orchestration, and fake verifier tests |
| Game Node suite | 5 passed | Track, mesh, controls, car bounds, AI three-lap completion |
| Production build | Passed | Vite output generated; Three.js bundle size warning remains |
| Chromium browser suite | 2 passed | Render, solo start/drive/timer/pause, two-player controls and HUD |
| Visual inspection | Passed | Rendered 1280×800 start and paused-race screenshots inspected; [race screenshot](screenshots/racing.png) committed |

The browser check used software WebGL in
`mcr.microsoft.com/playwright:v1.63.0-noble`. Its first attempt timed out after
taking a screenshot before the solo click; moving screenshots after the
interaction checks yielded two passing runs. The race completion result is
covered by the simulation test, not by a full-length browser race. Human play
feel, sustained frame rate, real GPU behavior, and cross-machine Linux/WSL
installation remain to be evaluated with the team.

## Reproduction

Run the commands in [README.md](README.md). `npm ci` consumes the committed
lockfile. The browser test saves screenshots under ignored `artifacts/`.
Candidate text stays in the dedicated volume and ignored local `candidates/`;
the repository records only contract inputs and aggregate outcomes.
