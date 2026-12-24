Feature: rdd-migrate

  @P0 @bad
  Scenario: Migration starts from code is rejected
    Given an existing project with code and old statuses
    When migration starts with code changes or a TODO
    Then the migration is rejected
    And the next action is a TZ audit or reconstruction
    And invariant: migration starts with a read-only audit

  @P0 @bad
  Scenario: TODO before function audit convergence is rejected
    Given an existing project
    When TODO is built before every function and requirement converges
    Then the migration is rejected
    And the next action is a function audit iteration
    And invariant: TODO waits for the converged function map

  @P0 @happy
  Scenario: Function audit converges before TODO
    Given an existing project
    When every requirement maps to a function or a known gap
    And every function maps to a requirement or is retired
    And every probe and test is accounted for
    And no unknown or contradiction remains
    Then TZ is pinned
    And only then is the ideal TODO built
    And invariant: TZ is pinned before the ideal TODO
