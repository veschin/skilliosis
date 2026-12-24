Feature: Task file contract

  @P0
  Scenario: Task without Basis is rejected
    Given a task file in tasks/
    When it has no Basis referencing a TZ requirement
    Then the validator exits 2
    And the task stays open

  @P0
  Scenario: Task without bad path is rejected
    Given a task file in tasks/
    When it has no bad-path scenario
    Then the validator exits 2
    And the task stays open

  @P0
  Scenario: Bad path without error code or invariant is rejected
    Given a task file has a bad-path scenario
    When the scenario names no error outcome or no invariant
    Then the validator exits 2

  @P0
  Scenario: Complete task contract
    Given a task file in tasks/
    When it has Basis, Needs, Accept, Fail and bad and good Gherkin scenarios
    And the bad path names its error code and invariant
    Then the validator exits 0
    And the task is ready to start
