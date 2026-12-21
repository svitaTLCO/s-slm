# Swarm comparison v1 — 2026-09-28

**Decision:** Keep the legacy worker prompt and Codecraft selection opt-in.
Use smaller task contracts where interfaces are independent, but do not claim
they improve integrated quality from this fixture. Treat Jev as a semantic
gate signal that needs executable review, especially near its threshold.

## Method

The [pre-registration](PRE_REGISTRATION.md) froze three repetitions of six
arms before live generation: a complete track module versus two function
contracts, each under legacy and focused worker prompts; and one behavior-
preserving refactor with versus without the pinned `Extract Method` item.
Twenty-four Galene calls and 24 Jev evaluations ran sequentially under the
same provider route, temperature, reasoning settings, and Jev policy. Jev
graded the base task contract in every arm. Every generated source was checked
by a frozen networkless Docker Node harness; exact whole-response fence
removal was measured separately. There were no provider failures or retries.
The run lasted from 09:48:18 to 09:53:04 UTC. The configured model alias was
`Galene/LLM`; this run did not attest its backend model identity.

## Results

Each count is out of three integrated repetitions. Time and tokens are means
per integrated attempt; split attempts sum their two sequential tasks. Jev
pass means every constituent task passed the four-score policy.

| Arm | Raw executable pass | Pass after exact fence removal | All Jev tasks pass | Mean completion tokens | Mean provider seconds | Mean total seconds |
|---|---:|---:|---:|---:|---:|---:|
| Broad, legacy | 0/3 | 3/3 | 0/3 | 850 | 19.45 | 20.10 |
| Broad, focused | **3/3** | 3/3 | 0/3 | 1,050 | 24.81 | 25.76 |
| Split, legacy | 0/3 | 3/3 | 2/3 | 757 | 18.07 | 19.64 |
| Split, focused | 0/3 | 3/3 | 1/3 | **624** | **15.31** | **16.51** |
| Refactor, no skill | 3/3 | 3/3 | 3/3 | 211 | 5.54 | 7.26 |
| Refactor, Codecraft | 3/3 | 3/3 | 3/3 | 212 | 5.29 | 6.29 |

The raw-format failures came from whole Markdown fences: 3/3 broad-legacy
and 3/3 in each split profile. Focused prompting removed that failure for the
broad module but not for the split functions. Its broad outputs used more
tokens and took longer than legacy. Split-focused used the fewest tokens and
least summed provider time on this fixture, yet none of its integrated answers
were directly usable as raw source. These are descriptive measurements from
three runs, not statistically reliable latency or quality estimates. Requests
were sequential, so this report does not measure parallel swarm wall time.

The two refactor arms passed the same behavior cases and Jev gate in every
run. The Codecraft arm did not improve acceptance or token use here. Its mean
total time was lower by about one second in these three calls; the sample is
too small to attribute that difference to the skill. The plain refactor's
Jev specification scores were .92–.94, versus .75–.77 with the skill item.
The skill arm returned the same candidate hash in all three repetitions.

## Gate and checker disagreement

All six broad track candidates failed Jev, including the three focused
outputs that passed every frozen raw-format and functional check. Their Jev
specification scores ranged from .28 to .52. The split tasks produced nine
Jev passes out of twelve individual candidates, but every integrated split
answer required removing at least one whole fence. The frozen checker covers
the declared functions and common geometry behavior; it cannot prove every
maintainability or visual property that Jev may consider.

A separate **post hoc** diagnostic tested counts 3, 17, 32, and 240 and 124
queries per track output, including the closing segment and deterministic
random points. All twelve track outputs had zero bad queries. This strengthens
the functional observation but was not part of the pre-registered primary
score.

Jev was called three additional times on each of two unchanged candidates.
The unchanged broad candidate stayed rejected, with specification .34–.42.
The unchanged split nearest-point candidate scored .71, .68, and .75 for
specification and flipped **pass → reject → pass** at the .70 threshold. One
repeated candidate does not calibrate the full gate, but it shows that a
single near-threshold result can change without a code change. The opt-in
fence normalization and per-check diagnostic paths remain experimental.

## What this changes in the swarm workflow

1. Codex should decompose work at stable interfaces and score the **integrated
   result**, rather than treating separate Jev passes as a complete feature.
2. Keep `focused_v1` opt-in. It improved raw formatting for the broad module
   but was slower there; splitting with the same prompt saved tokens but did
   not produce directly usable raw outputs in this fixture.
3. Keep Codecraft selection explicit. This refactor showed no acceptance gain;
   construction tasks correctly used no skill item.
4. Persist candidates and Jev evidence even on rejection. Test plausible
   rejected candidates in Codex's isolated Docker workflow, because the
   semantic gate and executable checks measure different things. Do not treat
   a test pass as a waiver of a mandatory Jev policy for release.
5. Improve output-format reliability and evaluate near-threshold Jev
   stability before promoting a new automatic retry or default normalization
   policy. Any such policy needs a separately registered comparison.

## Evidence and limits

The project-local [attempt metadata](attempts.json), [frozen checks](checks.json),
[summary](summary.json), [post hoc geometry diagnostics](diagnostic.json), and
[Jev repeat calls](jev-repeat.jsonl) contain hashes, request IDs, scores, and
failure details without candidate bodies or credentials. The raw candidate
files are in ignored local `data/swarm-deep-comparison-v1/`. The source hashes
in [header.json](header.json) match the pre-registration; the summarizer also
verified every candidate hash and all 24 attempt rows.

This is a small JavaScript geometry and refactor fixture with three repetitions
per arm. It does not measure browser integration effort, visual quality, full
game construction, hardware utilization, or the actual backend identity behind
`Galene/LLM`. It is not the invalid `voxel-open-world/final-v1` game result.
