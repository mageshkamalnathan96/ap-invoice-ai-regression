package com.mapleridge.ap.steps;

import com.mapleridge.ap.support.ApiClient;
import com.mapleridge.ap.support.InvoiceBuilder;
import com.mapleridge.ap.support.TestContext;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import io.restassured.response.Response;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.within;

public class InvoiceApiSteps {

    private final TestContext ctx;

    public InvoiceApiSteps(TestContext ctx) {
        this.ctx = ctx;
    }

    // ---------------------------------------------------------------- Given --

    @Given("the AP test data is reset")
    public void resetTestData() {
        ApiClient.resetTestData();
    }

    @Given("an invoice from vendor {string} for PO {string}")
    public void newInvoice(String vendorId, String poNumber) {
        ctx.draft = new InvoiceBuilder(vendorId, poNumber);
    }

    @Given("the invoice number is {string}")
    public void invoiceNumber(String number) {
        ctx.draft.number(number);
    }

    @Given("the invoice has line {string} with quantity {int} at unit price {double}")
    public void addLine(String itemCode, int quantity, double unitPrice) {
        ctx.draft.line(itemCode, quantity, unitPrice);
    }

    @Given("the printed tax on the invoice is {double}")
    public void printedTax(double tax) {
        ctx.draft.printedTax(tax);
    }

    // ----------------------------------------------------------------- When --

    @When("the invoice is submitted")
    public void submit() {
        Response response = ApiClient.createInvoice(ctx.draft.build());
        assertThat(response.statusCode())
                .as("Create invoice failed: %s", response.asString())
                .isEqualTo(201);
        ctx.lastResponse = response;
        ctx.lastInvoiceId = response.jsonPath().getInt("id");
    }

    @When("the invoice is approved by {string}")
    public void approve(String role) {
        ctx.lastResponse = ApiClient.approve(ctx.lastInvoiceId, role);
    }

    @When("the hold is released with reason {string}")
    public void release(String reason) {
        ctx.lastResponse = ApiClient.releaseHold(ctx.lastInvoiceId, reason);
        assertThat(ctx.lastResponse.statusCode()).as(ctx.lastResponse.asString()).isEqualTo(200);
    }

    @When("a payment run is executed")
    public void paymentRun() {
        ctx.lastResponse = ApiClient.runPayments();
        assertThat(ctx.lastResponse.statusCode()).isEqualTo(200);
    }

    // ----------------------------------------------------------------- Then --

    @Then("the invoice status should be {string}")
    public void statusShouldBe(String expected) {
        assertThat(ctx.lastResponse.jsonPath().getString("status"))
                .as("Invoice: %s", ctx.lastResponse.asString())
                .isEqualTo(expected);
    }

    @Then("the invoice should have no exceptions")
    public void noExceptions() {
        assertThat(exceptionCodes()).isEmpty();
    }

    @Then("the invoice should have exception {string}")
    public void hasException(String code) {
        assertThat(exceptionCodes()).contains(code);
    }

    @Then("the invoice total should be {double}")
    public void totalShouldBe(double expected) {
        assertThat(ctx.lastResponse.jsonPath().getDouble("total")).isCloseTo(expected, within(0.001));
    }

    @Then("the approval level should be {string}")
    public void approvalLevel(String expected) {
        assertThat(ctx.lastResponse.jsonPath().getString("approval_level")).isEqualTo(expected);
    }

    @Then("the request should be refused with status {int}")
    public void refused(int statusCode) {
        assertThat(ctx.lastResponse.statusCode()).as(ctx.lastResponse.asString()).isEqualTo(statusCode);
    }

    @Then("{int} invoice(s) should be paid")
    public void invoicesPaid(int count) {
        assertThat(ctx.lastResponse.jsonPath().getInt("paid_count")).isEqualTo(count);
    }

    @Then("the invoice should be marked as paid")
    public void markedAsPaid() {
        Response invoice = ApiClient.getInvoice(ctx.lastInvoiceId);
        assertThat(invoice.jsonPath().getString("status")).isEqualTo("PAID");
    }

    private List<String> exceptionCodes() {
        return ctx.lastResponse.jsonPath().getList("exceptions.code", String.class);
    }
}
