Feature: Final rdd skill audit

  @P0
  Scenario: Audit finds an uncovered requirement
    Given the rdd skill after all tasks
    When a mandatory FR or NFR has no scenario or no evidence
    Then the audit fails
    And a new task reopens the gap

  @P0
  Scenario: Audit finds missing evidence
    Given a task is marked done
    When its evidence has no command or observed result
    Then the audit fails
    And the task is reopened

  @P0
  Scenario: rdd skill audit passes
    Given the rdd skill after all tasks
    When every mandatory FR and NFR has evidence
    And the tracker exits 0
    And another session accepts the audit
    Then the rdd skill is migrated
