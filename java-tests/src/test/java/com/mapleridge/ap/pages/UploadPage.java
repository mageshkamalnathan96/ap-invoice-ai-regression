package com.mapleridge.ap.pages;

import com.mapleridge.ap.support.Config;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;

import java.nio.file.Path;

public class UploadPage extends BasePage {

    private static final By FILE_INPUT = testId("file-input");
    private static final By SUBMIT = testId("upload-submit");

    public UploadPage(WebDriver driver) {
        super(driver);
    }

    public UploadPage open() {
        driver.get(Config.baseUrl() + "/invoices/upload");
        visible(SUBMIT);
        return this;
    }

    /** Uploads a PDF and returns the invoice detail page the app redirects to. */
    public InvoiceDetailPage upload(Path pdf) {
        driver.findElement(FILE_INPUT).sendKeys(pdf.toAbsolutePath().toString());
        driver.findElement(SUBMIT).click();
        return new InvoiceDetailPage(driver).waitUntilLoaded();
    }
}
