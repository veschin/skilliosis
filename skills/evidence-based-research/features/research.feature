Feature: Produce a reproducible research report

  Scenario: Reject evidence collection before the research design is complete
    Given a new study without a registered design
    And a captured source named S1
    When the researcher runs "quote E1 S1 2"
    Then the command fails with "record the problem"
    And the evidence E1 is not recorded

  Scenario: Calculate paired observations and publish their exact result
    Given a study comparing a baseline and a candidate under the same conditions
    And matched baseline values 4, 6, 8 and candidate values 5, 6, 2 in milliseconds
    When the researcher runs "stats E2 S2 B --baseline A --unit ms"
    Then the result records 3 observations, candidate median 5 and paired median difference 0

  Scenario: Reject a missing measurement instead of counting it as zero
    Given a study comparing a baseline and a candidate under the same conditions
    And the candidate value in the second pair is missing
    When the researcher runs "stats E2 S2 B --baseline A --unit ms"
    Then the command fails with "missing observation"
    And the evidence E2 is not recorded

  Scenario: Capture an external original and quote its published text
    Given a study comparing a baseline and a candidate under the same conditions
    And a publisher serves an HTML document with a known checksum
    When the researcher captures the published document with that checksum
    Then the archived bytes match the publisher's document
    And quoting its first line returns "Primary source excerpt."

  Scenario: Reject a source whose bytes do not match the publisher checksum
    Given a study comparing a baseline and a candidate under the same conditions
    And a publisher serves an HTML document with a known checksum
    When the researcher captures the published document with the wrong checksum
    Then the command fails with "publisher checksum mismatch"
    And the source S3 is not recorded

  Scenario: Reject a self-consistent text snapshot not extracted from the original
    Given a verified conclusion backed by a registered quotation
    And the extracted text and quotation were replaced together without changing the original
    When the researcher runs "check"
    Then the command fails with "extracted text does not match original"

  Scenario: Reject a claim with no registered evidence
    Given a verified conclusion backed by a registered quotation
    When the researcher runs "claim C2 'Unsupported conclusion' E99 --kind observed"
    Then the command fails with "unbacked claim"
    And the claim C2 is not recorded

  Scenario: Release compact records with traceable evidence
    Given a verified conclusion backed by a registered quotation
    When the researcher runs "render llm"
    Then the JSONL record links claim C1 to the exact quotation at line 2

  Scenario: Preserve the report outline and attach evidence without changing the author's prose
    Given a verified conclusion backed by a registered quotation
    And the author has written the Markdown report
    When the researcher runs "render human report.md"
    Then the report preserves the authored Markdown and adds the quoted evidence
    And Pandoc parses the report with the glossary before the introduction

  Scenario: Reject an evidence identifier appearing only inside an example
    Given a verified conclusion backed by a registered quotation
    And the report refers to evidence only inside fenced code
    When the researcher runs "render human report.md"
    Then the command fails with "unknown or absent report claims"
    And no report is printed

  Scenario: Reject a workstation path even inside an example
    Given a verified conclusion backed by a registered quotation
    And the report includes a workstation path inside fenced code
    When the researcher runs "render human report.md"
    Then the command fails with "workspace locator"
    And no report is printed

  Scenario: Reject a report whose unclosed example would hide the appended evidence
    Given a verified conclusion backed by a registered quotation
    And the authored report ends inside an unclosed code example
    When the researcher runs "render human report.md"
    Then the command fails with "unclosed fenced code block"
    And no report is printed

  Scenario: Reject a workstation path introduced by an appended quotation
    Given a study comparing a baseline and a candidate under the same conditions
    And the selected quotation contains a workstation path
    And the author has written the Markdown report
    When the researcher runs "render human report.md"
    Then the command fails with "workspace locator"
    And no report is printed

  Scenario: Reject editorial comments embedded in a report paragraph
    Given a verified conclusion backed by a registered quotation
    And the authored paragraph contains an editorial HTML comment
    When the researcher runs "render human report.md"
    Then the command fails with "editorial marker"
    And no report is printed

  Scenario: Reject an evidence identifier appearing only as inline code
    Given a verified conclusion backed by a registered quotation
    And the report refers to evidence only as inline code
    When the researcher runs "render human report.md"
    Then the command fails with "unknown or absent report claims"
    And no report is printed

  Scenario: Reject an evidence identifier printed as an escaped Markdown literal
    Given a verified conclusion backed by a registered quotation
    And the only evidence identifier is escaped as literal Markdown text
    When the researcher runs "render human report.md"
    Then the command fails with "unknown or absent report claims"
    And no report is printed

  Scenario: Replay a restored archive without the original working directory
    Given a verified conclusion backed by a registered quotation
    When the researcher runs "pack evidence.zip"
    Then the restored archive passes replay in a fresh directory

  Scenario: Publish results from an executed compression trial
    Given a registered comparison of raw and gzip sizes for three identical input pairs
    When the researcher measures the inputs and submits the measured sizes
    Then the Markdown reports the independently calculated median difference
    And the evidence archive replays the same measured result in a fresh directory
