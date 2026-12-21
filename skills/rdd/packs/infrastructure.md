# infrastructure / devops

> Loaded by `rdd` when the task kind is `infrastructure` (infra / devops / cloud / IaC / CI-CD / deployment / observability).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- reproducible and declarative: infrastructure as code, pinned versions, no snowflake steps
- an explicit deploy path AND a rollback path
- observability: logs, metrics, traces, alerts, and the SLOs they defend
- secrets managed (a vault / secret store), never in plaintext or committed env
- least-privilege IAM and stated network boundaries
- disaster recovery: backups, and a restore that has actually been tested
- cost awareness: the cost driver named and bounded

## Pitfalls - hunt these
- manual / snowflake setup that cannot be reproduced
- no rollback path; no tested restore
- no observability or alerting - an outage is noticed by users first
- secrets in plaintext, env files, or the repo
- over-broad IAM permissions; an open network boundary
- unpinned versions; an unbounded cost driver
