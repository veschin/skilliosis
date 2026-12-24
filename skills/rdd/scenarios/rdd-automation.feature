Feature: Deterministic automation and ledger

  @P0
  Scenario: Verdict lives only in chat is rejected
    Given a task accepted only in a chat message
    When the validator reads card.json and the ledger
    Then it exits 2
    And the task stays open

  @P0
  Scenario: Closed gate cannot be started
    Given a task depends on a gate that is not open
    When the tracker chooses the next task
    Then the task is not offered
    And the tracker names the closed gate

  @P0
  Scenario: Validator rule without a bad artifact is rejected
    Given a validator rule exists
    When no planted bad artifact makes the rule fail
    Then the validator test suite fails

  @P1
  Scenario: State comes from ledger and files
    Given a pinned card in card.json
    And a ledger with transitions, passes, review and evidence
    When the validator runs on the same tree twice
    Then both runs exit 0 with the same verdict
