package com.mapleridge.ap.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.Select;

public class InvoiceDetailPage extends BasePage {

    private static final By STATUS = testId("invoice-status");
    private static final By APPROVAL_LEVEL = testId("approval-level");
    private static final By NO_EXCEPTIONS = testId("no-exceptions");
    private static final By APPROVER_ROLE = testId("approver-role");
    private static final By APPROVE_BUTTON = testId("approve-button");
    private static final By FLASH = testId("flash-message");

    public InvoiceDetailPage(WebDriver driver) {
        super(driver);
    }

    public InvoiceDetailPage waitUntilLoaded() {
        visible(STATUS);
        return this;
    }

    public String status() {
        return visible(STATUS).getText().trim();
    }

    public String approvalLevel() {
        return visible(APPROVAL_LEVEL).getText().trim();
    }

    public boolean showsNoExceptions() {
        return isPresent(NO_EXCEPTIONS);
    }

    public boolean showsException(String code) {
        return isPresent(testId("exception-" + code));
    }

    public InvoiceDetailPage approveAs(String role) {
        new Select(visible(APPROVER_ROLE)).selectByValue(role);
        driver.findElement(APPROVE_BUTTON).click();
        return waitUntilLoaded();
    }

    public String flashMessage() {
        return visible(FLASH).getText().trim();
    }
}
