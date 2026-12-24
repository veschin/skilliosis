Feature: TZ, TODO, task files and scenarios

  @P0
  Scenario: Task placed in TZ is rejected
    Given a product has TZ.md, TODO.md, tasks/ and scenarios/
    When a task checkbox appears inside TZ.md
    Then the tracker exits 2
    And the message names the task and TZ.md

  @P0
  Scenario: Task missing from index is rejected
    Given a task file exists in tasks/
    When TODO.md has no entry for it
    Then the tracker exits 2
    And the message names the orphan task file

  @P0
  Scenario: Task without scenario is rejected
    Given a task is listed in TODO.md
    When its scenario file is absent or empty
    Then the tracker exits 2
    And the task stays open

  @P0
  Scenario: TZ, TODO and task files are separated
    Given TZ.md contains only FR and NFR
    And TODO.md lists waves and tasks
    And every task has a file in tasks/
    And every task references a scenario file
    When the tracker validates the product
    Then it exits 0
    And no task is present in TZ.md
