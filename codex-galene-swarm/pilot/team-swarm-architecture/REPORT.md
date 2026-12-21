# Team-board architecture pilot

**Date:** 2026-09-28

This pilot used Galene to author the new team runtime modules and narrow
repairs. Codex created task contracts, inspected and mechanically integrated
Galene-authored lines, ran Docker checks, and maintained the board/docs. The
service itself still returns candidate text and cannot write the worktree.

## Live boundary evidence

- Installed-image MCP board `df0df461-2954-4148-94bd-9648e02e5b77` exposed
  24 specialist identities. The algorithms specialist made two Galene calls.
  Jev rejected its draft review, then passed the revised complete candidate at
  the separate final gate. The task reached `candidate_ready`; no code was
  applied or executable-tested from this smoke task.
- A two-task self-repair board `6495c0e5-44ed-496c-a360-0a9841cdb7d1`
  produced a security-reviewer patch that passed Jev and a storage patch that
  failed Jev. Only the approved feedback-validation lines were integrated.
- Board `ae51ab39-abb1-48b8-b14d-5f8fee0ead09` passed the storage-permission
  repair through Jev. Its generated test-file task failed during revision and
  was not integrated.
- Board `5677c851-238b-4bf6-8f60-5e7bdaa7b9ae` passed an atomic same-agent
  claim repair through Jev. Two empty-content defense attempts were rejected
  and were not integrated.
- A later feedback-test candidate was rejected by Jev (reference 0.80,
  specification 0.47, scope 0.68, quality 2.17/3) and was not integrated.

Some Galene-approved unified diffs had malformed hunk headers or Markdown
fences. Codex mechanically applied only their exact authored code lines after
review, rather than treating Jev approval as patch syntax proof. Generated
candidate artifacts, contract drafts, and local ledgers remain ignored.

## Executable checks

- Full Dockerized suite: 56/56 passed after the later repairs.
- The rebuilt installed image exposed all 13 MCP tools and the feedback guard.
- Docker fake-boundary probes covered dependency unlock, bounded handoff,
  separate agent history, Jev revision/final gate, acceptance and retry,
  dynamic todo addition, cancellation while a provider call is in flight,
  empty-database mode `0600`, and overlapping same-agent claims.
- The live smoke proves the installed MCP/Galene/Jev path for one specialist.
  It does not prove 24 simultaneous calls, quality improvement, game delivery,
  or repository-level integration.

## 2026-09-29 regression and provider-boundary follow-up

Galene authored the team prompt repair, coordinator content guard, and the new
permanent regression tests. Codex provided contracts, mechanically integrated
the selected candidates, and ran Docker checks. Every final integrated code
candidate passed a live Jev gate and its applicable executable check. Several
intermediate candidates passed Jev but failed executable tests, so they were
repaired by Galene before integration. The coordinator now rejects malformed
initial and revised custom-provider results before final Jev evaluation.

The Dockerized suite passed 67/67 tests. The new tests keep exact-hash
dependency unlock, Jev-blocked successors, retry and board reopening,
cancellation races, overlapping claims, restart reconciliation, and empty
provider output under regression coverage. This is fake-boundary evidence;
the earlier installed-image live task remains the live Galene/Jev evidence.
The rebuilt installed image also passed a local prompt/content-guard smoke
without calling external services.
