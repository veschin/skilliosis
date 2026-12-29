# infrastructure / devops

> Loaded by `rdd` when the task kind is `infrastructure` (infra / devops / cloud / IaC / CI-CD / deployment / observability).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- reproducible and declarative: infrastructure as code, pinned versions, no snowflake steps
- project-scoped read-only scout (`current_state.json` + link/dependency map of mounts, hardlinks, hooks, ports, firewall chains) and calibrated `current vs desired` verifier before any live mutation
- an explicit deploy path AND a rollback path (timed dead-man's-switch auto-rollback for network/firewall edits)
- observability: logs, metrics, traces, alerts, and the SLOs they defend
- secrets managed (a vault / secret store), never in plaintext or committed env
- least-privilege IAM and stated network boundaries
- disaster recovery: backups, and a restore that has actually been tested
- cost awareness: the cost driver named and bounded

## Pitfalls - hunt these
- manual / snowflake setup that cannot be reproduced
- mutating live hosts before scouting hidden links (hardlinks, bind-mounts, Secure Boot hooks, Docker `DOCKER-USER` bypass, hardware ring limits) -> causes 80% stalls
- no rollback path; no tested restore; network/firewall changes without timed auto-rollback
- no observability or alerting - an outage is noticed by users first
- secrets in plaintext, env files, or the repo
- over-broad IAM permissions; an open network boundary
- unpinned versions; an unbounded cost driver
