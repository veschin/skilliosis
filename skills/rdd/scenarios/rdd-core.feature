Feature: TZ, TODO, task files and scenarios

  @P0 @bad
  Scenario: Task placed in TZ is rejected
    Given a product has TZ.md, TODO.md, tasks/ and scenarios/
    When a task checkbox or task definition appears inside TZ.md
    Then the tracker exits 2
    And the message names the task and TZ.md
    And invariant: TZ.md contains no tasks

  @P0 @bad
  Scenario: Task missing from index is rejected
    Given a task file exists in tasks/
    When TODO.md has no entry for it
    Then the tracker exits 2
    And the message names the orphan task file
    And invariant: every task file is indexed in TODO.md

  @P0 @bad
  Scenario: Task without scenario is rejected
    Given a task is listed in TODO.md
    When its scenario file is absent or empty
    Then the tracker exits 2
    And the task stays open
    And invariant: every task references a Gherkin scenario

  @P0 @happy
  Scenario: TZ, TODO and task files are separated
    Given TZ.md contains only FR and NFR
    And TODO.md lists stages and tasks
    And every task has a file in tasks/
    And every task references a scenario file
    When the tracker validates the product
    Then it exits 0
    And no task is present in TZ.md
    And invariant: requirements, index, task files and scenarios stay separate
