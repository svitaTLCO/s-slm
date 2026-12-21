# Swarm task and review loop

Use this loop for the next voxel benchmark. It governs Codex's orchestration;
the service remains a bounded candidate generator and evaluator.

1. **Architecture brief.** Codex writes the module boundaries, data shapes,
   coordinate system, and integration tests before dispatch. Split by an
   independently implementable interface. A worker should see one module or
   function contract, not the entire game prompt as its objective.
2. **Contract.** Give each task an exact output kind, allowed files, interface
   signatures, at most a few observable acceptance checks, and only the source
   excerpts needed to solve it. Select a Codecraft item only for a relevant
   refactor or design pattern. Record a no-skill choice for construction work.
3. **Generate.** Submit independent tasks concurrently. Use `focused_v1` as an
   experimental arm, with `legacy` as the control. Keep model, temperature,
   completion budget, Jev policy, and task content fixed across paired arms.
4. **Evaluate.** Jev receives one complete candidate per task. An opt-in sole
   outer code fence may be normalized with the raw answer retained. Ask for optional
   per-check diagnostics in that same request. The four existing policy scores
   decide semantic passage. The result may include an advisory `repair_hint`
   naming the lowest scored check. Jev cannot prove executable behavior.
5. **Inspect and repair.** Codex examines the actual candidate and failed
   check, then submits a new, bounded contract if a repair is worthwhile.
   Record the old run/task ID and the changed context. Do not silently retry,
   merge a rejected candidate, or erase no-content attempts. Limit retries in
   the benchmark manifest before the run.
6. **Integrate.** Codex applies reviewed candidates to its own checkout, runs
   Dockerized module and browser checks, and records integration repairs and
   elapsed time. Only integrated executable evidence can satisfy benchmark
   categories. Dependent tasks start after their interface has stabilized.

The first paired prompt probe on 2026-09-28 used the same `track-math` contract
and Jev policy. Legacy produced 693 completion tokens in 10.75 seconds;
`focused_v1` produced 449 in 6.96 seconds. Both were Jev-rejected. Focused
specification and scope scores were lower (0.32 and 0.61 versus 0.35 and
0.67). One pair gives no quality or speed generalization. It motivates
smaller contracts and executable review, not promotion of `focused_v1`.

A second exploratory probe split the track module into `makeTrackSamples` and
`nearestTrackPoint` contracts. Both raw candidates passed Jev (specification
0.72 and 0.75) in separate requests. The first was raw code; the second was
wrapped in a Markdown fence. After removing only that fence, their combined
module passed seven functional checks, including exact exports, finite
queries, and segment-midpoint projection. The raw-format check failed. A
separate Jev call on the normalized second source then rejected it at 0.62
specification, illustrating score variability. This suggests smaller contracts
can help, but two tasks and a small geometry fixture do not establish a
repeatable gain. Keep raw responses, normalized source, run IDs, and executable
results together in the next controlled experiment.
The run IDs, hashes, scores, and executable check details are recorded in
`pilot/circuit-sprint-3d/PROMPT_ARCHITECTURE_PROBE.md`.

For a valid benchmark, freeze this loop, contract set, harness, and budget
before either game build begins. The invalid `final-v1` direct prototype is
useful for fixture design but must not seed a scored lane.

The subsequent [three-repeat comparison](../pilot/swarm-deep-comparison/v1/REPORT.md)
found that focused prompting made broad code directly usable in 3/3 attempts
but did not improve its Jev passage or time. Split work reduced summed tokens
and provider latency on the track fixture, yet every split integration needed
outer-fence removal. The selected Codecraft item did not improve refactor
acceptance. Jev's near-threshold status flipped on unchanged source. Keep all
three features opt-in while the next, larger benchmark is designed.
