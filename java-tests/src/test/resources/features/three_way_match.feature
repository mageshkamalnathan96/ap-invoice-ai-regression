@regression @api
Feature: Three-way match
  As an Accounts Payable analyst
  I want every invoice compared with its purchase order and goods receipt
  So that we only pay for what we ordered, at the agreed price, and actually received

  Background:
    Given the AP test data is reset

  @smoke
  Scenario: Invoice matching PO price and received quantity goes to approval
    Given an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice has line "STL-100" with quantity 100 at unit price 12.50
    When the invoice is submitted
    Then the invoice status should be "PENDING_APPROVAL"
    And the invoice should have no exceptions
    And the invoice total should be 1412.50

  Scenario Outline: Unit price may differ from the PO by up to 2 percent
    Given an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice has line "STL-100" with quantity 100 at unit price <invoice price>
    When the invoice is submitted
    Then the invoice status should be "<status>"

    Examples: PO price is 12.50
      | invoice price | status           | note                  |
      | 12.50         | PENDING_APPROVAL | exact PO price        |
      | 12.75         | PENDING_APPROVAL | +2.00%, on the limit  |
      | 12.76         | ON_HOLD          | +2.08%, over the limit |
      | 12.25         | PENDING_APPROVAL | -2.00%, on the limit  |
      | 12.24         | ON_HOLD          | -2.08%, over the limit |

  Scenario: Billing more than was received is held
    Given an invoice from vendor "V1002" for PO "PO-50002"
    And the invoice has line "OFF-020" with quantity 10 at unit price 129.99
    When the invoice is submitted
    Then the invoice status should be "ON_HOLD"
    And the invoice should have exception "QTY_EXCEEDS_RECEIPT"

  Scenario: Item that is not on the purchase order is held
    Given an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice has line "STL-999" with quantity 1 at unit price 10.00
    When the invoice is submitted
    Then the invoice status should be "ON_HOLD"
    And the invoice should have exception "ITEM_NOT_ON_PO"

  Scenario: Invoice against another vendor's purchase order is held
    Given an invoice from vendor "V1002" for PO "PO-50001"
    And the invoice has line "STL-100" with quantity 1 at unit price 12.50
    When the invoice is submitted
    Then the invoice status should be "ON_HOLD"
    And the invoice should have exception "VENDOR_MISMATCH"

  Scenario: Invoice with incorrect printed tax is held
    Given an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice has line "STL-100" with quantity 100 at unit price 12.50
    And the printed tax on the invoice is 200.00
    When the invoice is submitted
    Then the invoice status should be "ON_HOLD"
    And the invoice should have exception "TAX_MISMATCH"

  Scenario: Unusually large invoice for this vendor is flagged as an anomaly
    Given an invoice from vendor "V1001" for PO "PO-50001"
    And the invoice has line "STL-100" with quantity 100 at unit price 12.50
    And the invoice has line "STL-200" with quantity 20 at unit price 85.00
    When the invoice is submitted
    Then the invoice status should be "ON_HOLD"
    And the invoice should have exception "AMOUNT_ANOMALY"
