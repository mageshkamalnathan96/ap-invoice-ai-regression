package com.mapleridge.ap.support;

import io.restassured.http.ContentType;
import io.restassured.response.Response;
import io.restassured.specification.RequestSpecification;

import java.util.Map;

import static io.restassured.RestAssured.given;

/** Thin wrapper around the AP REST API so step definitions stay readable. */
public final class ApiClient {

    private ApiClient() {
    }

    private static RequestSpecification spec() {
        return given()
                .baseUri(Config.baseUrl())
                .contentType(ContentType.JSON)
                .accept(ContentType.JSON)
                .log().ifValidationFails();
    }

    public static void resetTestData() {
        spec().post("/api/admin/reset").then().statusCode(200);
    }

    public static Response createInvoice(Map<String, Object> invoice) {
        return spec().body(invoice).post("/api/invoices");
    }

    public static Response getInvoice(int id) {
        return spec().get("/api/invoices/" + id);
    }

    public static Response approve(int id, String role) {
        return spec().body(Map.of("approver_role", role, "approver_name", "bdd.tests"))
                .post("/api/invoices/" + id + "/approve");
    }

    public static Response releaseHold(int id, String reason) {
        return spec().body(Map.of("reason", reason)).post("/api/invoices/" + id + "/release");
    }

    public static Response runPayments() {
        return spec().post("/api/payment-runs");
    }
}
