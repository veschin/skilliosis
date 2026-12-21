# security

> Loaded by `rdd` when the task kind is `security` (threat modeling / auth / hardening / audit / secrets / data protection).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- a threat model: the assets, the adversaries, the attack surface, and the trust boundaries
- authentication, authorization, and least privilege at every boundary
- input validation and output encoding against injection / XSS / deserialization
- secrets and key management with rotation, and a fail-CLOSED posture
- defense in depth - no single control is the only thing standing
- auditability and the abuse cases (not just the happy path)
- data protection: encryption at rest and in transit, and PII minimization

## Pitfalls - hunt these
- no threat model - controls with no stated adversary
- authorization gaps / IDOR; trusting client-supplied input
- an injection / XSS / deserialization surface
- secrets mishandled; a fail-OPEN default
- no audit trail; over-broad permissions
- PII exposed at rest or in logs
