from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any


@dataclass(frozen=True)
class FieldSpec:
    name: str
    type: str = "text"
    aliases: tuple[str, ...] = ()
    required: bool = True


INVOICE_FIELDS: dict[str, FieldSpec] = {
    "invoice_number": FieldSpec(
        "invoice_number",
        "text",
        ("Invoice No", "Invoice Number", "Tax Invoice #", "Invoice #", "Inv No", "Bill No"),
    ),
    "invoice_date": FieldSpec(
        "invoice_date",
        "date",
        ("Invoice Date", "Tax Invoice Date", "Date", "Document Date"),
    ),
    "po_number": FieldSpec(
        "po_number",
        "text",
        (
            "PO Number",
            "P.O. No",
            "Purchase Order No",
            "Buyer Order No",
            "Order No",
            "Customer PO",
            "Party Order No",
            "Prty Order No",
            "Prty Ord No",
            "Buyer Ord No",
        ),
    ),
    "seller_name": FieldSpec("seller_name", "text", ("Seller", "Supplier", "Vendor", "From")),
    "buyer_name": FieldSpec("buyer_name", "text", ("Buyer", "Bill To", "Billed To", "Customer", "Ship To")),
    "seller_gstin": FieldSpec("seller_gstin", "gstin", ("Seller GSTIN", "Supplier GSTIN", "GSTIN", "GST No")),
    "buyer_gstin": FieldSpec("buyer_gstin", "gstin", ("Buyer GSTIN", "Customer GSTIN", "Recipient GSTIN", "GSTIN")),
    "irn": FieldSpec("irn", "text", ("IRN", "Invoice Reference Number")),
    "ack_number": FieldSpec("ack_number", "text", ("Ack No", "Acknowledgement No", "Ack Number")),
    "eway_bill_number": FieldSpec("eway_bill_number", "text", ("E-Way Bill", "E-Way Bill Number", "Eway Bill No")),
    "vehicle_number": FieldSpec("vehicle_number", "text", ("Vehicle No", "Vehicle Number", "Truck No", "Truck Number")),
    "transporter_name": FieldSpec("transporter_name", "text", ("Transporter", "Transporter Name", "Transport")),
    "subtotal": FieldSpec("subtotal", "amount", ("Sub Total", "Subtotal", "Taxable Value", "Base Amount")),
    "tax_amount": FieldSpec("tax_amount", "amount", ("Tax Amount", "IGST", "CGST", "SGST", "GST Amount")),
    "total_amount": FieldSpec("total_amount", "amount", ("Total", "Grand Total", "Invoice Amount", "Total Amount", "Balance Due")),
    "currency": FieldSpec("currency", "text", ("Currency",)),
}


BANK_STATEMENT_FIELDS: dict[str, FieldSpec] = {
    "account_holder": FieldSpec("account_holder", "text", ("Account Holder", "Account Name", "Customer Name", "Name")),
    "account_number": FieldSpec("account_number", "text", ("Account No", "Account Number", "A/C No", "Account ID")),
    "bank_name": FieldSpec("bank_name", "text", ("Bank Name", "Bank")),
    "branch_name": FieldSpec("branch_name", "text", ("Branch", "Branch Name")),
    "ifsc_code": FieldSpec("ifsc_code", "ifsc", ("IFSC", "IFSC Code")),
    "statement_date": FieldSpec("statement_date", "date", ("Statement Date", "Date")),
    "statement_from": FieldSpec("statement_from", "date", ("Statement From", "From Date", "Period From")),
    "statement_to": FieldSpec("statement_to", "date", ("Statement To", "To Date", "Period To")),
    "opening_balance": FieldSpec("opening_balance", "amount", ("Opening Balance", "Brought Forward")),
    "closing_balance": FieldSpec("closing_balance", "amount", ("Closing Balance", "Carried Forward", "Closing Bal")),
}


PRESETS: dict[str, tuple[str, ...]] = {
    "invoice_basic": ("invoice_number", "invoice_date", "total_amount", "buyer_name", "seller_name"),
    "invoice_compliance": (
        "invoice_number",
        "invoice_date",
        "seller_gstin",
        "buyer_gstin",
        "total_amount",
        "tax_amount",
        "irn",
        "ack_number",
    ),
    "invoice_logistics": (
        "invoice_number",
        "po_number",
        "eway_bill_number",
        "vehicle_number",
        "transporter_name",
        "total_amount",
    ),
    "bank_basic": (
        "account_holder",
        "account_number",
        "bank_name",
        "ifsc_code",
        "statement_from",
        "statement_to",
        "closing_balance",
    ),
}


def registry_for(document_type: str) -> dict[str, FieldSpec]:
    if document_type == "bank_statement":
        return BANK_STATEMENT_FIELDS
    if document_type == "invoice":
        return INVOICE_FIELDS
    return {**INVOICE_FIELDS, **BANK_STATEMENT_FIELDS}


def expand_preset(preset: str | None) -> list[str]:
    if not preset:
        return []
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset: {preset}. Available presets: {sorted(PRESETS)}")
    return list(PRESETS[preset])


def resolve_requested_fields(
    requested_fields: list[str] | tuple[str, ...] | dict[str, Any] | None,
    document_type: str,
    preset: str | None = None,
) -> dict[str, FieldSpec]:
    registry = registry_for(document_type)
    names: list[str] = expand_preset(preset)
    specs: dict[str, FieldSpec] = {}

    if isinstance(requested_fields, (list, tuple)):
        names.extend(str(name) for name in requested_fields)
    elif isinstance(requested_fields, dict):
        names.extend(str(name) for name in requested_fields)
    elif requested_fields is not None:
        raise TypeError("fields must be a list of field names, a dict of field specs, or None.")

    for name in names:
        base = registry.get(name, FieldSpec(name=name, aliases=(humanize_field_name(name),)))
        specs[name] = base

    if isinstance(requested_fields, dict):
        for name, custom in requested_fields.items():
            base = specs.get(name) or registry.get(name) or FieldSpec(name=name, aliases=(humanize_field_name(name),))
            if custom is None:
                specs[name] = base
                continue
            if not isinstance(custom, dict):
                raise TypeError(f"Field spec for {name!r} must be a dict.")
            aliases = tuple(custom.get("aliases", ())) or base.aliases
            if custom.get("aliases") and base.aliases:
                aliases = tuple(dict.fromkeys((*base.aliases, *custom["aliases"])))
            specs[name] = replace(
                base,
                type=custom.get("type", base.type),
                aliases=aliases,
                required=custom.get("required", base.required),
            )

    return specs


def humanize_field_name(name: str) -> str:
    return " ".join(part.capitalize() for part in str(name).split("_"))
