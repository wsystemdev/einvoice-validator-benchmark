#!/usr/bin/env python3
"""Deterministic synthetic e-invoice generator for the W System validator benchmark.

Renders one abstract invoice spec to UBL 2.1 (Invoice / CreditNote) or UN/CEFACT CII D16B.
`omit` and `over` let a spec deliberately violate one business rule.  Everything is fictional.
Licence: Apache-2.0.
"""
from decimal import Decimal, ROUND_HALF_UP
from xml.sax.saxutils import escape
import copy

D = Decimal
def r2(x): return D(x).quantize(D("0.01"), rounding=ROUND_HALF_UP)
def fmt(x): return format(D(x), "f")

CID_XR = "urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0"
CID_EN = "urn:cen.eu:en16931:2017"
PROFILE_ID = "urn:fdc:peppol.eu:2017:poacc:billing:01:1.0"

SELLER_DE = dict(name="Beispiel Maschinenbau GmbH", street="Musterstrasse 12", city="Berlin", zip="10115", country="DE",
                 vat="DE123456789", contact_name="Erika Mustermann", phone="+49 30 1234567", email="rechnung@beispiel-maschinenbau.example",
                 endpoint="rechnung@beispiel-maschinenbau.example")
BUYER_DE = dict(name="Stadtwerke Beispielstadt AöR", street="Rathausplatz 1", city="Hamburg", zip="20095", country="DE", vat=None,
                endpoint="einkauf@stadtwerke-beispielstadt.example")
SELLER_FR = dict(name="Atelier Exemple SAS", street="12 rue de l'Exemple", city="Lyon", zip="69001", country="FR",
                 vat="FR12345678901", contact_name="Camille Dupont", phone="+33 4 72 00 00 00", email="facturation@atelier-exemple.example",
                 endpoint="facturation@atelier-exemple.example")
BUYER_FR = dict(name="Boulangerie Modele SARL", street="3 place du Modele", city="Paris", zip="75001", country="FR", vat=None,
                endpoint="compta@boulangerie-modele.example")


def line(name, qty, price, cat="S", rate="19", unit="C62", **kw):
    d = dict(name=name, qty=D(qty), price=D(price), cat=cat, rate=D(rate), unit=unit)
    d.update(kw)
    return d


def base_xr():
    return dict(profile="xr", doc="invoice", id="RE-2026-0001", issue="2026-03-14", due="2026-04-13", type="380", cur="EUR",
                buyer_ref="04011000-12345-03", seller=copy.deepcopy(SELLER_DE), buyer=copy.deepcopy(BUYER_DE),
                pay=dict(code="58", iban="DE89370400440532013000"),
                lines=[line("Beratungsleistung", "10", "95.00", "S", "19", "HUR"), line("Reisekosten pauschal", "1", "120.50", "S", "19", "C62")],
                allowances=[], prepaid=D("0"), delivery=None, note=None, omit=set(), over={})


def base_en():
    return dict(profile="en", doc="invoice", id="FA-2026-00042", issue="2026-05-02", due="2026-06-01", type="380", cur="EUR",
                buyer_ref="PO-4711", seller=copy.deepcopy(SELLER_FR), buyer=copy.deepcopy(BUYER_FR),
                pay=dict(code="30", iban="FR1420041010050500013M02606"),
                lines=[line("Pain de campagne", "40", "3.20", "S", "5.5"), line("Livraison", "1", "15.00", "S", "20")],
                allowances=[], prepaid=D("0"), delivery=None, note=None, omit=set(), over={})


def compute(s):
    """Return computed totals/breakdown for a spec."""
    groups = {}
    ln_total = D("0")
    for ln in s["lines"]:
        net = r2(ln["qty"] * ln["price"])
        ln["net"] = net
        ln_total += net
        groups.setdefault((ln["cat"], ln["rate"]), D("0"))
        groups[(ln["cat"], ln["rate"])] += net
    allow_total = D("0"); charge_total = D("0")
    for a in s["allowances"]:
        amt = D(a["amount"])
        groups.setdefault((a["cat"], a["rate"]), D("0"))
        if a.get("charge"):
            charge_total += amt; groups[(a["cat"], a["rate"])] += amt
        else:
            allow_total += amt; groups[(a["cat"], a["rate"])] -= amt
    bd = []
    vat_total = D("0")
    for (cat, rate), basis in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        tax = r2(basis * rate / D(100))
        bd.append(dict(cat=cat, rate=rate, basis=basis, tax=tax))
        vat_total += tax
    excl = ln_total - allow_total + charge_total
    incl = excl + vat_total
    payable = incl - s["prepaid"]
    return dict(lines=ln_total, allow=allow_total, charge=charge_total, bd=bd, vat=vat_total, excl=excl, incl=incl, payable=payable)


EXEMPT = {"E": ("Steuerfrei nach Par. 19 UStG (Kleinunternehmer)", None),
          "AE": ("Reverse charge", "vatex-eu-ae"),
          "K": ("Intra-community supply", "vatex-eu-ic"),
          "G": ("Export outside the EU", "vatex-eu-g"),
          "O": ("Not subject to VAT", "vatex-eu-o")}


def _o(s, k): return k in s["omit"]
def _ov(s, k, default): return s["over"].get(k, default)


def render_ubl(s):
    t = compute(s)
    cur = _ov(s, "cur", s["cur"])
    cn = s["doc"] == "creditnote"
    root = "CreditNote" if cn else "Invoice"
    ns = "urn:oasis:names:specification:ubl:schema:xsd:%s-2" % root
    cid = CID_XR if s["profile"] == "xr" else CID_EN
    o = []
    A = o.append
    A('<?xml version="1.0" encoding="UTF-8"?>')
    A('<%s xmlns="%s" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" '
      'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">' % (root, ns))
    A('  <cbc:CustomizationID>%s</cbc:CustomizationID>' % escape(_ov(s, "customization", cid)))
    A('  <cbc:ProfileID>%s</cbc:ProfileID>' % PROFILE_ID)
    if not _o(s, "id"): A('  <cbc:ID>%s</cbc:ID>' % escape(s["id"]))
    if not _o(s, "issue"): A('  <cbc:IssueDate>%s</cbc:IssueDate>' % _ov(s, "issue", s["issue"]))
    if s["due"] and not _o(s, "due_and_terms") and not cn: A('  <cbc:DueDate>%s</cbc:DueDate>' % s["due"])
    if not _o(s, "type"): A('  <cbc:%sTypeCode>%s</cbc:%sTypeCode>' % (("CreditNote" if cn else "Invoice"), _ov(s, "type", "381" if cn else s["type"]), ("CreditNote" if cn else "Invoice")))
    if s.get("note"): A('  <cbc:Note>%s</cbc:Note>' % escape(s["note"]))
    if "taxpoint" in s: A('  <cbc:TaxPointDate>%s</cbc:TaxPointDate>' % s["taxpoint"])
    if not _o(s, "cur"): A('  <cbc:DocumentCurrencyCode>%s</cbc:DocumentCurrencyCode>' % cur)
    if "tax_cur" in s: A('  <cbc:TaxCurrencyCode>%s</cbc:TaxCurrencyCode>' % s["tax_cur"])
    if not _o(s, "buyer_ref") and s.get("buyer_ref"): A('  <cbc:BuyerReference>%s</cbc:BuyerReference>' % escape(s["buyer_ref"]))
    # seller
    se = s["seller"]
    A('  <cac:AccountingSupplierParty><cac:Party>')
    A('    <cbc:EndpointID schemeID="EM">%s</cbc:EndpointID>' % escape(se["endpoint"]))
    if not _o(s, "seller_addr"):
        A('    <cac:PostalAddress>')
        A('      <cbc:StreetName>%s</cbc:StreetName>' % escape(se["street"]))
        if not _o(s, "seller_city"): A('      <cbc:CityName>%s</cbc:CityName>' % escape(se["city"]))
        if not _o(s, "seller_zip"): A('      <cbc:PostalZone>%s</cbc:PostalZone>' % se["zip"])
        if not _o(s, "seller_country"): A('      <cac:Country><cbc:IdentificationCode>%s</cbc:IdentificationCode></cac:Country>' % _ov(s, "seller_country", se["country"]))
        else: A('      <cac:Country/>' if False else '')
        A('    </cac:PostalAddress>')
    vat = _ov(s, "seller_vat_value", se.get("vat"))
    if vat and not _o(s, "seller_vat"):
        A('    <cac:PartyTaxScheme><cbc:CompanyID>%s</cbc:CompanyID><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:PartyTaxScheme>' % vat)
    if not _o(s, "seller_name"):
        A('    <cac:PartyLegalEntity><cbc:RegistrationName>%s</cbc:RegistrationName></cac:PartyLegalEntity>' % escape(se["name"]))
    else:
        A('    <cac:PartyLegalEntity><cbc:CompanyID>HRB 12345</cbc:CompanyID></cac:PartyLegalEntity>')
    if not _o(s, "seller_contact"):
        A('    <cac:Contact>')
        if not _o(s, "seller_contact_name"): A('      <cbc:Name>%s</cbc:Name>' % escape(se["contact_name"]))
        if not _o(s, "seller_phone"): A('      <cbc:Telephone>%s</cbc:Telephone>' % se["phone"])
        if not _o(s, "seller_email"): A('      <cbc:ElectronicMail>%s</cbc:ElectronicMail>' % se["email"])
        A('    </cac:Contact>')
    A('  </cac:Party></cac:AccountingSupplierParty>')
    be = s["buyer"]
    A('  <cac:AccountingCustomerParty><cac:Party>')
    A('    <cbc:EndpointID schemeID="EM">%s</cbc:EndpointID>' % escape(be["endpoint"]))
    if not _o(s, "buyer_addr"):
        A('    <cac:PostalAddress>')
        A('      <cbc:StreetName>%s</cbc:StreetName>' % escape(be["street"]))
        if not _o(s, "buyer_city"): A('      <cbc:CityName>%s</cbc:CityName>' % escape(be["city"]))
        if not _o(s, "buyer_zip"): A('      <cbc:PostalZone>%s</cbc:PostalZone>' % be["zip"])
        if not _o(s, "buyer_country"): A('      <cac:Country><cbc:IdentificationCode>%s</cbc:IdentificationCode></cac:Country>' % be["country"])
        A('    </cac:PostalAddress>')
    if be.get("vat") and not _o(s, "buyer_vat"):
        A('    <cac:PartyTaxScheme><cbc:CompanyID>%s</cbc:CompanyID><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:PartyTaxScheme>' % be["vat"])
    if not _o(s, "buyer_name"):
        A('    <cac:PartyLegalEntity><cbc:RegistrationName>%s</cbc:RegistrationName></cac:PartyLegalEntity>' % escape(be["name"]))
    else:
        A('    <cac:PartyLegalEntity><cbc:CompanyID>HRB 99999</cbc:CompanyID></cac:PartyLegalEntity>')
    A('  </cac:Party></cac:AccountingCustomerParty>')
    if s.get("delivery") and not _o(s, "delivery"):
        dv = s["delivery"]
        A('  <cac:Delivery>')
        if dv.get("date"): A('    <cbc:ActualDeliveryDate>%s</cbc:ActualDeliveryDate>' % dv["date"])
        if dv.get("country") and not _o(s, "delivery_country"):
            A('    <cac:DeliveryLocation><cac:Address><cac:Country><cbc:IdentificationCode>%s</cbc:IdentificationCode></cac:Country></cac:Address></cac:DeliveryLocation>' % dv["country"])
        A('  </cac:Delivery>')
    if not _o(s, "pay"):
        p = s["pay"]
        A('  <cac:PaymentMeans>')
        A('    <cbc:PaymentMeansCode>%s</cbc:PaymentMeansCode>' % _ov(s, "pay_code", p["code"]))
        if p["code"] in ("58", "30") and not _o(s, "iban"):
            A('    <cac:PayeeFinancialAccount><cbc:ID>%s</cbc:ID></cac:PayeeFinancialAccount>' % p["iban"])
        A('  </cac:PaymentMeans>')
    if not _o(s, "due_and_terms") and cn:
        pass
    if s["due"] is None and not _o(s, "due_and_terms"):
        pass
    A('  <cac:PaymentTerms><cbc:Note>Zahlbar innerhalb von 30 Tagen ohne Abzug / Payable within 30 days.</cbc:Note></cac:PaymentTerms>' if not _o(s, "due_and_terms") else '')
    for a in s["allowances"]:
        A('  <cac:AllowanceCharge>')
        A('    <cbc:ChargeIndicator>%s</cbc:ChargeIndicator>' % ("true" if a.get("charge") else "false"))
        A('    <cbc:AllowanceChargeReason>%s</cbc:AllowanceChargeReason>' % escape(a["reason"]))
        A('    <cbc:Amount currencyID="%s">%s</cbc:Amount>' % (cur, fmt(a["amount"])))
        A('    <cac:TaxCategory><cbc:ID>%s</cbc:ID><cbc:Percent>%s</cbc:Percent><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:TaxCategory>' % (a["cat"], fmt(a["rate"])))
        A('  </cac:AllowanceCharge>')
    vat_total = _ov(s, "total_vat", fmt(t["vat"]))
    A('  <cac:TaxTotal><cbc:TaxAmount currencyID="%s">%s</cbc:TaxAmount>' % (cur, vat_total))
    for b in t["bd"]:
        A('    <cac:TaxSubtotal>')
        A('      <cbc:TaxableAmount currencyID="%s">%s</cbc:TaxableAmount>' % (cur, fmt(b["basis"])))
        A('      <cbc:TaxAmount currencyID="%s">%s</cbc:TaxAmount>' % (cur, _ov(s, "breakdown_tax", fmt(b["tax"]))))
        A('      <cac:TaxCategory><cbc:ID>%s</cbc:ID>' % _ov(s, "cat_code", b["cat"]))
        if not (s["over"].get("omit_rate_breakdown")): A('        <cbc:Percent>%s</cbc:Percent>' % fmt(b["rate"]))
        if b["cat"] in EXEMPT and not _o(s, "exempt_reason"):
            txt, code = EXEMPT[b["cat"]]
            if b["cat"] != "AE" or not _o(s, "ae_reason"):
                if code: A('        <cbc:TaxExemptionReasonCode>%s</cbc:TaxExemptionReasonCode>' % code.upper().replace("VATEX-", "VATEX-"))
                A('        <cbc:TaxExemptionReason>%s</cbc:TaxExemptionReason>' % txt)
        A('        <cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:TaxCategory>')
        A('    </cac:TaxSubtotal>')
    A('  </cac:TaxTotal>')
    if "tax_cur" in s:
        A('  <cac:TaxTotal><cbc:TaxAmount currencyID="%s">%s</cbc:TaxAmount></cac:TaxTotal>' % (s["tax_cur"], fmt(r2(t["vat"] * D(s["tax_rate"])))))
    A('  <cac:LegalMonetaryTotal>')
    A('    <cbc:LineExtensionAmount currencyID="%s">%s</cbc:LineExtensionAmount>' % (cur, _ov(s, "total_line", fmt(t["lines"]))))
    A('    <cbc:TaxExclusiveAmount currencyID="%s">%s</cbc:TaxExclusiveAmount>' % (cur, _ov(s, "total_excl", fmt(t["excl"]))))
    A('    <cbc:TaxInclusiveAmount currencyID="%s">%s</cbc:TaxInclusiveAmount>' % (cur, _ov(s, "total_incl", fmt(t["incl"]))))
    if t["allow"]: A('    <cbc:AllowanceTotalAmount currencyID="%s">%s</cbc:AllowanceTotalAmount>' % (cur, fmt(t["allow"])))
    if t["charge"]: A('    <cbc:ChargeTotalAmount currencyID="%s">%s</cbc:ChargeTotalAmount>' % (cur, fmt(t["charge"])))
    if s["prepaid"]: A('    <cbc:PrepaidAmount currencyID="%s">%s</cbc:PrepaidAmount>' % (cur, fmt(s["prepaid"])))
    A('    <cbc:PayableAmount currencyID="%s">%s</cbc:PayableAmount>' % (cur, _ov(s, "payable", fmt(t["payable"]))))
    A('  </cac:LegalMonetaryTotal>')
    for i, ln in enumerate(s["lines"], 1):
        tag = "CreditNoteLine" if cn else "InvoiceLine"
        qtag = "CreditedQuantity" if cn else "InvoicedQuantity"
        A('  <cac:%s>' % tag)
        if not (_o(s, "line_id") and i == 1): A('    <cbc:ID>%d</cbc:ID>' % i)
        if not (_o(s, "line_qty") and i == 1):
            unit = _ov(s, "unit", ln["unit"]) if i == 1 else ln["unit"]
            if _o(s, "line_unit") and i == 1: A('    <cbc:%s>%s</cbc:%s>' % (qtag, fmt(ln["qty"]), qtag))
            else: A('    <cbc:%s unitCode="%s">%s</cbc:%s>' % (qtag, unit, fmt(ln["qty"]), qtag))
        if not (_o(s, "line_net") and i == 1): A('    <cbc:LineExtensionAmount currencyID="%s">%s</cbc:LineExtensionAmount>' % (cur, fmt(ln["net"])))
        A('    <cac:Item>')
        A('      <cbc:Description>%s</cbc:Description>' % escape(ln["name"]) if ln.get("desc") else '')
        if not (_o(s, "item_name") and i == 1): A('      <cbc:Name>%s</cbc:Name>' % escape(ln["name"]))
        if not (_o(s, "line_vat_cat") and i == 1):
            A('      <cac:ClassifiedTaxCategory><cbc:ID>%s</cbc:ID>' % ln["cat"])
            if not (_o(s, "line_rate") and i == 1) and not (ln["cat"] in ("AE", "E", "K", "G", "O") and False):
                A('        <cbc:Percent>%s</cbc:Percent>' % fmt(_ov(s, "line_rate_value", ln["rate"]) if i == 1 else ln["rate"]))
            A('        <cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:ClassifiedTaxCategory>')
        A('    </cac:Item>')
        if not (_o(s, "line_price") and i == 1): A('    <cac:Price><cbc:PriceAmount currencyID="%s">%s</cbc:PriceAmount></cac:Price>' % (cur, fmt(ln["price"])))
        A('  </cac:%s>' % tag)
    A('</%s>' % root)
    return "\n".join(x for x in o if x != '') + "\n"


def _d102(iso): return iso.replace("-", "")


def render_cii(s):
    t = compute(s)
    cur = _ov(s, "cur", s["cur"])
    cn = s["doc"] == "creditnote"
    cid = CID_XR if s["profile"] == "xr" else CID_EN
    o = []; A = o.append
    A('<?xml version="1.0" encoding="UTF-8"?>')
    A('<rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100" '
      'xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100" '
      'xmlns:qdt="urn:un:unece:uncefact:data:standard:QualifiedDataType:100" '
      'xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100">')
    A('  <rsm:ExchangedDocumentContext>')
    A('    <ram:BusinessProcessSpecifiedDocumentContextParameter><ram:ID>%s</ram:ID></ram:BusinessProcessSpecifiedDocumentContextParameter>' % PROFILE_ID)
    A('    <ram:GuidelineSpecifiedDocumentContextParameter><ram:ID>%s</ram:ID></ram:GuidelineSpecifiedDocumentContextParameter>' % escape(_ov(s, "customization", cid)))
    A('  </rsm:ExchangedDocumentContext>')
    A('  <rsm:ExchangedDocument>')
    if not _o(s, "id"): A('    <ram:ID>%s</ram:ID>' % escape(s["id"]))
    if not _o(s, "type"): A('    <ram:TypeCode>%s</ram:TypeCode>' % _ov(s, "type", "381" if cn else s["type"]))
    if not _o(s, "issue"): A('    <ram:IssueDateTime><udt:DateTimeString format="102">%s</udt:DateTimeString></ram:IssueDateTime>' % _d102(_ov(s, "issue", s["issue"])))
    if s.get("note"): A('    <ram:IncludedNote><ram:Content>%s</ram:Content></ram:IncludedNote>' % escape(s["note"]))
    A('  </rsm:ExchangedDocument>')
    A('  <rsm:SupplyChainTradeTransaction>')
    for i, ln in enumerate(s["lines"], 1):
        A('    <ram:IncludedSupplyChainTradeLineItem>')
        if not (_o(s, "line_id") and i == 1): A('      <ram:AssociatedDocumentLineDocument><ram:LineID>%d</ram:LineID></ram:AssociatedDocumentLineDocument>' % i)
        else: A('      <ram:AssociatedDocumentLineDocument/>')
        A('      <ram:SpecifiedTradeProduct>%s</ram:SpecifiedTradeProduct>' % ('' if (_o(s, "item_name") and i == 1) else '<ram:Name>%s</ram:Name>' % escape(ln["name"])))
        A('      <ram:SpecifiedLineTradeAgreement>')
        if not (_o(s, "line_price") and i == 1): A('        <ram:NetPriceProductTradePrice><ram:ChargeAmount>%s</ram:ChargeAmount></ram:NetPriceProductTradePrice>' % fmt(ln["price"]))
        A('      </ram:SpecifiedLineTradeAgreement>')
        if not (_o(s, "line_qty") and i == 1):
            unit = _ov(s, "unit", ln["unit"]) if i == 1 else ln["unit"]
            if _o(s, "line_unit") and i == 1: A('      <ram:SpecifiedLineTradeDelivery><ram:BilledQuantity>%s</ram:BilledQuantity></ram:SpecifiedLineTradeDelivery>' % fmt(ln["qty"]))
            else: A('      <ram:SpecifiedLineTradeDelivery><ram:BilledQuantity unitCode="%s">%s</ram:BilledQuantity></ram:SpecifiedLineTradeDelivery>' % (unit, fmt(ln["qty"])))
        else: A('      <ram:SpecifiedLineTradeDelivery/>')
        A('      <ram:SpecifiedLineTradeSettlement>')
        if not (_o(s, "line_vat_cat") and i == 1):
            A('        <ram:ApplicableTradeTax><ram:TypeCode>VAT</ram:TypeCode><ram:CategoryCode>%s</ram:CategoryCode>' % ln["cat"])
            if not (_o(s, "line_rate") and i == 1):
                A('          <ram:RateApplicablePercent>%s</ram:RateApplicablePercent>' % fmt(_ov(s, "line_rate_value", ln["rate"]) if i == 1 else ln["rate"]))
            A('        </ram:ApplicableTradeTax>')
        if not (_o(s, "line_net") and i == 1):
            A('        <ram:SpecifiedTradeSettlementLineMonetarySummation><ram:LineTotalAmount>%s</ram:LineTotalAmount></ram:SpecifiedTradeSettlementLineMonetarySummation>' % fmt(ln["net"]))
        else:
            A('        <ram:SpecifiedTradeSettlementLineMonetarySummation/>')
        A('      </ram:SpecifiedLineTradeSettlement>')
        A('    </ram:IncludedSupplyChainTradeLineItem>')
    A('    <ram:ApplicableHeaderTradeAgreement>')
    if not _o(s, "buyer_ref") and s.get("buyer_ref"): A('      <ram:BuyerReference>%s</ram:BuyerReference>' % escape(s["buyer_ref"]))
    se = s["seller"]
    A('      <ram:SellerTradeParty>')
    if not _o(s, "seller_name"): A('        <ram:Name>%s</ram:Name>' % escape(se["name"]))
    if not _o(s, "seller_contact"):
        A('        <ram:DefinedTradeContact>')
        if not _o(s, "seller_contact_name"): A('          <ram:PersonName>%s</ram:PersonName>' % escape(se["contact_name"]))
        if not _o(s, "seller_phone"): A('          <ram:TelephoneUniversalCommunication><ram:CompleteNumber>%s</ram:CompleteNumber></ram:TelephoneUniversalCommunication>' % se["phone"])
        if not _o(s, "seller_email"): A('          <ram:EmailURIUniversalCommunication><ram:URIID>%s</ram:URIID></ram:EmailURIUniversalCommunication>' % se["email"])
        A('        </ram:DefinedTradeContact>')
    if not _o(s, "seller_addr"):
        A('        <ram:PostalTradeAddress>')
        if not _o(s, "seller_zip"): A('          <ram:PostcodeCode>%s</ram:PostcodeCode>' % se["zip"])
        A('          <ram:LineOne>%s</ram:LineOne>' % escape(se["street"]))
        if not _o(s, "seller_city"): A('          <ram:CityName>%s</ram:CityName>' % escape(se["city"]))
        if not _o(s, "seller_country"): A('          <ram:CountryID>%s</ram:CountryID>' % _ov(s, "seller_country", se["country"]))
        A('        </ram:PostalTradeAddress>')
    A('        <ram:URIUniversalCommunication><ram:URIID schemeID="EM">%s</ram:URIID></ram:URIUniversalCommunication>' % escape(se["endpoint"]))
    vat = _ov(s, "seller_vat_value", se.get("vat"))
    if vat and not _o(s, "seller_vat"):
        A('        <ram:SpecifiedTaxRegistration><ram:ID schemeID="VA">%s</ram:ID></ram:SpecifiedTaxRegistration>' % vat)
    A('      </ram:SellerTradeParty>')
    be = s["buyer"]
    A('      <ram:BuyerTradeParty>')
    if not _o(s, "buyer_name"): A('        <ram:Name>%s</ram:Name>' % escape(be["name"]))
    if not _o(s, "buyer_addr"):
        A('        <ram:PostalTradeAddress>')
        if not _o(s, "buyer_zip"): A('          <ram:PostcodeCode>%s</ram:PostcodeCode>' % be["zip"])
        A('          <ram:LineOne>%s</ram:LineOne>' % escape(be["street"]))
        if not _o(s, "buyer_city"): A('          <ram:CityName>%s</ram:CityName>' % escape(be["city"]))
        if not _o(s, "buyer_country"): A('          <ram:CountryID>%s</ram:CountryID>' % be["country"])
        A('        </ram:PostalTradeAddress>')
    A('        <ram:URIUniversalCommunication><ram:URIID schemeID="EM">%s</ram:URIID></ram:URIUniversalCommunication>' % escape(be["endpoint"]))
    if be.get("vat") and not _o(s, "buyer_vat"):
        A('        <ram:SpecifiedTaxRegistration><ram:ID schemeID="VA">%s</ram:ID></ram:SpecifiedTaxRegistration>' % be["vat"])
    A('      </ram:BuyerTradeParty>')
    A('    </ram:ApplicableHeaderTradeAgreement>')
    if s.get("delivery") and not _o(s, "delivery"):
        dv = s["delivery"]
        A('    <ram:ApplicableHeaderTradeDelivery>')
        if dv.get("country") and not _o(s, "delivery_country"):
            A('      <ram:ShipToTradeParty><ram:PostalTradeAddress><ram:CountryID>%s</ram:CountryID></ram:PostalTradeAddress></ram:ShipToTradeParty>' % dv["country"])
        if dv.get("date"):
            A('      <ram:ActualDeliverySupplyChainEvent><ram:OccurrenceDateTime><udt:DateTimeString format="102">%s</udt:DateTimeString></ram:OccurrenceDateTime></ram:ActualDeliverySupplyChainEvent>' % _d102(dv["date"]))
        A('    </ram:ApplicableHeaderTradeDelivery>')
    else:
        A('    <ram:ApplicableHeaderTradeDelivery/>')
    A('    <ram:ApplicableHeaderTradeSettlement>')
    if "tax_cur" in s: A('      <ram:TaxCurrencyCode>%s</ram:TaxCurrencyCode>' % s["tax_cur"])
    if not _o(s, "cur"): A('      <ram:InvoiceCurrencyCode>%s</ram:InvoiceCurrencyCode>' % cur)
    if not _o(s, "pay"):
        p = s["pay"]
        A('      <ram:SpecifiedTradeSettlementPaymentMeans>')
        A('        <ram:TypeCode>%s</ram:TypeCode>' % _ov(s, "pay_code", p["code"]))
        if p["code"] in ("58", "30") and not _o(s, "iban"):
            A('        <ram:PayeePartyCreditorFinancialAccount><ram:IBANID>%s</ram:IBANID></ram:PayeePartyCreditorFinancialAccount>' % p["iban"])
        A('      </ram:SpecifiedTradeSettlementPaymentMeans>')
    for b in t["bd"]:
        A('      <ram:ApplicableTradeTax>')
        A('        <ram:CalculatedAmount>%s</ram:CalculatedAmount>' % _ov(s, "breakdown_tax", fmt(b["tax"])))
        A('        <ram:TypeCode>VAT</ram:TypeCode>')
        if b["cat"] in EXEMPT and not _o(s, "exempt_reason"):
            txt, code = EXEMPT[b["cat"]]
            if b["cat"] != "AE" or not _o(s, "ae_reason"):
                A('        <ram:ExemptionReason>%s</ram:ExemptionReason>' % txt)
        A('        <ram:BasisAmount>%s</ram:BasisAmount>' % fmt(b["basis"]))
        A('        <ram:CategoryCode>%s</ram:CategoryCode>' % _ov(s, "cat_code", b["cat"]))
        if b["cat"] in EXEMPT and not _o(s, "exempt_reason"):
            txt, code = EXEMPT[b["cat"]]
            if code and (b["cat"] != "AE" or not _o(s, "ae_reason")):
                A('        <ram:ExemptionReasonCode>%s</ram:ExemptionReasonCode>' % code.upper().replace("VATEX-", "VATEX-"))
        if not s["over"].get("omit_rate_breakdown"): A('        <ram:RateApplicablePercent>%s</ram:RateApplicablePercent>' % fmt(b["rate"]))
        A('      </ram:ApplicableTradeTax>')
    for a in s["allowances"]:
        A('      <ram:SpecifiedTradeAllowanceCharge>')
        A('        <ram:ChargeIndicator><udt:Indicator>%s</udt:Indicator></ram:ChargeIndicator>' % ("true" if a.get("charge") else "false"))
        A('        <ram:ActualAmount>%s</ram:ActualAmount>' % fmt(a["amount"]))
        A('        <ram:Reason>%s</ram:Reason>' % escape(a["reason"]))
        A('        <ram:CategoryTradeTax><ram:TypeCode>VAT</ram:TypeCode><ram:CategoryCode>%s</ram:CategoryCode><ram:RateApplicablePercent>%s</ram:RateApplicablePercent></ram:CategoryTradeTax>' % (a["cat"], fmt(a["rate"])))
        A('      </ram:SpecifiedTradeAllowanceCharge>')
    if not _o(s, "due_and_terms"):
        A('      <ram:SpecifiedTradePaymentTerms><ram:Description>Zahlbar innerhalb von 30 Tagen ohne Abzug / Payable within 30 days.</ram:Description>')
        if s["due"] and not cn: A('        <ram:DueDateDateTime><udt:DateTimeString format="102">%s</udt:DateTimeString></ram:DueDateDateTime>' % _d102(s["due"]))
        A('      </ram:SpecifiedTradePaymentTerms>')
    A('      <ram:SpecifiedTradeSettlementHeaderMonetarySummation>')
    A('        <ram:LineTotalAmount>%s</ram:LineTotalAmount>' % _ov(s, "total_line", fmt(t["lines"])))
    if t["charge"]: A('        <ram:ChargeTotalAmount>%s</ram:ChargeTotalAmount>' % fmt(t["charge"]))
    if t["allow"]: A('        <ram:AllowanceTotalAmount>%s</ram:AllowanceTotalAmount>' % fmt(t["allow"]))
    A('        <ram:TaxBasisTotalAmount>%s</ram:TaxBasisTotalAmount>' % _ov(s, "total_excl", fmt(t["excl"])))
    A('        <ram:TaxTotalAmount currencyID="%s">%s</ram:TaxTotalAmount>' % (cur, _ov(s, "total_vat", fmt(t["vat"]))))
    if "tax_cur" in s:
        A('        <ram:TaxTotalAmount currencyID="%s">%s</ram:TaxTotalAmount>' % (s["tax_cur"], fmt(r2(t["vat"] * D(s["tax_rate"])))))
    A('        <ram:GrandTotalAmount>%s</ram:GrandTotalAmount>' % _ov(s, "total_incl", fmt(t["incl"])))
    if s["prepaid"]: A('        <ram:TotalPrepaidAmount>%s</ram:TotalPrepaidAmount>' % fmt(s["prepaid"]))
    A('        <ram:DuePayableAmount>%s</ram:DuePayableAmount>' % _ov(s, "payable", fmt(t["payable"])))
    A('      </ram:SpecifiedTradeSettlementHeaderMonetarySummation>')
    A('    </ram:ApplicableHeaderTradeSettlement>')
    A('  </rsm:SupplyChainTradeTransaction>')
    A('</rsm:CrossIndustryInvoice>')
    return "\n".join(o) + "\n"


def render(s, syntax):
    return (render_ubl if syntax == "ubl" else render_cii)(s)
