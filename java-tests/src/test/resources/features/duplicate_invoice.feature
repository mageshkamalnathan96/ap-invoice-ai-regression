@regression @api
Feature: Duplicate invoice prevention
  As an Accounts Payable manager
  I want duplicate invoices stopped before payment
  So that we never pay the same supplier bill twice

  Background:
    Given the AP test data is reset
    And an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice number is "INV-0042"
    And the invoice has line "STL-100" with quantity 10 at unit price 12.50
    And the invoice is submitted

  @smoke
  Scenario Outline: Same invoice number in a different format is rejected
    Given an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice number is "<second number>"
    And the invoice has line "STL-200" with quantity 1 at unit price 85.00
    When the invoice is submitted
    Then the invoice status should be "REJECTED"
    And the invoice should have exception "DUPLICATE_INVOICE"

    Examples:
      | second number |
      | INV-0042      |
      | inv 42        |
      | INV42         |

  Scenario: Same amount from the same vendor within 7 days is held as a possible duplicate
    Given an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice number is "INV-0043"
    And the invoice has line "STL-100" with quantity 10 at unit price 12.50
    When the invoice is submitted
    Then the invoice status should be "ON_HOLD"
    And the invoice should have exception "POSSIBLE_DUPLICATE"

  Scenario: Same invoice number from a different vendor is accepted
    Given an invoice from vendor "V1002" for PO "PO-50002"
    And the invoice number is "INV-0042"
    And the invoice has line "OFF-010" with quantity 5 at unit price 42.00
    When the invoice is submitted
    Then the invoice status should be "PENDING_APPROVAL"
