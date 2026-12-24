Feature: Failure modes and self-check

  @P0
  Scenario: Text instead of card is rejected
    Given an agent starts a task
    When the first visible output is prose about the result
    Then the card rule fails
    And the fix is a picture in chat

  @P0
  Scenario: Done reported before audit is rejected
    Given all tasks are checked
    When the final audit has not compared the card, scenarios and constraints
    Then the report says "audit not started"
    And completion is rejected

  @P0
  Scenario: Failed gate blocks descendants
    Given gate G1 failed
    When task 02 depends on G1
    Then task 02 is not started
    And the failure blocks every descendant

  @P0
  Scenario: Final audit precedes done
    Given all tasks have evidence
    When every scenario, constraint and card node is compared with the real result
    And no discrepancy remains
    Then the audit passes
    And the report opens with a picture
