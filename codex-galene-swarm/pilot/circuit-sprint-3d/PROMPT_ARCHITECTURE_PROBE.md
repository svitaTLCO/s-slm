# Swarm prompt and task-granularity probe — 2026-09-28

This is exploratory evidence, not the voxel benchmark. All calls used the
configured live Galene route and `jev-latest`; generated source was not printed
to command output. The exact task contracts and scripts are in
`scripts/compare_prompt_profiles.py` and `scripts/probe_split_track.py`.

## Same contract, different worker prompt

Both arms used the same `track-math` task contract (SHA-256
`316348cd3dfa5ecd6b03ac34d1d99c9ba371b227f140361abefd38dc9be1c05f`),
2,800 maximum completion tokens, and the same Jev questions. The arms ran
sequentially once; order was not randomized. Candidate source was discarded
with the probe container, so executable quality was not checked.

| Arm | Galene request | Completion tokens | Provider seconds | Jev reference | Specification | Scope | Quality | Gate |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Legacy | `chatcmpl-8bf3f6e12eb7e488` | 693 | 10.75 | .92 | .35 | .67 | 2.04 | Rejected |
| Focused v1 | `chatcmpl-aedf4525e614d9b8` | 449 | 6.96 | .94 | .32 | .61 | 1.79 | Rejected |

The focused prompt was shorter and faster in this one pair, but scored worse
on specification, scope, and quality. It is not promoted as the default.

## Two narrower function contracts

`probe_split_track.py` asked for `makeTrackSamples` and `nearestTrackPoint` as
separate code candidates. Each candidate was evaluated independently against
its own contract, with three optional diagnostic questions in the same Jev
request. Both requested `focused_v1`, 1,600 maximum completion tokens, and
no selected Codecraft item because these were new modules, not refactors.

| Task | Galene request | Completion tokens | Provider seconds | Jev specification | Gate | Raw format |
|---|---|---:|---:|---:|---|---|
| Samples | `chatcmpl-900af870e670ba5c` | 126 | 2.26 | .72 | Passed | Plain code |
| Nearest | `chatcmpl-96999c30c470f6c2` | 549 | 8.70 | .75 | Passed | Whole Markdown fence |

Candidate SHA-256 values were
`042f5ee84c230a226f276e56a5b77ae8c67a8733205ca3fc19b2ca9ac553ad41`
and `09e82b45da9fa671ee780f43ed2aa16d361e4478a3e8e9ef750187c066eaf7d0`.
The original candidates and JSON summary are in ignored local
`data/split-track-probe-20260928/`; they are not committed.

After removing the second answer's enclosing fence, a networkless Docker Node
check found exact exports, the requested 240 finite samples, finite nearest
queries with unit tangents, and correct segment-midpoint projection. The
raw-format check failed, so the combined candidate was not directly ready to
integrate. A later Jev request on the normalized nearest source returned
reference .95, specification .62, scope .80, quality 2.30 and **rejected** it.
Its normalized SHA-256 was
`e1dff2853545b7776f94092cde656f0dc50eecf348a583aa3a3d930d08fbe19c`.
This one repeated judgment shows score sensitivity; no policy threshold was
changed. Optional fence normalization remains off by default.

## Live integrated path

An unrelated tiny arithmetic task ran through `SwarmOrchestrator` with
`focused_v1`, mandatory Jev, and two diagnostic questions. Ephemeral run
`363974f2756f4b6f8d9ebb552423bae8` passed; the provider used 18 completion
tokens and 0 reasoning tokens in .55 seconds, and Jev returned specification
.88 with diagnostic scores .91/.97 in .59 seconds. The run's temporary SQLite
ledger was destroyed with the container. This proves the new fields reached
the live boundary, not that the game benchmark will improve.
