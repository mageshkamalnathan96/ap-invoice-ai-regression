package com.mapleridge.ap.support;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;

/** Builds the JSON body for POST /api/invoices. */
public class InvoiceBuilder {

    private static final AtomicInteger SEQUENCE = new AtomicInteger(1000);

    private final String vendorId;
    private final String poNumber;
    private String invoiceNumber = "BDD-" + SEQUENCE.incrementAndGet();
    private LocalDate invoiceDate = LocalDate.now().minusDays(3);
    private final List<Map<String, Object>> lines = new ArrayList<>();
    private Double printedTax;

    public InvoiceBuilder(String vendorId, String poNumber) {
        this.vendorId = vendorId;
        this.poNumber = poNumber;
    }

    public InvoiceBuilder number(String number) {
        this.invoiceNumber = number;
        return this;
    }

    public InvoiceBuilder date(LocalDate date) {
        this.invoiceDate = date;
        return this;
    }

    public InvoiceBuilder line(String itemCode, int quantity, double unitPrice) {
        Map<String, Object> line = new LinkedHashMap<>();
        line.put("item_code", itemCode);
        line.put("description", "BDD test line");
        line.put("quantity", quantity);
        line.put("unit_price", unitPrice);
        lines.add(line);
        return this;
    }

    public InvoiceBuilder printedTax(double tax) {
        this.printedTax = tax;
        return this;
    }

    public Map<String, Object> build() {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("vendor_id", vendorId);
        body.put("invoice_number", invoiceNumber);
        body.put("invoice_date", invoiceDate.toString());
        body.put("po_number", poNumber);
        body.put("currency", "CAD");
        body.put("lines", lines);
        if (printedTax != null) {
            body.put("tax", printedTax);
        }
        return body;
    }
}
