package com.mapleridge.ap.steps;

import com.mapleridge.ap.support.TestContext;
import io.cucumber.java.After;
import io.cucumber.java.Scenario;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;

public class Hooks {

    private final TestContext ctx;

    public Hooks(TestContext ctx) {
        this.ctx = ctx;
    }

    /** Attach a screenshot to the Cucumber report when a UI scenario fails, then close the browser. */
    @After
    public void tearDown(Scenario scenario) {
        if (!ctx.hasDriver()) {
            return;
        }
        if (scenario.isFailed()) {
            byte[] png = ((TakesScreenshot) ctx.driver()).getScreenshotAs(OutputType.BYTES);
            scenario.attach(png, "image/png", "screenshot-on-failure");
        }
        ctx.quitDriver();
    }
}
