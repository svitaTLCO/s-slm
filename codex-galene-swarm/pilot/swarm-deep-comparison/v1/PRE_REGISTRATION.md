# Comparison v1 pre-registration

Frozen before the first live comparison call on 2026-09-28.

| Input | SHA-256 |
|---|---|
| `manifest.json` | `21ef44041ba10b41a75315316d2baa32c4a2a34e335ffacfb409414ed3454e0c` |
| `check.mjs` | `949a5c7555347673dccec80fae3ef382477aa505c1b235d89c587b844fc81ea9` |
| `run.py` | `2350cd12ba53eb4a4c95989fe7b8f62dacfe66b3a9a7c428a73db8f2571659fd` |

The Dockerized preflight resolved all contract and selected-skill combinations:
three repetitions, six arms per repetition, 24 maximum Galene calls and 24
maximum Jev calls. The networkless Node checker passed its positive and
negative self-test before any candidate was generated.

Primary outcome: the fraction of repeated integrated outputs passing every
executable check **including raw format**. Secondary outcomes: functionally
passing source after only exact outer-fence removal, all constituent Jev gates
passed, completion tokens, provider and Jev latency, and generation failures.
Broad and split track arms are compared at the integrated module level; the
skill experiment compares the same refactor task with and without one pinned
Codecraft item. Jev always grades against the base task contract, so prompt
profile and skill metadata cannot change its acceptance wording.

The requests run sequentially in the recorded order to avoid a load test.
This means summed task latency is observed, while parallel swarm wall time is
not measured. One provider route and one Jev policy are used; the exact backend
behind the configured Galene alias is not independently attested. A result on
these two small tasks is a local engineering signal, not evidence that the
full voxel game will be completed or that one profile is generally superior.

Candidate bodies and complete attempt metadata are copied from the finished
container to ignored local `data/swarm-deep-comparison-v1/`. The project
report will contain hashes, scores, timings, and failure descriptions, not
generated source or credentials. There are no retries, omitted attempts, or
changes to this manifest and checker within this comparison version.
