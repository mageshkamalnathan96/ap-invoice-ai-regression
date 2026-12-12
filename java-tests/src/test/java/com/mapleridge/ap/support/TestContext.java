package com.mapleridge.ap.support;

import io.restassured.response.Response;
import org.openqa.selenium.WebDriver;

/**
 * State shared between step definition classes within ONE scenario.
 * PicoContainer creates a fresh instance for every scenario.
 */
public class TestContext {

    public InvoiceBuilder draft;
    public Response lastResponse;
    public Integer lastInvoiceId;

    private WebDriver driver;

    public WebDriver driver() {
        if (driver == null) {
            driver = DriverFactory.create();
        }
        return driver;
    }

    public boolean hasDriver() {
        return driver != null;
    }

    public void quitDriver() {
        if (driver != null) {
            driver.quit();
            driver = null;
        }
    }
}
