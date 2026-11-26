"""Case catalogue for the synthetic part of the corpus (valid + deliberately broken)."""
import copy
from decimal import Decimal as D
import synth
from synth import base_xr, base_en, line, SELLER_DE, BUYER_DE, SELLER_FR, BUYER_FR


def deliver(s, date="2026-03-10", country=None):
    s["delivery"] = dict(date=date, country=country)
    return s


def xr(**kw):
    s = deliver(base_xr()); s.update(kw); return s


def en(**kw):
    s = base_en(); s.update(kw); return s


# ---------------------------------------------------------------- valid synthetic specs
def valid_specs():
    V = []
    V.append(("v01_xr_simple_19", xr(), "XRechnung, 2 lines, 19 % VAT, SEPA credit transfer"))
    s = xr(); s["lines"] = [line("Software-Wartung", "1", "1200.00", "S", "19"), line("Schulungsunterlagen", "20", "9.90", "S", "7", "C62")]
    V.append(("v02_xr_two_rates", s, "XRechnung, 19 % and 7 % VAT groups"))
    s = xr(); s["allowances"] = [dict(amount="25.00", reason="Treuerabatt", cat="S", rate=D("19")), dict(amount="12.50", reason="Verpackung", cat="S", rate=D("19"), charge=True)]
    V.append(("v03_xr_doc_allowance_charge", s, "XRechnung with document-level allowance and charge"))
    s = xr(); s["doc"] = "creditnote"; s["id"] = "GS-2026-0007"; s["type"] = "381"
    V.append(("v04_xr_credit_note", s, "XRechnung credit note (type 381)"))
    s = xr(); s["lines"] = [line("Position %02d" % i, str(i), "%d.37" % (i + 3), "S", "19") for i in range(1, 51)]
    V.append(("v05_xr_50_lines", s, "XRechnung with 50 lines"))
    s = xr(); s["lines"] = [line("Käsespätzle & Müsli «Größe» ß", "3", "7.80", "S", "7"), line("中文产品名称 / 日本語の品名", "2", "11.11", "S", "19")]
    s["buyer"]["name"] = "Zürcher Bäckerei AG & Söhne"
    V.append(("v06_xr_unicode", s, "XRechnung with umlauts, XML special characters and CJK text"))
    s = xr(); s["prepaid"] = D("100.00")
    V.append(("v07_xr_prepaid", s, "XRechnung with prepaid amount"))
    V.append(("v08_en_fr_two_rates", en(), "EN 16931, French seller/buyer, 5.5 % and 20 % VAT"))
    s = en(); s["seller"].update(country="ES", vat="ESB12345678", name="Taller Ejemplo SL", city="Madrid", zip="28001", street="Calle Ejemplo 1"); s["buyer"].update(country="ES", city="Sevilla", zip="41001", name="Cliente Muestra SA")
    s["lines"] = [line("Servicio exento", "1", "300.00", "E", "0")]
    V.append(("v09_en_exempt_E", s, "EN 16931, VAT category E (exempt) with exemption reason"))
    s = en(); s["seller"] = copy.deepcopy(SELLER_DE); s["buyer"] = dict(name="Bau Muster GmbH", street="Ringstrasse 5", city="Wien", zip="1010", country="AT", vat="ATU12345678", endpoint="office@bau-muster.example")
    s["lines"] = [line("Bauleistung", "1", "5000.00", "AE", "0")]
    V.append(("v10_en_reverse_charge_AE", s, "EN 16931, VAT category AE (reverse charge) with both VAT ids"))
    s = en(); s["buyer"] = dict(name="Handel Beispiel GmbH", street="Hauptstrasse 9", city="Köln", zip="50667", country="DE", vat="DE987654321", endpoint="info@handel-beispiel.example")
    s["lines"] = [line("Palette Weinflaschen", "4", "250.00", "K", "0")]; deliver(s, "2026-05-01", "DE")
    V.append(("v11_en_intra_community_K", s, "EN 16931, VAT category K (intra-community supply) with delivery date and country"))
    s = en(); s["seller"].update(country="IT", vat="IT12345678901", name="Officina Esempio Srl", city="Milano", zip="20121", street="Via Esempio 3"); s["buyer"].update(country="IT", city="Roma", zip="00100", name="Cliente Prova Spa")
    s["lines"] = [line("Esportazione campioni", "2", "50.00", "Z", "0")]
    V.append(("v12_en_zero_rated_Z", s, "EN 16931, VAT category Z (zero rated)"))
    s = en(); s["cur"] = "SEK"; s["tax_cur"] = "EUR"; s["tax_rate"] = "0.0925"
    s["seller"].update(country="SE", vat="SE556000016701", name="Exempel Konsult AB", city="Stockholm", zip="11122", street="Exempelgatan 4"); s["buyer"].update(country="SE", city="Göteborg", zip="41101", name="Provkund AB")
    s["lines"] = [line("Konsulttimmar", "12", "950.00", "S", "25", "HUR")]; s["pay"] = dict(code="58", iban="SE4550000000058398257466")
    V.append(("v13_en_sek_with_tax_currency", s, "EN 16931, invoice in SEK with VAT also stated in EUR (BT-6)"))
    s = en(); s["lines"] = [line("Vis M3 (prix unitaire à 4 décimales)", "1000", "0.1235", "S", "20", "C62")]
    V.append(("v14_en_4_decimal_price", s, "EN 16931, unit price with 4 decimals"))
    s = en(); s["doc"] = "creditnote"; s["type"] = "381"; s["id"] = "AV-2026-0003"
    V.append(("v15_en_credit_note", s, "EN 16931 credit note (type 381)"))
    s = en(); s["cur"] = "PLN"; s["seller"].update(country="PL", vat="PL1234567890", name="Przykład Sp. z o.o.", city="Kraków", zip="30-001", street="ul. Przykładowa 1"); s["buyer"].update(country="PL", city="Gdańsk", zip="80-001", name="Odbiorca Testowy SA")
    s["lines"] = [line("Usługa", "3", "1000.00", "S", "23")]; s["pay"] = dict(code="58", iban="PL61109010140000071219812874")
    V.append(("v16_en_pln", s, "EN 16931, PLN invoice"))
    s = en(); s["pay"] = dict(code="30", iban="FR1420041010050500013M02606"); s["note"] = "Facture acquittée sous 30 jours."
    V.append(("v17_en_pay_code_30_note", s, "EN 16931, payment means code 30 and an invoice note"))
    s = en(); s["allowances"] = [dict(amount="50.00", reason="Remise commerciale", cat="S", rate=D("20"))]
    s["lines"] = [line("Prestation de conseil", "5", "400.00", "S", "20", "DAY")]
    V.append(("v18_en_doc_allowance", s, "EN 16931 with a document-level allowance"))
    return V


# ---------------------------------------------------------------- known-invalid mutations
# (id, base, builder(spec)->spec, expected rule ids, tolerated collateral ids, description)
def mut(id_, base, expected, tolerated, desc, **mods):
    def build():
        s = xr() if base == "xr" else en()
        om = mods.pop("omit", None) if False else None
        spec = s
        for k, v in mods.items():
            if k == "omit": spec["omit"] = set(v)
            elif k == "over": spec["over"] = dict(v)
            elif k == "fn": v(spec)
            else: spec[k] = v
        return spec
    return (id_, build, expected, tolerated, desc)


def _e_base(s):
    s["seller"].update(country="ES", vat="ESB12345678", name="Taller Ejemplo SL", city="Madrid", zip="28001", street="Calle Ejemplo 1")
    s["buyer"].update(country="ES", city="Sevilla", zip="41001", name="Cliente Muestra SA")
    s["lines"] = [line("Servicio exento", "1", "300.00", "E", "0")]


def _ae_base(s):
    s["seller"] = copy.deepcopy(SELLER_DE)
    s["buyer"] = dict(name="Bau Muster GmbH", street="Ringstrasse 5", city="Wien", zip="1010", country="AT", vat="ATU12345678", endpoint="office@bau-muster.example")
    s["lines"] = [line("Bauleistung", "1", "5000.00", "AE", "0")]


def _k_base(s, **kw):
    s["buyer"] = dict(name="Handel Beispiel GmbH", street="Hauptstrasse 9", city="Köln", zip="50667", country="DE", vat="DE987654321", endpoint="info@handel-beispiel.example")
    s["lines"] = [line("Palette Weinflaschen", "4", "250.00", "K", "0")]
    deliver(s, "2026-05-01", "DE")


def mutations():
    M = []
    a = M.append
    # EN 16931 mandatory elements
    a(mut("BR-02", "en", ["BR-02"], [], "Invoice number (BT-1) missing", omit={"id"}))
    a(mut("BR-03", "xr", ["BR-03"], [], "Issue date (BT-2) missing", omit={"issue"}))
    a(mut("BR-04", "en", ["BR-04"], [], "Invoice type code (BT-3) missing", omit={"type"}))
    a(mut("BR-05", "xr", ["BR-05"], [], "Invoice currency code (BT-5) missing", omit={"cur"}))
    a(mut("BR-06", "en", ["BR-06"], [], "Seller name (BT-27) missing", omit={"seller_name"}))
    a(mut("BR-07", "xr", ["BR-07"], [], "Buyer name (BT-44) missing", omit={"buyer_name"}))
    a(mut("BR-08", "en", ["BR-08"], [], "Seller postal address (BG-5) missing", omit={"seller_addr"}))
    a(mut("BR-09", "xr", ["BR-09"], [], "Seller country code (BT-40) missing", omit={"seller_country"}))
    a(mut("BR-10", "en", ["BR-10"], [], "Buyer postal address (BG-8) missing", omit={"buyer_addr"}))
    a(mut("BR-11", "xr", ["BR-11"], [], "Buyer country code (BT-55) missing", omit={"buyer_country"}))
    a(mut("BR-21", "en", ["BR-21"], [], "Invoice line identifier (BT-126) missing", omit={"line_id"}))
    a(mut("BR-22", "xr", ["BR-22"], [], "Invoiced quantity (BT-129) missing on a line", omit={"line_qty"}))
    a(mut("BR-23", "en", ["BR-23"], [], "Invoiced quantity unit of measure (BT-130) missing", omit={"line_unit"}))
    a(mut("BR-24", "xr", ["BR-24"], [], "Invoice line net amount (BT-131) missing", omit={"line_net"}))
    a(mut("BR-25", "en", ["BR-25"], [], "Item name (BT-153) missing", omit={"item_name"}))
    a(mut("BR-26", "xr", ["BR-26"], [], "Item net price (BT-146) missing", omit={"line_price"}))
    a(mut("BR-CO-04", "en", ["BR-CO-04"], ["BR-S-08"], "Line VAT category code (BT-151) missing", omit={"line_vat_cat"}))
    a(mut("BR-CO-09", "xr", ["BR-CO-09"], [], "Seller VAT id without ISO 3166 country prefix", over={"seller_vat_value": "123456789"}))
    # calculation rules
    a(mut("BR-CO-10", "en", ["BR-CO-10"], ["BR-CO-13"], "Sum of line net amounts (BT-106) does not equal the sum of the lines", over={"total_line": "1.00"}))
    a(mut("BR-CO-13", "xr", ["BR-CO-13"], ["BR-CO-15"], "Invoice total without VAT (BT-109) inconsistent", over={"total_excl": "1.00"}))
    a(mut("BR-CO-14", "en", ["BR-CO-14"], ["BR-CO-15"], "Invoice total VAT amount (BT-110) differs from the VAT breakdown", over={"total_vat": "1.00"}))
    a(mut("BR-CO-15", "xr", ["BR-CO-15"], ["BR-CO-16"], "Invoice total with VAT (BT-112) differs from net + VAT", over={"total_incl": "1.00"}))
    a(mut("BR-CO-16", "en", ["BR-CO-16"], [], "Amount due (BT-115) differs from total - prepaid", over={"payable": "1.00"}))
    a(mut("BR-CO-17", "xr", ["BR-CO-17"], ["BR-CO-14"], "VAT category tax amount (BT-117) differs from taxable amount x rate", over={"breakdown_tax": "1.00"}))
    # VAT category rules
    a(mut("BR-S-02", "en", ["BR-S-02"], ["BR-CO-26"], "Standard-rated line but no seller VAT identifier", omit={"seller_vat"}))
    a(mut("BR-S-05", "en", ["BR-S-05"], ["BR-S-08"], "Standard-rated line with VAT rate 0", over={"line_rate_value": "0"}))
    a(mut("BR-E-10", "en", ["BR-E-10"], [], "VAT category E without exemption reason", fn=_e_base, omit={"exempt_reason"}))
    a(mut("BR-AE-02", "en", ["BR-AE-02"], [], "Reverse charge line but no buyer VAT identifier", fn=_ae_base, omit={"buyer_vat"}))
    a(mut("BR-AE-10", "en", ["BR-AE-10"], [], "Reverse charge breakdown without exemption reason", fn=_ae_base, omit={"ae_reason"}))
    a(mut("BR-IC-02", "en", ["BR-IC-02"], [], "Intra-community supply but no buyer VAT identifier", fn=_k_base, omit={"buyer_vat"}))
    a(mut("BR-IC-12", "en", ["BR-IC-12"], [], "Intra-community supply but no deliver-to country", fn=_k_base, omit={"delivery_country"}))
    # code lists
    a(mut("BR-CL-01", "en", ["BR-CL-01"], [], "Invoice type code not in UNTDID 1001 subset", over={"type": "999"}))
    a(mut("BR-CL-04", "en", ["BR-CL-04"], ["BR-CL-03"], "Invoice currency is not an ISO 4217 code", over={"cur": "EUX"}))
    a(mut("BR-CL-14", "en", ["BR-CL-14"], [], "Seller country is not an ISO 3166-1 code", over={"seller_country": "XX"}))
    a(mut("BR-CL-16", "en", ["BR-CL-16"], [], "Payment means code not in UNCL4461", over={"pay_code": "99"}))
    a(mut("BR-CL-23", "en", ["BR-CL-23"], [], "Unit code not in UN/ECE Rec 20/21 (generic EN 16931: fatal)", over={"unit": "ZZZ"}))
    # XRechnung (BR-DE)
    a(mut("BR-DE-1", "xr", ["BR-DE-1"], [], "XRechnung: payment instructions (BG-16) missing", omit={"pay"}))
    a(mut("BR-DE-2", "xr", ["BR-DE-2"], ["BR-DE-5", "BR-DE-6", "BR-DE-7"], "XRechnung: seller contact (BG-6) missing", omit={"seller_contact"}))
    a(mut("BR-DE-3", "xr", ["BR-DE-3"], [], "XRechnung: seller city (BT-37) missing", omit={"seller_city"}))
    a(mut("BR-DE-4", "xr", ["BR-DE-4"], [], "XRechnung: seller post code (BT-38) missing", omit={"seller_zip"}))
    a(mut("BR-DE-5", "xr", ["BR-DE-5"], [], "XRechnung: seller contact point (BT-41) missing", omit={"seller_contact_name"}))
    a(mut("BR-DE-6", "xr", ["BR-DE-6"], [], "XRechnung: seller contact phone (BT-42) missing", omit={"seller_phone"}))
    a(mut("BR-DE-7", "xr", ["BR-DE-7"], [], "XRechnung: seller contact e-mail (BT-43) missing", omit={"seller_email"}))
    a(mut("BR-DE-8", "xr", ["BR-DE-8"], [], "XRechnung: buyer city (BT-52) missing", omit={"buyer_city"}))
    a(mut("BR-DE-9", "xr", ["BR-DE-9"], [], "XRechnung: buyer post code (BT-53) missing", omit={"buyer_zip"}))
    a(mut("BR-DE-15", "xr", ["BR-DE-15"], [], "XRechnung: buyer reference (BT-10) missing", omit={"buyer_ref"}))
    a(mut("BR-DE-23-a", "xr", ["BR-DE-23-a"], [], "XRechnung: credit transfer (58) without IBAN", omit={"iban"}))
    # multi-error documents
    a(mut("MULTI-1", "xr", ["BR-02", "BR-CO-16", "BR-DE-15"], [], "Three unrelated errors in one document", omit={"id", "buyer_ref"}, over={"payable": "1.00"}))
    a(mut("MULTI-2", "en", ["BR-06", "BR-10", "BR-CO-16"], ["BR-11"], "Seller name and buyer address missing, amount due wrong", omit={"seller_name", "buyer_addr"}, over={"payable": "1.00"}))
    a(mut("MULTI-3", "xr", ["BR-DE-2", "BR-DE-1", "BR-DE-15", "BR-DE-3"], ["BR-DE-5", "BR-DE-6", "BR-DE-7"], "Four XRechnung-specific rules broken at once", omit={"seller_contact", "pay", "buyer_ref", "seller_city"}))
    return M


# ---------------------------------------------------------------- format / schema failures (post-processing of a valid file)
def format_cases():
    """(id, base spec factory, syntax-or-both, transform(bytes,str syntax)->bytes, expected_rules, desc)"""
    F = []
    def trunc(b, syn): return b[: b.rfind(b"</")] + b"\n"
    F.append(("FMT-not-wellformed", "en", ["ubl", "cii"], trunc, [], "XML not well-formed (closing tag removed)"))
    def unknown_el(b, syn):
        if syn == "ubl": return b.replace(b"<cbc:ID>", b"<cbc:Bogus>x</cbc:Bogus><cbc:ID>", 1)
        return b.replace(b"<rsm:ExchangedDocument>", b"<rsm:Bogus>x</rsm:Bogus><rsm:ExchangedDocument>", 1)
    F.append(("FMT-unknown-element", "xr", ["ubl", "cii"], unknown_el, ["XSD"], "Unknown element inserted (XML Schema violation)"))
    def bad_date(b, syn):
        if syn == "ubl": return b.replace(b"<cbc:IssueDate>2026-03-14</cbc:IssueDate>", b"<cbc:IssueDate>14.03.2026</cbc:IssueDate>")
        return b.replace(b"<rsm:ExchangedDocument>", b"<rsm:ExchangedDocument>\n    <ram:Bogus/>", 1)
    F.append(("FMT-bad-date-or-order", "xr", ["ubl", "cii"], bad_date, ["XSD"], "UBL: date not xs:date; CII: unexpected element at start of ExchangedDocument (XML Schema violation)"))
    def wrong_root(b, syn): return b'<?xml version="1.0" encoding="UTF-8"?>\n<html><body><p>not an invoice</p></body></html>\n'
    F.append(("FMT-wrong-root", "en", ["xml"], wrong_root, [], "Well-formed XML that is not an invoice"))
    def empty(b, syn): return b""
    F.append(("FMT-empty-file", "en", ["xml"], empty, [], "Empty file"))
    def text(b, syn): return b"This is a plain text file, not an invoice.\n"
    F.append(("FMT-plain-text", "en", ["xml"], text, [], "Plain text with an .xml extension"))
    def no_total(b, syn):
        if syn == "ubl":
            i = b.find(b"<cac:LegalMonetaryTotal>"); j = b.find(b"</cac:LegalMonetaryTotal>") + len(b"</cac:LegalMonetaryTotal>")
            return b[:i] + b[j:]
        i = b.find(b"<ram:SpecifiedTradeSettlementHeaderMonetarySummation>"); j = b.find(b"</ram:SpecifiedTradeSettlementHeaderMonetarySummation>") + len(b"</ram:SpecifiedTradeSettlementHeaderMonetarySummation>")
        return b[:i] + b[j:]
    F.append(("FMT-no-monetary-total", "xr", ["ubl", "cii"], no_total, ["XSD"], "Monetary total block removed (UBL: XML Schema violation; CII: schema-valid but rules BR-12/BR-13/BR-14/BR-15/BR-CO-x apply)"))
    return F


# ---------------------------------------------------------------- valid by policy, but a warning is expected
def warning_cases():
    """(id, base, builder mods, expected warning ids, description). The pinned KoSIT scenarios.xml / XRechnung Schematron define these as non-fatal."""
    W = []
    def spec(base, **mods):
        s = xr() if base == "xr" else en()
        for k, v in mods.items():
            if k == "over": s["over"] = dict(v)
            elif k == "omit": s["omit"] = set(v)
            else: s[k] = v
        return s
    W.append(("WARN-BR-DE-17", lambda: spec("xr", over={"type": "751"}), ["BR-DE-17"], "XRechnung: type code 751 is only a SHOULD violation (BR-DE-17 is a warning), so the invoice is acceptable"))
    W.append(("WARN-BR-CL-23-xrechnung", lambda: spec("xr", over={"unit": "ZZZ"}), ["BR-CL-23"], "XRechnung: unit code outside UN/ECE Rec 20/21; the KoSIT XRechnung scenarios downgrade BR-CL-23 to a warning, so the invoice is acceptable"))
    return W
