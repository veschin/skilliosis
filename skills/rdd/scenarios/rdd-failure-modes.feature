Feature: Failure modes and self-check

  @P0 @bad
  Scenario: Text instead of card is rejected
    Given an agent starts a task
    When the first visible output is prose about the result
    Then the card rule fails
    And the fix is a picture in chat
    And invariant: the first visible output is a picture

  @P0 @bad
  Scenario: Done reported before audit is rejected
    Given all tasks are checked
    When the final audit has not compared the card, scenarios and constraints
    Then the report says "audit not started"
    And completion is rejected
    And invariant: done requires the final audit

  @P0 @bad
  Scenario: Failed gate blocks descendants
    Given gate G1 failed
    When task 02 depends on G1
    Then task 02 is not started
    And the failure blocks every descendant
    And invariant: a failed gate blocks descendants

  @P1 @bad
  Scenario: Failure mode is rejected: Text about the result instead of the result
    Given a task output matches the failure "Text about the result instead of the result"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Replace the prose with the picture, diff or code"

  @P1 @bad
  Scenario: Failure mode is rejected: A path to an agent-made file offered as the report
    Given a task output matches the failure "A path to an agent-made file offered as the report"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Put the picture or the excerpt in the chat"

  @P1 @bad
  Scenario: Failure mode is rejected: An image file rendered for a non-visual subject
    Given a task output matches the failure "An image file rendered for a non-visual subject"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Use the in-chat form: diff, JSON, code, table, tree or scheme"

  @P1 @bad
  Scenario: Failure mode is rejected: Three minutes pass without the card
    Given a task output matches the failure "Three minutes pass without the card"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Stop reading and drafting; show the card on what is at hand, the rest as assumptions"

  @P1 @bad
  Scenario: Failure mode is rejected: Five read calls spent before the card
    Given a task output matches the failure "Five read calls spent before the card"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Show the card at once"

  @P1 @bad
  Scenario: Failure mode is rejected: The environment probed before a large card
    Given a task output matches the failure "The environment probed before a large card"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Not needed: the card comes from the request, the environment is studied after agreement"

  @P1 @bad
  Scenario: Failure mode is rejected: Other skills or packs read before the card
    Given a task output matches the failure "Other skills or packs read before the card"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Not allowed before the card; they come after agreement"

  @P1 @bad
  Scenario: Failure mode is rejected: The card or a plan restated on a mid-work message
    Given a task output matches the failure "The card or a plan restated on a mid-work message"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Report progress: N of M tasks, next task, picture of the finished element"

  @P1 @bad
  Scenario: Failure mode is rejected: A question about what the agent can find itself after agreement
    Given a task output matches the failure "A question about what the agent can find itself after agreement"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Record the assumption in the card and continue"

  @P1 @bad
  Scenario: Failure mode is rejected: The turn ends on a card without a question
    Given a task output matches the failure "The turn ends on a card without a question"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Continue in the same turn: the first working call comes right after the card"

  @P1 @bad
  Scenario: Failure mode is rejected: Work continues after a card with a question
    Given a task output matches the failure "Work continues after a card with a question"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "End the turn; wait for the owner"

  @P1 @bad
  Scenario: Failure mode is rejected: Guesses stated as facts in the card
    Given a task output matches the failure "Guesses stated as facts in the card"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Mark them as assumptions inside the card"

  @P1 @bad
  Scenario: Failure mode is rejected: Stack chosen before the hard requirement
    Given a task output matches the failure "Stack chosen before the hard requirement"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Return to the result; isolate the uncertain constraint"

  @P1 @bad
  Scenario: Failure mode is rejected: Only the happy path shown
    Given a task output matches the failure "Only the happy path shown"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Add failure, interruption and recovery"

  @P1 @bad
  Scenario: Failure mode is rejected: One green probe stands in for the product
    Given a task output matches the failure "One green probe stands in for the product"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Mark only what ran as proven; keep integrated checks open"

  @P1 @bad
  Scenario: Failure mode is rejected: A phase is sold as a product
    Given a task output matches the failure "A phase is sold as a product"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Name who uses the result independently; regroup by that result"

  @P1 @bad
  Scenario: Failure mode is rejected: Preparation reported as delivery
    Given a task output matches the failure "Preparation reported as delivery"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Report only usable increments with evidence"

  @P1 @bad
  Scenario: Failure mode is rejected: Work stops on a decision the owner already delegated
    Given a task output matches the failure "Work stops on a decision the owner already delegated"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Record the assumption and continue; hand the questions over with the result"

  @P1 @bad
  Scenario: Failure mode is rejected: An owner remark reopens the design
    Given a task output matches the failure "An owner remark reopens the design"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Add a claim task against the pinned card; do not redesign"

  @P1 @bad
  Scenario: Failure mode is rejected: Tasks closed without the audit
    Given a task output matches the failure "Tasks closed without the audit"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Run the full comparison with the card; reopen each discrepancy"

  @P1 @bad
  Scenario: Failure mode is rejected: A phase plan or component list sold as a result
    Given a task output matches the failure "A phase plan or component list sold as a result"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Compile epics from leaf tasks; name the beneficiary and the end-to-end check"

  @P1 @bad
  Scenario: Failure mode is rejected: A task or stage starts before TZ and scenarios
    Given a task output matches the failure "A task or stage starts before TZ and scenarios"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Audit or reconstruct TZ; write bad paths first"

  @P1 @bad
  Scenario: Failure mode is rejected: Tasks live in TZ or Gherkin lives in TODO
    Given a task output matches the failure "Tasks live in TZ or Gherkin lives in TODO"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Move requirements to TZ, index to TODO, task body to tasks/, Gherkin to scenarios/"

  @P1 @bad
  Scenario: Failure mode is rejected: Task references an unknown requirement or gate
    Given a task output matches the failure "Task references an unknown requirement or gate"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Fix the reference or add the requirement/gate; validator exits 2"

  @P1 @bad
  Scenario: Failure mode is rejected: A test written after the code and never red
    Given a task output matches the failure "A test written after the code and never red"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Drive tests from scenarios; prove the bad path fails before the fix"

  @P1 @bad
  Scenario: Failure mode is rejected: A stage closes on module checks only
    Given a task output matches the failure "A stage closes on module checks only"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Run the stage end-to-end check; a stage ends with a working MVP"

  @P1 @bad
  Scenario: Failure mode is rejected: A stuck project is treated as partly good
    Given a task output matches the failure "A stuck project is treated as partly good"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Presume bad implementation; keep only what passes the new TZ and scenarios"

  @P1 @bad
  Scenario: Failure mode is rejected: Migration starts with code or old statuses
    Given a task output matches the failure "Migration starts with code or old statuses"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Audit or reconstruct TZ first; old statuses are not evidence"

  @P1 @bad
  Scenario: Failure mode is rejected: Probes or tests are deleted to make rework green
    Given a task output matches the failure "Probes or tests are deleted to make rework green"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Treat behavior probes as contract; preserve or get owner decision, never weaken"

  @P1 @bad
  Scenario: Failure mode is rejected: Task state lives only in chat or a status word
    Given a task output matches the failure "Task state lives only in chat or a status word"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Write evidence, pass log, and ledger; validation owns the state"

  @P1 @bad
  Scenario: Failure mode is rejected: Work resumes from chat
    Given a task output matches the failure "Work resumes from chat"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Move evidence and next prerequisites into the owning checklist"

  @P0 @bad
  Scenario: Failure mode is rejected: A complex epic starts without the top-level plan shown
    Given a task output matches the failure "A complex epic starts without the top-level plan shown"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Show stages, tasks, subtasks, gates and the MVP of each stage before the first task"

  @P0 @bad
  Scenario: Failure mode is rejected: A task skips a pipeline step
    Given a task output matches the failure "A task skips a pipeline step"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Run all ten steps in order; return to the skipped step and redo it"

  @P0 @bad
  Scenario: Failure mode is rejected: A finding does not reopen earlier steps
    Given a task output matches the failure "A finding does not reopen earlier steps"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Return to the earliest affected step and redo its checks"

  @P0 @bad
  Scenario: Failure mode is rejected: A design accepted after one improvement pass
    Given a task output matches the failure "A design accepted after one improvement pass"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Run five improvement passes; each removes one superfluous element or flaw"

  @P0 @bad
  Scenario: Failure mode is rejected: A design invented beyond the requirements
    Given a task output matches the failure "A design invented beyond the requirements"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Cite TZ IDs and scenarios; unknown behavior goes to TZ before code"

  @P0 @bad
  Scenario: Failure mode is rejected: Overengineering beyond the request
    Given a task output matches the failure "Overengineering beyond the request"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Delete superfluous abstractions; the minimum design meets every requirement"

  @P0 @bad
  Scenario: Failure mode is rejected: Bestpractices SQLite catalog used only when the owner tags it
    Given a task output matches the failure "Bestpractices SQLite catalog used only when the owner tags it"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Query bestpractices.sqlite automatically at every active stage (01-analysis..08-integration + 00-cross-cutting); no owner tag is needed"

  @P0 @bad
  Scenario: Failure mode is rejected: Stage 1 (01-analysis) drifts into stack, schema, or implementation details
    Given a task output matches the failure "Stage 1 (01-analysis) drifts into stack, schema, or implementation details"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Stop and strip internals; Stage 1 runs a sharp interview without redundant questions and discusses EXCLUSIVELY the future target result, boundaries, constraints, and scenarios"

  @P0 @bad
  Scenario: Failure mode is rejected: Research dumps volumes blindly without methodology or scout PoC, or outputs opinions instead of distillate
    Given a task output matches the failure "Research dumps volumes blindly without methodology or scout PoC, or outputs opinions instead of distillate"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Design methodology + cheap scout PoC first (research_methodology_and_scout_poc); Stage 3 accepts ONLY facts-only evidence distillate (evidence_distillate_and_method_audit)"

  @P0 @bad
  Scenario: Failure mode is rejected: Unmotivated filler tests written without TZ or oracle basis
    Given a task output matches the failure "Unmotivated filler tests written without TZ or oracle basis"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Every test MUST cite a TZ requirement or real source of truth (spec_traced_behavior_tests); delete unmotivated tests"

  @P0 @bad
  Scenario: Failure mode is rejected: A retrospective skipped after two tasks or at a stage boundary
    Given a task output matches the failure "A retrospective skipped after two tasks or at a stage boundary"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Run the retrospective before the next task or the stage close"

  @P0 @bad
  Scenario: Failure mode is rejected: A retrospective records findings without fixes
    Given a task output matches the failure "A retrospective records findings without fixes"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Fix every flaw, optimize inaccuracies and reopen the affected steps or tasks"

  @P0 @bad
  Scenario: Failure mode is rejected: Profiling skipped for the changed paths
    Given a task output matches the failure "Profiling skipped for the changed paths"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Profile everything changed and record before/after measurements in evidence"

  @P0 @bad
  Scenario: Failure mode is rejected: A design reduced to contracts without a process audit
    Given a task output matches the failure "A design reduced to contracts without a process audit"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Audit the processes, simplify everything and answer the architect questions before contracts"

  @P0 @bad
  Scenario: Failure mode is rejected: An architect question left unanswered
    Given a task output matches the failure "An architect question left unanswered"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Answer: needed? why? what task? simpler? covers every need?; cite TZ IDs and scenarios"

  @P0 @bad
  Scenario: Failure mode is rejected: Large epic stalls at 80% as hidden links surface mid-run
    Given a task output matches the failure "Large epic stalls at 80% as hidden links surface mid-run"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Build project-scoped read-only scout + desired_state + verify before any live mutation (BP-11)"

  @P0 @bad
  Scenario: Failure mode is rejected: Live host mutated before full link map and rollback exist
    Given a task output matches the failure "Live host mutated before full link map and rollback exist"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Stop mutations; complete Steps 1–4 of BP-11 with calibrated verify and rollback first"

  @P0 @bad
  Scenario: Failure mode is rejected: Design opens with reflexive praise instead of adversarial critique
    Given a task output matches the failure "Design opens with reflexive praise instead of adversarial critique"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Attack every proposal for failure modes, costs, license/scale fit, and simpler rivals before endorsing (BP-05 #9–#11)"

  @P0 @bad
  Scenario: Failure mode is rejected: Shared ingestion, bulk processing, or public repo ships without boundary/dry-run/hygiene gate
    Given a task output matches the failure "Shared ingestion, bulk processing, or public repo ships without boundary/dry-run/hygiene gate"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Enforce authz boundary, zero-cost dry-run profile, and public-safe naming/history audit before approval (BP-05 #12–#14)"

  @P0 @bad
  Scenario: Failure mode is rejected: Task is unwired or lacks business value, critique, rollback, or live verify
    Given a task output matches the failure "Task is unwired or lacks business value, critique, rollback, or live verify"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Enforce v3 tasks/*.toml (probe/impl/gate) contract (value, integration_point, critique, fitness/verify, rollback) via todo.py validate and audit-links"

  @P0 @bad
  Scenario: Failure mode is rejected: Rewrite/parity epic guesses 100% scope from LLM memory or mixes languages in technical files
    Given a task output matches the failure "Rewrite/parity epic guesses 100% scope from LLM memory or mixes languages in technical files"
    When self-check evaluates the output
    Then the failure is rejected
    And invariant: the fix is "Ask Prototype vs Full Parity at Wave 0; machine-extract 100% denominator from reference (BP-02); keep all technical artifacts strictly English"

  @P0 @happy
  Scenario: Final audit precedes done
    Given all tasks have evidence
    When every scenario, constraint and card node is compared with the real result
    And no discrepancy remains
    Then the audit passes
    And the report opens with a picture
    And invariant: the report opens with a picture
