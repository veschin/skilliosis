# CLI / tool

> Loaded by `rdd` when the task kind is `cli` (a command-line tool / script / dev tooling / automation).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- a clear command surface: subcommands, args, flags, and their defaults
- an I/O contract: stdin / stdout / stderr, correct exit codes, and a machine-readable (--json) output
- actionable help and error messages (what happened + what to do next)
- safety for destructive actions: a --dry-run and a confirmation
- config + cross-platform assumptions made explicit (paths, shells, env)
- composability: quiet / verbose, pipe-friendly output, idempotent re-runs

## Pitfalls - hunt these
- unclear flags or no --help; a flag that secretly does two things
- wrong or missing exit codes (success reported on failure)
- noisy, unstructured output that cannot be piped or parsed
- a destructive action with no confirm / dry-run
- an unhelpful error ('something went wrong') with no next step
- a hidden platform assumption (a path separator, a shell builtin)
