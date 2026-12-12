@regression @ui
Feature: Upload and approve invoices in the web app
  As an Accounts Payable clerk
  I want to upload supplier PDF invoices and see the checks that were run
  So that I can approve clean invoices and investigate exceptions

  Background:
    Given the AP test data is reset
    And I am on the upload page

  @smoke
  Scenario: Clean PDF invoice is read and sent for approval
    When I upload the sample invoice "valid_invoice.pdf"
    Then the invoice page shows status "PENDING_APPROVAL"
    And the invoice page shows approval level "AP_CLERK"
    And the invoice page shows no exceptions

  Scenario Outline: PDF invoice with a problem is put on hold
    When I upload the sample invoice "<file>"
    Then the invoice page shows status "ON_HOLD"
    And the invoice page shows exception "<exception>"

    Examples:
      | file                       | exception           |
      | price_variance_invoice.pdf | PRICE_VARIANCE      |
      | over_billed_invoice.pdf    | QTY_EXCEEDS_RECEIPT |

  Scenario: Clerk approves a clean invoice from the invoice page
    When I upload the sample invoice "valid_invoice.pdf"
    And I approve the invoice in the UI as "AP_CLERK"
    Then the page shows the message "Invoice approved"
    And the invoice page shows status "APPROVED"
