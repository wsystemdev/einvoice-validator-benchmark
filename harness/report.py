"""Scoring + REPORT.md generation. Pure functions over (manifest cases, normalised results, timings, meta)."""
import csv, io, json, re, statistics
from collections import Counter, defaultdict

TOOL_LABEL = {"kosit": "KoSIT validator 1.6.3 (+XRechnung config 2026-08-31)", "mustang": "Mustang CLI 2.26.0",
              "wsv": "W System free validator image 0.1.0-beta.2", "api": "W System API free tier (anonymous)"}
SHORT = {"kosit": "KoSIT", "mustang": "Mustang", "wsv": "W System image", "api": "W System API"}
GERMAN = re.compile(r"\b(und|der|die|das|eine|ein|muss|müssen|soll|sollte|nicht|wenn|Rechnung|Angabe|enthalten|darf|oder)\b", re.I)


def reported_ids(res, level="errors"):
    return {e["rule_id"] for e in res.get(level, []) if e["rule_id"]}


def score_case(m, res):
    """Return dict(ok, verdict_ok, rules_ok, exact, extras, missing, verdict)."""
    v = res["verdict"]
    verdict_ok = v != "crash" and ((v == "valid") == m["expected_valid"])
    exp = set(m["expected_rules"]); tol = set(m.get("tolerated_extra", []))
    rep = reported_ids(res)
    rules_ok = True; missing = []
    if (not m["expected_valid"]) and exp and not m.get("verdict_only"):
        missing = sorted(exp - rep); rules_ok = not missing
    extras = sorted(rep - exp - tol) if not m["expected_valid"] else sorted(rep)
    ew = set(m.get("expected_warnings", []))
    warn_missing = sorted(ew - rep - reported_ids(res, "warnings"))
    rules_ok = rules_ok and not warn_missing
    missing = missing + warn_missing
    ok = verdict_ok and rules_ok
    exact = ok and not extras
    return dict(ok=ok, verdict_ok=verdict_ok, rules_ok=rules_ok, exact=exact, extras=extras, missing=missing, verdict=v)


def pct(a, b): return "n/a" if b == 0 else "%.1f%%" % (100.0 * a / b)


def stats(vals):
    vals = sorted(vals)
    if not vals: return None
    n = len(vals)
    return dict(n=n, median=statistics.median(vals), p95=vals[min(n - 1, int(round(0.95 * (n - 1))))], mean=statistics.fmean(vals), min=vals[0], max=vals[-1])


def fmt_ms(x): return "n/a" if x is None else ("%.0f" % x if x >= 100 else "%.1f" % x)


def accuracy_table(tools, cases, results, only_ids=None):
    rows = []
    for t in tools:
        R = results.get(t, {})
        cs = [m for m in cases if m["id"] in R and (only_ids is None or m["id"] in only_ids)]
        sc = {m["id"]: score_case(m, R[m["id"]]) for m in cs}
        valid = [m for m in cs if m["expected_valid"]]
        inval = [m for m in cs if not m["expected_valid"]]
        withrules = [m for m in inval if m["expected_rules"] and not m.get("verdict_only")]
        fp = sum(1 for m in valid if not sc[m["id"]]["verdict_ok"])
        fn = sum(1 for m in inval if not sc[m["id"]]["verdict_ok"])
        passed = sum(1 for m in cs if sc[m["id"]]["ok"])
        rules_hit = sum(1 for m in withrules if sc[m["id"]]["rules_ok"] and sc[m["id"]]["verdict_ok"])
        exact = sum(1 for m in cs if sc[m["id"]]["exact"])
        crash = sum(1 for m in cs if sc[m["id"]]["verdict"] == "crash")
        rows.append(dict(tool=t, n=len(cs), passed=passed, valid_n=len(valid), fp=fp, inval_n=len(inval), fn=fn, rules_n=len(withrules), rules_hit=rules_hit, exact=exact, crash=crash, sc=sc))
    return rows


def md_acc(rows):
    o = ["| Tool | Files | Correct (verdict + expected rule ids) | False positives (valid file rejected) | False negatives (invalid file accepted) | Expected rule id found | Exact (no unexpected extra rule ids) | No result / crash |",
         "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        o.append("| %s | %d | **%s** (%d/%d) | %s (%d/%d) | %s (%d/%d) | %s (%d/%d) | %s (%d/%d) | %d |" % (
            SHORT[r["tool"]], r["n"], pct(r["passed"], r["n"]), r["passed"], r["n"], pct(r["fp"], r["valid_n"]), r["fp"], r["valid_n"],
            pct(r["fn"], r["inval_n"]), r["fn"], r["inval_n"], pct(r["rules_hit"], r["rules_n"]), r["rules_hit"], r["rules_n"], pct(r["exact"], r["n"]), r["exact"], r["n"], r["crash"]))
    return "\n".join(o)


def group_table(tools, cases, results, groups):
    o = ["| Group (files) | " + " | ".join(SHORT[t] for t in tools) + " |", "|---|" + "---:|" * len(tools)]
    for g, label in groups:
        cs = [m for m in cases if m["group"] == g]
        cells = []
        for t in tools:
            R = results.get(t, {}); e = [m for m in cs if m["id"] in R]
            if not e: cells.append("n/a"); continue
            ok = sum(1 for m in e if score_case(m, R[m["id"]])["ok"])
            cells.append("%d/%d" % (ok, len(e)))
        o.append("| %s (%d) | %s |" % (label, len(cs), " | ".join(cells)))
    return "\n".join(o)


def latency_rows(timings, meta):
    out = {}
    for t, rows in timings.items():
        vals = [us / 1000.0 for rep, cid, us, rc in rows]
        out[t] = stats(vals)
    return out


def warm_stats(meta):
    w = meta.get("warm", {}) or {}
    res = {}
    kd = w.get("kosit_daemon")
    if kd:
        vals = [us / 1000.0 for rd, cid, us, st in kd if rd >= 2]
        res["kosit_daemon"] = stats(vals)
    wb = w.get("wsv_batch")
    if wb:
        vals = [ms for rd, cid, ms, idx in wb if cid != "__wall__" and ms is not None and idx > 0]
        res["wsv_batch"] = stats(vals)
        walls = [(ms, idx) for rd, cid, ms, idx in wb if cid == "__wall__"]
        res["wsv_batch_wall_per_file"] = stats([ms / max(1, n) for ms, n in walls])
    api = w.get("api")
    if api:
        ok = [r for r in api if r["status"] == 200]
        res["api_wall"] = stats([r["wall_ms"] for r in ok]); res["api_server"] = stats([r["server_ms"] for r in ok if r["server_ms"] is not None])
        res["api_n_not_run"] = None
    return res


def quality(tools, cases, results):
    """Properties of the messages a user gets for the rule that is actually broken (expected rule ids), invalid non-format cases."""
    out = {}
    for t in tools:
        R = results.get(t, {}); n = 0; c = Counter()
        for m in cases:
            if m["id"] not in R or m["expected_valid"] or not m["expected_rules"] or m.get("verdict_only") or m["group"] == "synthetic-format": continue
            exp = set(m["expected_rules"])
            for e in R[m["id"]]["errors"]:
                if e["rule_id"] in exp:
                    n += 1
                    if e["rule_id"]: c["rule_id"] += 1
                    if len(e["text"]) >= 20: c["text"] += 1
                    if e["location"] or e["line"]: c["location"] += 1
                    if e["line"]: c["line"] += 1
                    if e["bt"]: c["bt"] += 1
                    if e["fix"]: c["fix"] += 1
                    if e["text"] and not GERMAN.search(e["text"]): c["english"] += 1
        out[t] = (n, c)
    return out


def md_quality(q, tools):
    props = [("rule_id", "official rule id"), ("text", "message text (>= 20 chars)"), ("location", "location (XPath or line)"), ("line", "line number in the source file"),
             ("bt", "business term / group reference (BT-x, BG-x)"), ("fix", "explicit fix hint"), ("english", "message in English")]
    o = ["| Property of the message for the broken rule | " + " | ".join("%s (n=%d)" % (SHORT[t], q[t][0]) for t in tools) + " |", "|---|" + "---:|" * len(tools)]
    for k, label in props:
        o.append("| %s | %s |" % (label, " | ".join(pct(q[t][1][k], q[t][0]) for t in tools)))
    return "\n".join(o)


def per_case_csv(tools, cases, results):
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["id", "group", "syntax", "profile", "expected_valid", "expected_rules"] + sum([[t + "_verdict", t + "_ok", t + "_rules", t + "_extra"] for t in tools], []))
    for m in cases:
        row = [m["id"], m["group"], m["syntax"], m["profile"], m["expected_valid"], " ".join(m["expected_rules"])]
        for t in tools:
            r = results.get(t, {}).get(m["id"])
            if r is None: row += ["", "", "", ""]; continue
            s = score_case(m, r)
            row += [r["verdict"], s["ok"], " ".join(sorted(reported_ids(r))), " ".join(s["extras"])]
        w.writerow(row)
    return buf.getvalue()


def build(cases, results, timings, meta, subset):
    tools = [t for t in ("kosit", "mustang", "wsv", "api") if t in results and results[t]]
    local = [t for t in tools if t != "api"]
    env = meta["env"]
    o = []
    A = o.append
    if env.get("wsv_prerelease"):
        TOOL_LABEL["wsv"] = "W System free validator image PRE-RELEASE build (%s)" % env["wsv_prerelease"]
        SHORT["wsv"] = "W System image (pre-release)"
    A("# Benchmark report\n")
    if env.get("wsv_prerelease"):
        A("> **PRE-RELEASE BUILD, not the released image.** Only the W System image was run, with a locally built, unreleased image (%s). Numbers for the released image are in the run1 folder. Latencies are from a different, loaded session: do not compare them across runs.\n" % env["wsv_prerelease"])
    A("Run: %s (local time), repo commit `%s`, %d repetition(s) per file for CLI latency.\n" % (env["date_local"], env.get("git_commit", ""), meta["reps"]))
    A("## Environment\n")
    A("- CPU: %s, %s logical cores, %s GB RAM; kernel/host: %s" % (env.get("cpu_model"), env.get("nproc"), env.get("mem_gb"), env.get("host")))
    A("- Docker %s; Java in the KoSIT and Mustang images: %s" % (env.get("docker"), "; ".join(env.get("java", []))))
    A("- Load average (1/5/15 min) at start: %s, at end: %s. The machine is not isolated, so absolute latencies are indicative; compare tools within this run." % (" ".join(env.get("loadavg_start", [])), " ".join(env.get("loadavg_end", []))))
    for t in tools:
        A("- %s" % TOOL_LABEL[t])
    A("- Image ids: %s\n" % json.dumps(env.get("images", {})))
    A("## Corpus\n")
    cnt = Counter(m["group"] for m in cases)
    A("%d files: %s.\n" % (len(cases), ", ".join("%s %d" % (g, n) for g, n in sorted(cnt.items()))))
    A("## Headline accuracy (local tools, full corpus)\n")
    A(md_acc(accuracy_table(local, cases, results)) + "\n")
    if "api" in tools:
        ids = set(results["api"].keys())
        A("### Same table on the %d files that the API free tier could run (daily anonymous quota)\n" % len(ids))
        A(md_acc(accuracy_table(tools, cases, results, only_ids=ids)) + "\n")
    groups = [("official-kosit", "KoSIT test suite (valid)"), ("official-cen", "CEN EN 16931 examples (valid)"), ("official-mustang", "Mustang test files"),
              ("synthetic-valid", "Synthetic valid"), ("synthetic-warning", "Synthetic valid-by-policy, warning expected"), ("synthetic-invalid", "Synthetic invalid (expected rule ids)"), ("synthetic-format", "Format / schema failures"), ("synthetic-pdf", "ZUGFeRD / Factur-X PDFs")]
    A("## Correct results by corpus group\n")
    A(group_table(tools, cases, results, groups) + "\n")
    A("## Latency\n")
    lat = latency_rows(timings, meta); warm = warm_stats(meta)
    A("**Cold: one process per file, measured inside the container (JVM / Python start-up included, container start excluded).**\n")
    A("| Tool | n | median ms | p95 ms | mean ms |"); A("|---|---:|---:|---:|---:|")
    for t in local:
        s = lat.get(t)
        if s: A("| %s | %d | %s | %s | %s |" % (SHORT[t], s["n"], fmt_ms(s["median"]), fmt_ms(s["p95"]), fmt_ms(s["mean"])))
    A("\n**Warm: long-running process or batch, start-up excluded.**\n")
    A("| Mode | n | median ms | p95 ms | mean ms | how measured |"); A("|---|---:|---:|---:|---:|---|")
    def wrow(label, key, how):
        s = warm.get(key)
        if s: A("| %s | %d | %s | %s | %s | %s |" % (label, s["n"], fmt_ms(s["median"]), fmt_ms(s["p95"]), fmt_ms(s["mean"]), how))
    wrow("KoSIT daemon (HTTP, localhost)", "kosit_daemon", "client wall time per POST, passes 2-3 (pass 1 is warm-up)")
    wrow("W System image, one process for the whole corpus", "wsv_batch", "per-file `ms` reported by the tool (first file of each pass excluded)")
    wrow("W System image, same, wall time per file", "wsv_batch_wall_per_file", "total container wall time / files (includes container start)")
    wrow("W System API free tier (from this machine)", "api_wall", "client wall time per request incl. network; one request per file (quota)")
    wrow("W System API free tier, server-side", "api_server", "`Server-Timing: app;dur` header")
    A("\nMustang has no daemon or batch mode in its CLI, so it only appears in the cold table.\n")
    A("## Message quality (rule that is actually broken)\n")
    A(md_quality(quality(tools, cases, results), tools) + "\n")
    A("## Where each tool fails\n")
    for t in tools:
        sc = {m["id"]: score_case(m, results[t][m["id"]]) for m in cases if m["id"] in results[t]}
        bad = [(m, sc[m["id"]]) for m in cases if m["id"] in sc and not sc[m["id"]]["ok"]]
        A("**%s** — %d not correct:\n" % (SHORT[t], len(bad)))
        for m, s in bad:
            A("- `%s` expected %s %s; got %s %s%s" % (m["id"], "valid" if m["expected_valid"] else "invalid", ",".join(m["expected_rules"]), s["verdict"],
                                                   ",".join(sorted(reported_ids(results[t][m["id"]]))) or "(no rule id)", (" — missing %s" % ",".join(s["missing"])) if s["missing"] else ""))
        A("")
    return "\n".join(o) + "\n"
