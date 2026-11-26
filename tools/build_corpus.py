#!/usr/bin/env python3
"""Build corpus/ and corpus/manifest.json.

Official files are copied byte-for-byte from the pinned upstream sources (see SOURCES in this file),
synthetic files are generated deterministically by tools/synth.py + tools/cases.py.

Usage: python3 tools/build_corpus.py --upstream /path/to/upstream-dir [--out corpus]
  upstream dir layout (made by tools/fetch_upstream.sh):
    kosit-testsuite/  cen-repo/  mustang/
"""
import argparse, hashlib, json, os, re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import synth, cases
from lxml import etree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

XSD = {"ubl": None, "cii": None}


def load_xsd(cfg):
    XSD["ubl"] = etree.XMLSchema(etree.parse(str(Path(cfg) / "resources/ubl/2.1/xsd/maindoc/UBL-Invoice-2.1.xsd")))
    XSD["ubl-cn"] = etree.XMLSchema(etree.parse(str(Path(cfg) / "resources/ubl/2.1/xsd/maindoc/UBL-CreditNote-2.1.xsd")))
    XSD["cii"] = etree.XMLSchema(etree.parse(str(Path(cfg) / "resources/cii/16b/xsd/CrossIndustryInvoice_100pD16B.xsd")))


def xsd_valid(data: bytes, syntax: str):
    try:
        doc = etree.fromstring(data)
    except Exception:
        return False
    key = syntax
    if syntax == "ubl" and etree.QName(doc).localname == "CreditNote": key = "ubl-cn"
    return XSD[key].validate(etree.ElementTree(doc))


def sha(b): return hashlib.sha256(b).hexdigest()


def extract_xml(pdf: Path):
    """Extract the embedded XML with poppler's pdfdetach (used only for tools that cannot read PDFs)."""
    import subprocess
    x = pdf.with_suffix(".pdf.embedded.xml")
    r = subprocess.run(["pdfdetach", "-save", "1", "-o", str(x), str(pdf)], capture_output=True, text=True)
    if r.returncode != 0 or not x.exists():
        return None
    return str(x.relative_to(pdf.parents[len(pdf.parents) - 1 - 0] if False else CORPUS_ROOT))


CORPUS_ROOT = None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", required=True)
    ap.add_argument("--kosit-config", required=True, help="unzipped KoSIT XRechnung validator configuration (for XSDs used only to classify mutations)")
    ap.add_argument("--out", default=str(ROOT / "corpus"))
    a = ap.parse_args()
    global CORPUS_ROOT
    up = Path(a.upstream); out = Path(a.out); CORPUS_ROOT = out
    load_xsd(a.kosit_config)
    known = set()
    for f in Path(a.kosit_config).rglob("*.xsl"):
        known |= set(re.findall(r'id="([A-Za-z0-9_.-]+)"', f.read_text(errors="ignore")))
    known |= {"XSD"}
    for sub in ("official", "synthetic"):
        shutil.rmtree(out / sub, ignore_errors=True)
    man = []

    def add(**kw):
        man.append(kw)

    # ---------------- official: KoSIT test suite (Apache-2.0)
    ks = up / "kosit-testsuite" / "instances"
    for sub, prof in (("standard", "xrechnung"), ("extension", "xrechnung-extension"), ("technical-cases/cius", "xrechnung"), ("technical-cases/cvd", "xrechnung-cvd")):
        for f in sorted((ks / sub).glob("*.xml")):
            syn = "cii" if "uncefact" in f.name else "ubl"
            rel = f"official/kosit-xrechnung-testsuite/{sub.replace('/', '-')}/{f.name}"
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            data = f.read_bytes(); (out / rel).write_bytes(data)
            add(id="kosit-" + sub.replace("/", "-") + "-" + f.stem, path=rel, group="official-kosit", source="itplr-kosit/xrechnung-testsuite v2026-08-31 (instances/%s/%s)" % (sub, f.name),
                licence="Apache-2.0", format="xml", syntax=syn, profile=prof, expected_valid=True, expected_rules=[], tolerated_extra=[], verdict_only=False,
                description="Official positive XRechnung test instance", sha256=sha(data))

    # ---------------- official: CEN/TC 434 examples (EUPL-1.2)
    cen = up / "cen-repo"
    for sub, syn in (("ubl/examples", "ubl"), ("cii/examples", "cii")):
        for f in sorted((cen / sub).iterdir()):
            if f.suffix.lower() != ".xml": continue
            head = f.read_bytes()[:4000].decode("utf-8", "replace")
            if "urn:ferd:CrossIndustryDocument" in head or "poacc:billing:3.0" in head:
                print("skip (out of scope: ZUGFeRD 1.0 / Peppol BIS 3):", sub, f.name); continue
            clean = re.sub(r"[^A-Za-z0-9._-]+", "_", f.name)
            clean = re.sub(r"\.XML$", ".xml", clean)
            rel = f"official/cen-en16931-examples/{syn}/{clean}"
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            data = f.read_bytes(); (out / rel).write_bytes(data)
            add(id="cen-%s-%s" % (syn, Path(clean).stem), path=rel, group="official-cen", source="ConnectingEurope/eInvoicing-EN16931 @ %s (%s/%s)" % (os.environ.get("CEN_COMMIT", "b17b269"), sub, f.name),
                licence="EUPL-1.2", format="xml", syntax=syn, profile="en16931", expected_valid=True, expected_rules=[], tolerated_extra=[], verdict_only=False,
                description="Official CEN example invoice (CEN's CI validates these as passing)", sha256=sha(data))

    # ---------------- official: Mustang project (Apache-2.0)
    mv = up / "mustang" / "validator" / "src" / "test" / "resources"
    for name, valid, rules, vo, desc in (
        ("validXRV30.xml", True, [], False, "Mustang test: valid XRechnung 3.0 CII (asserted valid in ZUGFeRDValidatorTest)"),
        ("invalidXRV30.xml", False, [], True, "Mustang test: invalid XRechnung 3.0 CII (asserted invalid, 4 errors, in ZUGFeRDValidatorTest)"),
        ("invalidXRV30_BR-DEC-23.xml", False, ["BR-DEC-23"], False, "Mustang regression test: BR-DEC-23 must fire (XMLValidatorTest)"),
    ):
        data = (mv / name).read_bytes()
        rel = f"official/mustang-validator-tests/{name}"
        (out / rel).parent.mkdir(parents=True, exist_ok=True); (out / rel).write_bytes(data)
        isp = name.endswith(".pdf")
        extra = {}
        if isp:
            extra["xml_for_xml_only_tools"] = extract_xml(out / rel)
        add(id="mustang-" + Path(name).stem, path=rel, group="official-mustang", source="ZUGFeRD/mustangproject core-2.26.0 (validator/src/test/resources/%s)" % name,
            licence="Apache-2.0", format="pdf" if isp else "xml", syntax="pdf" if isp else "cii", profile="xrechnung", expected_valid=valid, expected_rules=rules, tolerated_extra=[],
            verdict_only=vo, description=desc, sha256=sha(data), **extra)

    # ---------------- synthetic
    def put(group, cid, syntax, data, **kw):
        rel = f"synthetic/{group}/{cid}.{ 'ubl' if syntax=='ubl' else 'cii'}.xml" if syntax in ("ubl", "cii") else f"synthetic/{group}/{cid}.xml"
        (out / rel).parent.mkdir(parents=True, exist_ok=True); (out / rel).write_bytes(data)
        add(id=f"{group}-{cid}" + (f"-{syntax}" if syntax in ("ubl", "cii") else ""), path=rel, group="synthetic-" + group, source="tools/synth.py + tools/cases.py (%s)" % cid,
            licence="Apache-2.0", format="xml", syntax=syntax if syntax in ("ubl", "cii") else "unknown", sha256=sha(data), **kw)

    for cid, spec, desc in cases.valid_specs():
        for syn in ("ubl", "cii"):
            data = synth.render(spec, syn).encode()
            assert xsd_valid(data, syn), (cid, syn)
            put("valid", cid, syn, data, profile="xrechnung" if spec["profile"] == "xr" else "en16931", expected_valid=True, expected_rules=[], tolerated_extra=[], verdict_only=False, description=desc)

    for cid, build, expected, tol, desc in cases.mutations():
        for syn in ("ubl", "cii"):
            spec = build()
            data = synth.render(spec, syn).encode()
            exp = list(expected); note = ""; tol_i = list(tol)
            if not xsd_valid(data, syn):
                exp = ["XSD"]; tol_i = list(expected) + list(tol); note = " [schema-level in %s syntax: the element is mandatory in the XML Schema]" % syn.upper()
            put("invalid", cid, syn, data, profile="xrechnung" if spec["profile"] == "xr" else "en16931", expected_valid=False, expected_rules=exp,
                tolerated_extra=tol_i, verdict_only=False, description=desc + note)

    for cid, build, wexp, desc in cases.warning_cases():
        for syn in ("ubl", "cii"):
            spec = build(); data = synth.render(spec, syn).encode()
            assert xsd_valid(data, syn), (cid, syn)
            put("warning", cid, syn, data, profile="xrechnung" if spec["profile"] == "xr" else "en16931", expected_valid=True, expected_rules=[], expected_warnings=list(wexp),
                tolerated_extra=[], verdict_only=False, description=desc)

    for cid, base, syns, fn, exp, desc in cases.format_cases():
        spec = cases.xr() if base == "xr" else cases.en()
        for syn in syns:
            rsyn = "ubl" if syn in ("ubl", "xml") else "cii"
            data = fn(synth.render(spec, rsyn).encode(), rsyn)
            if exp == ["XSD"] and syn in ("ubl", "cii") and xsd_valid(data, syn):
                # schema-valid after all (e.g. element optional in this syntax): rule-class instead
                print("NOTE format case %s/%s is schema-valid; marked verdict-only" % (cid, syn))
                put("format", cid, syn, data, profile="en16931", expected_valid=False, expected_rules=[], tolerated_extra=[], verdict_only=True, description=desc + " [schema-valid in %s syntax]" % syn.upper())
                continue
            put("format", cid, syn if syn in ("ubl", "cii") else "xml", data, profile="n/a", expected_valid=False, expected_rules=exp,
                tolerated_extra=[], verdict_only=(exp == []), description=desc)

    # ---------------- synthetic ZUGFeRD / Factur-X PDFs (Mustang `combine` embeds our CII XML into Mustang's sample PDF/A-3 carrier)
    import subprocess, tempfile
    carrier = up / "mustang" / "library" / "src" / "test" / "resources" / "MustangGnuaccountingBeispielRE-20170509_505blanko.pdf"
    docker = os.environ.get("DOCKER", "docker").split()
    pdf_cases = [("pdf-valid-en-fr", "valid", "v08_en_fr_two_rates", None, "E", True, []),
                 ("pdf-valid-xr-simple", "valid", "v01_xr_simple_19", None, "X", True, []),
                 ("pdf-valid-xr-allowance", "valid", "v03_xr_doc_allowance_charge", None, "X", True, []),
                 ("pdf-valid-en-credit-note", "valid", "v15_en_credit_note", None, "E", True, [])]
    mut_by_id = {c[0]: c for c in cases.mutations()}
    for mid, prof in (("BR-CO-16", "E"), ("BR-02", "E"), ("BR-DE-15", "X"), ("BR-CO-10", "E"), ("BR-S-02", "E"), ("BR-DE-1", "X"), ("MULTI-1", "X")):
        c = mut_by_id[mid]
        pdf_cases.append(("pdf-invalid-" + mid, "invalid", mid, c, prof, False, c[2]))
    vspecs = {c[0]: c for c in cases.valid_specs()}
    work = Path(tempfile.mkdtemp()); os.chmod(work, 0o777)
    shutil.copy(carrier, work / "carrier.pdf")
    for pid, kind, ref, mc, prof, valid, exp in pdf_cases:
        spec = vspecs[ref][1] if kind == "valid" else mc[1]()
        xml = synth.render(spec, "cii").encode()
        tol_p = list(mc[3]) if mc else []
        if kind == "invalid" and not xsd_valid(xml, "cii"):
            tol_p = list(exp) + tol_p; exp = ["XSD"]
        (work / "in.xml").write_bytes(xml)
        r = subprocess.run(docker + ["run", "--rm", "--network", "none", "-v", f"{work}:/d", "einvoice-bench/mustang:local", "java", "-jar", "/opt/mustang.jar", "--action", "combine",
                            "--source", "/d/carrier.pdf", "--source-xml", "/d/in.xml", "--out", "/d/out.pdf", "--format", "fx", "--version", "2", "--profile", prof,
                            "--no-additional-attachments", "--attachments", ""], capture_output=True, text=True)
        if not (work / "out.pdf").exists():
            raise SystemExit("combine failed for %s: %s" % (pid, r.stdout[-300:] + r.stderr[-300:]))
        data = (work / "out.pdf").read_bytes(); (work / "out.pdf").unlink()
        rel = f"synthetic/pdf/{pid}.pdf"; (out / rel).parent.mkdir(parents=True, exist_ok=True); (out / rel).write_bytes(data)
        add(id=pid, path=rel, group="synthetic-pdf", source="tools/build_corpus.py: Mustang 2.26.0 combine of synthetic CII (%s) into Mustang's sample PDF/A-3 carrier" % ref,
            licence="Apache-2.0", format="pdf", syntax="pdf", profile="xrechnung" if prof == "X" else "en16931", expected_valid=valid, expected_rules=list(exp),
            tolerated_extra=tol_p, verdict_only=False, description=(vspecs[ref][2] if kind == "valid" else mc[4]) + " (embedded in a ZUGFeRD/Factur-X PDF)",
            sha256=sha(data), xml_for_xml_only_tools=extract_xml(out / rel))
    # a PDF without any embedded e-invoice
    rel = "synthetic/pdf/pdf-no-embedded-xml.pdf"; shutil.copy(carrier, out / rel)
    add(id="pdf-no-embedded-xml", path=rel, group="synthetic-pdf", source="Mustang sample PDF (Apache-2.0), no embedded XML", licence="Apache-2.0", format="pdf", syntax="pdf", profile="n/a",
        expected_valid=False, expected_rules=[], tolerated_extra=[], verdict_only=True, description="PDF with no embedded e-invoice XML", sha256=sha(carrier.read_bytes()), xml_for_xml_only_tools=None)

    unknown = sorted({r for m in man for r in m["expected_rules"] + m.get("expected_warnings", []) + m.get("tolerated_extra", [])} - known)
    if unknown: raise SystemExit("expected/tolerated rule ids not present in the pinned rule artefacts: %s" % unknown)
    (out / "manifest.json").write_text(json.dumps(sorted(man, key=lambda m: m["path"]), indent=1, ensure_ascii=False) + "\n")
    from collections import Counter
    print("cases:", len(man), dict(Counter(m["group"] for m in man)))


if __name__ == "__main__":
    main()
