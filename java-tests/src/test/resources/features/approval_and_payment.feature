@regression @api
Feature: Approval routing and payment run
  As a Finance Controller
  I want invoices approved by someone with enough authority before they are paid
  So that spending follows the delegation of authority matrix

  Background:
    Given the AP test data is reset

  Scenario Outline: Invoice is routed by total amount including tax
    Given an invoice from vendor "V1003" for PO "<po>"
    And the invoice has line "<item>" with quantity <qty> at unit price <price>
    When the invoice is submitted
    Then the approval level should be "<approval level>"

    Examples:
      | po       | item   | qty | price   | approval level   | total incl. tax |
      | PO-50003 | IT-500 | 1   | 1450.00 | AP_CLERK         | 1,638.50        |
      | PO-50003 | IT-500 | 10  | 1450.00 | AP_MANAGER       | 16,385.00       |
      | PO-50003 | IT-500 | 20  | 1450.00 | FINANCE_DIRECTOR | 32,770.00       |
      | PO-50006 | IT-600 | 10  | 9500.00 | CFO              | 107,350.00      |

  Scenario: Approver below the required level is refused
    Given an invoice from vendor "V1003" for PO "PO-50003"
    And the invoice has line "IT-500" with quantity 10 at unit price 1450.00
    And the invoice is submitted
    When the invoice is approved by "AP_CLERK"
    Then the request should be refused with status 403

  Scenario: Invoice on hold cannot be approved until the hold is released
    Given an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice has line "STL-100" with quantity 100 at unit price 13.00
    And the invoice is submitted
    When the invoice is approved by "CFO"
    Then the request should be refused with status 409
    When the hold is released with reason "Price increase confirmed by the buyer"
    Then the invoice status should be "PENDING_APPROVAL"
    When the invoice is approved by "AP_CLERK"
    Then the invoice status should be "APPROVED"

  @smoke
  Scenario: Payment run pays approved invoices only
    Given an invoice from vendor "V1004" for PO "PO-50004"
    And the invoice has line "PKG-002" with quantity 40 at unit price 26.46
    And the invoice is submitted
    And an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice has line "STL-100" with quantity 100 at unit price 12.50
    And the invoice is submitted
    And the invoice is approved by "AP_CLERK"
    When a payment run is executed
    Then 1 invoice should be paid
    And the invoice should be marked as paid
