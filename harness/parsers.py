"""Normalise each tool's raw output to: {verdict, errors:[{rule_id,text,location,line,bt,fix}], warnings:[...], note}.
verdict: 'valid' | 'invalid' | 'crash' (no parseable result).
rule_id 'XSD' stands for any XML Schema (format) error, 'XML' for not-well-formed / unparseable input, '' for an error without a rule id."""
import json, re, xml.etree.ElementTree as ET

BT_RE = re.compile(r"\b(BT|BG)-\d+(?:-\d+)?\b")


def _msg(rule_id, text, location="", line=None, bt=None, fix=None):
    bts = set(BT_RE.findall(text or "")) and sorted({m.group(0) for m in BT_RE.finditer(text or "")})
    if bt: bts = sorted(set(bts or []) | set(bt))
    return dict(rule_id=rule_id, text=(text or "").strip(), location=location or "", line=line, bt=bts or [], fix=fix or "")


def local(tag): return tag.rsplit("}", 1)[-1]


# ------------------------------------------------------------------ KoSIT validator (varl report)
def parse_kosit(report_path, out_path, rc):
    try:
        root = ET.parse(report_path).getroot()
    except Exception as e:
        return dict(verdict="crash", errors=[], warnings=[], note="no parseable report: %s" % e)
    verdict = None; errors = []; warnings = []; note = ""
    for el in root.iter():
        n = local(el.tag)
        if n == "accept": verdict = "valid"
        elif n == "reject": verdict = "invalid"
    # in the KoSIT report "accept" appears inside assessment; acceptRecommendation attr is the machine verdict
    for step in root.iter():
        if local(step.tag) != "validationStepResult": continue
        sid = step.attrib.get("id", "")
        for m in step:
            if local(m.tag) != "message": continue
            lvl = m.attrib.get("level", "")
            code = m.attrib.get("code", "")
            txt = "".join(m.itertext())
            rid = "XSD" if "xsd" in sid else code
            rec_ = _msg(rid, txt, m.attrib.get("xpathLocation", ""))
            (errors if lvl == "error" else warnings).append(rec_)
    for el in root.iter():
        if local(el.tag) == "processingError" or (local(el.tag) == "message" and el.attrib.get("level") == "error" and False):
            txt = "".join(el.itertext()).strip()
            errors.append(_msg("XML", txt)); note = "processing error"
    if verdict is None:
        # no scenario matched / unparseable input -> KoSIT rejects the document
        verdict = "invalid" if rc != 0 else "valid"
    if not errors and verdict == "invalid":
        # rejected without a rule message (e.g. unknown document type)
        txt = " ".join("".join(e.itertext()).strip() for e in root.iter() if local(e.tag) in ("explanation", "noScenarioMatched"))[:300]
        errors.append(_msg("", txt or "rejected without message")); note = note or "rejected without rule message"
    if verdict == "valid":   # an accepted document has no blocking errors (KoSIT keeps the CEN level on downgraded messages)
        warnings = errors + warnings; errors = []
    return dict(verdict=verdict, errors=errors, warnings=warnings, note=note)


# ------------------------------------------------------------------ Mustang CLI
def parse_mustang(report_path, out_path, rc):
    try:
        raw = open(out_path, encoding="utf-8", errors="replace").read()
    except Exception:
        return dict(verdict="crash", errors=[], warnings=[], note="no output")
    i = raw.find("<validation"); j = raw.rfind("</validation>")
    if i < 0 or j < 0:
        return dict(verdict="crash", errors=[], warnings=[], note="no <validation> element")
    try:
        root = ET.fromstring(raw[i:j + len("</validation>")])
    except Exception as e:
        return dict(verdict="crash", errors=[], warnings=[], note="unparseable: %s" % e)
    summ = root.find("summary")
    verdict = "valid" if (summ is not None and summ.attrib.get("status") == "valid") else "invalid"
    errors = []; warnings = []
    for el in root.iter():
        n = local(el.tag)
        if n not in ("error", "warning", "notice"): continue
        txt = "".join(el.itertext()).strip()
        m = re.search(r"\[ID ([A-Za-z0-9._-]+)\]", txt) or re.match(r"\[([A-Za-z0-9._-]+)\]", txt)
        rid = m.group(1) if m else ""
        if n == "error" and not rid:
            # Mustang XML-schema errors carry no rule id
            rid = "XSD" if re.search(r"xsd|schema|cvc-|element|Invalid content", txt, re.I) else ""
        rec = _msg(rid, txt, el.attrib.get("location", ""))
        (errors if n == "error" else warnings).append(rec)
    return dict(verdict=verdict, errors=errors, warnings=warnings, note="")


# ------------------------------------------------------------------ W System JSON (free image and API share this schema)
def _wsys_items(items):
    out = []
    for e in items:
        expl = e.get("explain") or {}
        rid = e.get("rule_id", "")
        if e.get("error_class") == "format" and not re.match(r"^(BR|PEPPOL|XR|SCH)", rid or ""):
            rid = "XSD"
        out.append(_msg(rid, e.get("message", ""), e.get("location", ""), e.get("line"), e.get("business_terms"), expl.get("fix") or e.get("fix") or ""))
    return out


def parse_wsys_obj(j):
    if "files" in j: j = j["files"][0]
    if "valid" not in j:
        return dict(verdict="crash", errors=[], warnings=[], note="no valid field: %s" % str(j)[:120])
    errs = _wsys_items(j.get("errors", [])); warns = _wsys_items(j.get("warnings", []))
    return dict(verdict="valid" if j["valid"] else "invalid", errors=errs, warnings=warns, note=j.get("note", ""), _ms=j.get("ms"))


def parse_wsv(report_path, out_path, rc):
    try:
        raw = open(out_path, encoding="utf-8", errors="replace").read()
        i = raw.find("{")
        j = json.loads(raw[i:])
    except Exception as e:
        return dict(verdict="crash", errors=[], warnings=[], note="unparseable: %s" % e)
    return parse_wsys_obj(j)


PARSERS = dict(kosit=parse_kosit, mustang=parse_mustang, wsv=parse_wsv)
