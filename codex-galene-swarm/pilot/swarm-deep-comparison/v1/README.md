# Swarm comparison v1

Read [PRE_REGISTRATION.md](PRE_REGISTRATION.md) for the frozen design and
[REPORT.md](REPORT.md) for the outcome. The project-local JSON files hold every
safe request and evaluation result; generated source and credentials remain
outside Git.

The comparison runner performs 24 external, potentially billable Galene/Jev
requests. It is complete; rerunning it creates a new experiment and should use
a new version directory. The frozen harness can be inspected without network:

```bash
rtk docker run --rm --network none --user 1000:1000 -v "$PWD":/app:ro -w /app node:26-alpine node pilot/swarm-deep-comparison/v1/check.mjs --self-test
```

The recorded attempts were scored in a networkless Node container. The
post-run `summarize.mjs` checks source and candidate hashes before aggregating
the results. The exact commands and outputs are captured by the report and
the local ignored artifact directory.
