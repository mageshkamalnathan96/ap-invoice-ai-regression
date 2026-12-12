package com.mapleridge.ap.steps;

import com.mapleridge.ap.pages.InvoiceDetailPage;
import com.mapleridge.ap.pages.UploadPage;
import com.mapleridge.ap.support.Config;
import com.mapleridge.ap.support.TestContext;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;

import java.nio.file.Files;
import java.nio.file.Path;

import static org.assertj.core.api.Assertions.assertThat;

public class InvoiceUiSteps {

    private final TestContext ctx;
    private UploadPage uploadPage;
    private InvoiceDetailPage detailPage;

    public InvoiceUiSteps(TestContext ctx) {
        this.ctx = ctx;
    }

    @Given("I am on the upload page")
    public void openUploadPage() {
        uploadPage = new UploadPage(ctx.driver()).open();
    }

    @When("I upload the sample invoice {string}")
    public void uploadSample(String fileName) {
        Path pdf = Config.samplesDir().resolve(fileName);
        assertThat(Files.exists(pdf)).as("Sample invoice not found: %s", pdf).isTrue();
        detailPage = uploadPage.upload(pdf);
    }

    @When("I approve the invoice in the UI as {string}")
    public void approveInUi(String role) {
        detailPage = detailPage.approveAs(role);
    }

    @Then("the invoice page shows status {string}")
    public void pageShowsStatus(String status) {
        assertThat(detailPage.status()).isEqualTo(status);
    }

    @Then("the invoice page shows approval level {string}")
    public void pageShowsApprovalLevel(String level) {
        assertThat(detailPage.approvalLevel()).isEqualTo(level);
    }

    @Then("the invoice page shows no exceptions")
    public void pageShowsNoExceptions() {
        assertThat(detailPage.showsNoExceptions()).isTrue();
    }

    @Then("the invoice page shows exception {string}")
    public void pageShowsException(String code) {
        assertThat(detailPage.showsException(code)).as("exception %s shown", code).isTrue();
    }

    @Then("the page shows the message {string}")
    public void pageShowsMessage(String message) {
        assertThat(detailPage.flashMessage()).isEqualTo(message);
    }
}
