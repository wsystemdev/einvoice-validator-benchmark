#!/usr/bin/env python3
"""Reproducible e-invoice validator benchmark harness (stdlib only; needs docker + curl + python3).

  python3 harness/bench.py            # full run, 3 repetitions, writes results/<run>/
  python3 harness/bench.py --reps 1 --tools kosit,wsv --limit 20    # quick smoke run
  python3 harness/bench.py --reparse results/<run>                  # re-parse raw outputs and rebuild the report
Set DOCKER="sudo docker" if your user cannot talk to the Docker socket.
"""
import argparse, datetime, http.client, json, os, platform, shlex, shutil, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "harness"))
import parsers, report  # noqa: E402

DOCKER = shlex.split(os.environ.get("DOCKER", "docker"))
WSV_IMAGE_PINNED = "ghcr.io/wsystemdev/einvoice-validator@sha256:515402cc3d8673f2bd1177953bdee2b1a9b0dc48abbcda0bc94d8be6909532b9"  # = :0.1.0-beta.2
WSV_IMAGE = os.environ.get("WSV_IMAGE", WSV_IMAGE_PINNED)  # override to benchmark another build (e.g. a locally built pre-release image); not pulled
IMAGES = {"kosit": "einvoice-bench/kosit:local", "mustang": "einvoice-bench/mustang:local", "wsv": WSV_IMAGE}
API_URL = "https://api.wsystem.dev/einvoice/validate"
DAEMON_PORT = 18080


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def docker(*a, **kw):
    kw.setdefault("timeout", 3600)   # no run may hang the harness
    return sh(DOCKER + list(a), **kw)


def load_manifest():
    return json.loads((ROOT / "corpus" / "manifest.json").read_text())


def input_for(tool, m):
    """Path (relative to corpus/) a tool is fed. XML-only tools get the XML extracted from a ZUGFeRD/Factur-X PDF."""
    if m["format"] == "pdf" and tool == "kosit":
        return m.get("xml_for_xml_only_tools")
    return m["path"]


def env_info(images):
    info = dict(date_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"), date_local=datetime.datetime.now().astimezone().isoformat(),
                host=platform.platform(), python=platform.python_version(), nproc=os.cpu_count())
    try:
        info["cpu_model"] = [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")][0]
        info["mem_gb"] = round(int([l.split()[1] for l in open("/proc/meminfo") if l.startswith("MemTotal")][0]) / 1048576, 1)
        info["loadavg_start"] = open("/proc/loadavg").read().split()[:3]
    except Exception:
        pass
    info["docker"] = docker("version", "--format", "{{.Server.Version}}").stdout.strip()
    info["git_commit"] = sh(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"]).stdout.strip()
    info["images"] = {}
    for k, img in images.items():
        r = docker("image", "inspect", img, "--format", "{{.Id}}|{{json .RepoDigests}}")
        info["images"][k] = r.stdout.strip()
    jv = docker("run", "--rm", "--entrypoint", "java", IMAGES["kosit"], "-version")
    info["java"] = (jv.stderr or jv.stdout).splitlines()[0:1]
    info["kosit_validator"] = "1.6.3 (standalone jar) + XRechnung configuration 3.0.2 release 2026-08-31"
    info["mustang"] = "Mustang-CLI 2.26.0"
    info["wsv"] = docker("run", "--rm", WSV_IMAGE, "version").stdout.strip()
    if WSV_IMAGE != WSV_IMAGE_PINNED:
        info["wsv_prerelease"] = info["wsv"]
    return info


def prepare_images(tools):
    if {"kosit", "mustang"} & set(tools):
        subprocess.check_call([str(ROOT / "harness" / "fetch.sh")])
    if "kosit" in tools:
        subprocess.check_call(DOCKER + ["build", "-q", "-t", IMAGES["kosit"], "-f", "harness/docker/Dockerfile.kosit", "."], cwd=ROOT)
    if "mustang" in tools:
        subprocess.check_call(DOCKER + ["build", "-q", "-t", IMAGES["mustang"], "-f", "harness/docker/Dockerfile.mustang", "."], cwd=ROOT)
    if "wsv" in tools:
        if WSV_IMAGE == WSV_IMAGE_PINNED:
            subprocess.check_call(DOCKER + ["pull", "-q", WSV_IMAGE])


def run_cli(tool, cases, reps, outdir):
    out = outdir / "raw" / tool
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); os.chmod(out, 0o777)
    work = outdir / "work" / tool; work.mkdir(parents=True, exist_ok=True)
    with open(work / "list.tsv", "w") as f:
        for m in cases:
            f.write("%s\t/corpus/%s\n" % (m["id"], input_for(tool, m)))
    entry = ["--entrypoint", "/bin/sh"]
    name = "bench_%s_%d" % (tool, os.getpid())
    cmd = DOCKER + ["run", "--rm", "--network", "none", "--name", name] + entry + [
        "-v", "%s:/corpus:ro" % (ROOT / "corpus"), "-v", "%s:/work:ro" % work, "-v", "%s:/out" % out,
        "-v", "%s:/adapters:ro" % (ROOT / "harness" / "adapters"), IMAGES[tool], "/adapters/run_cli.sh", tool, str(reps)]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0: print("  !! %s runner exit %s: %s" % (tool, r.returncode, r.stderr[-300:]))
    print("  %s: %d files x %d reps in %.0fs" % (tool, len(cases), reps, time.time() - t0))


def run_kosit_daemon(cases, outdir, rounds=3):
    """Warm path: KoSIT's own daemon mode (HTTP), 'rounds' passes, first pass is warm-up."""
    name = "bench_kosit_daemon_%d" % os.getpid()
    docker("rm", "-f", name)
    r = docker("run", "-d", "--rm", "--network", "host", "--name", name, "-v", "%s:/corpus:ro" % (ROOT / "corpus"), IMAGES["kosit"],
               "sh", "-c", "cd /opt/config && exec java -jar /opt/validator.jar -D -G -H 127.0.0.1 -P %d -s scenarios.xml -r /opt/config" % DAEMON_PORT)
    if r.returncode != 0:
        print("  !! daemon start failed", r.stderr[-200:]); return None
    try:
        for _ in range(60):
            try:
                c = http.client.HTTPConnection("127.0.0.1", DAEMON_PORT, timeout=2); c.request("GET", "/server/health"); c.getresponse().read(); break
            except Exception:
                time.sleep(1)
        rows = []
        for rd in range(1, rounds + 1):
            for m in cases:
                data = (ROOT / "corpus" / input_for("kosit", m)).read_bytes()
                c = http.client.HTTPConnection("127.0.0.1", DAEMON_PORT, timeout=120)
                t = time.perf_counter()
                c.request("POST", "/", body=data, headers={"Content-Type": "application/xml"})
                resp = c.getresponse(); body = resp.read()
                us = int((time.perf_counter() - t) * 1e6)
                if rd == 1:
                    p = outdir / "raw" / "kosit_daemon"; p.mkdir(parents=True, exist_ok=True)
                    (p / (m["id"] + ".report.xml")).write_bytes(body); (p / (m["id"] + ".status")).write_text(str(resp.status))
                rows.append((rd, m["id"], us, resp.status))
        return rows
    finally:
        docker("rm", "-f", name)


def run_wsv_batch(cases, outdir, rounds=3):
    """Warm path for the free image: one process validates the whole corpus; the tool reports ms per file."""
    out = outdir / "raw" / "wsv_batch"; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); os.chmod(out, 0o777)
    paths = ["/corpus/" + input_for("wsv", m) for m in cases]
    rows = []
    for rd in range(1, rounds + 1):
        t = time.time()
        r = docker("run", "--rm", "--network", "none", "-v", "%s:/corpus:ro" % (ROOT / "corpus"), "-v", "%s:/out" % out, WSV_IMAGE,
                   "validate", "--format", "json", "--json-out", "/out/batch%d.json" % rd, *paths)
        wall = time.time() - t
        try:
            j = json.loads((out / ("batch%d.json" % rd)).read_text())
        except Exception as e:
            print("  !! wsv batch parse", e); continue
        by_path = {}
        for f in j["files"]:
            by_path[f.get("path") or f.get("file") or ""] = f
        files = j["files"]
        for i, (m, f) in enumerate(zip(cases, files)):
            rows.append((rd, m["id"], f.get("ms"), i))
        rows.append((rd, "__wall__", int(wall * 1000), len(cases)))
    return rows


def run_api(cases, outdir, subset_ids):
    """Anonymous free tier only (no key, no payment). Stops when the daily quota is used up."""
    rows = []; raw = outdir / "raw" / "api"; raw.mkdir(parents=True, exist_ok=True)
    remaining = None
    for m in cases:
        if m["id"] not in subset_ids: continue
        data = (ROOT / "corpus" / m["path"]).read_bytes()
        ct = "application/pdf" if m["format"] == "pdf" else "application/xml"
        req = urllib.request.Request(API_URL, data=data, method="POST", headers={"Content-Type": ct, "User-Agent": "einvoice-validator-benchmark/1"})
        t = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = resp.read(); status = resp.status; hdr = dict(resp.headers)
        except urllib.error.HTTPError as e:
            body = e.read(); status = e.code; hdr = dict(e.headers)
        ms = (time.perf_counter() - t) * 1000
        (raw / (m["id"] + ".json")).write_bytes(body)
        remaining = hdr.get("x-free-remaining", remaining)
        rows.append(dict(id=m["id"], status=status, wall_ms=round(ms, 1), server_ms=_server_ms(hdr), free_remaining=hdr.get("x-free-remaining")))
        if status in (402, 429):
            print("  api: free quota used up (HTTP %s); remaining cases not run" % status); break
        time.sleep(0.5)
    return rows


def _server_ms(h):
    st = h.get("server-timing", "")
    for part in st.split(","):
        if "dur=" in part:
            try: return float(part.split("dur=")[1].split(";")[0])
            except Exception: pass
    return None


def parse_all(outdir, cases, tools):
    res = {}
    rcs = {}
    for t in tools:
        for rep, cid, us, rc in read_timings(outdir, t) if t != "api" else []:
            if rep == 1: rcs[(t, cid)] = rc
    for tool in tools:
        if tool == "api":
            res["api"] = {}
            try: api_status = {r["id"]: r["status"] for r in json.loads((outdir / "meta.json").read_text()).get("warm", {}).get("api", [])}
            except Exception: api_status = {}
            for m in cases:
                p = outdir / "raw" / "api" / (m["id"] + ".json")
                if not p.exists(): continue
                try:
                    j = json.loads(p.read_text())
                    if api_status.get(m["id"]) in (400, 415, 422) and "error" in j:
                        # the API rejects input it cannot treat as an invoice with an HTTP 4xx error: a rejection, not a crash
                        r = dict(verdict="invalid", errors=[parsers._msg("", j.get("message", ""))], warnings=[], note="HTTP %s %s" % (api_status[m["id"]], j.get("error")))
                    else:
                        r = parsers.parse_wsys_obj(j)
                except Exception as e:
                    r = dict(verdict="crash", errors=[], warnings=[], note=str(e)[:100])
                res["api"][m["id"]] = r
            continue
        res[tool] = {}
        for m in cases:
            if input_for(tool, m) is None: continue
            base = outdir / "raw" / tool / m["id"]
            if not Path(str(base) + ".out").exists(): continue
            rc = rcs.get((tool, m['id']))
            if rc == 124:
                res[tool][m["id"]] = dict(verdict="crash", errors=[], warnings=[], note="timeout"); continue
            res[tool][m["id"]] = parsers.PARSERS[tool](str(base) + ".report.xml", str(base) + ".out", rc)
    return res


def read_timings(outdir, tool):
    rows = []
    p = outdir / "raw" / tool / "timings.tsv"
    if p.exists():
        for line in p.read_text().splitlines():
            rep, cid, us, rc = line.split("\t"); rows.append((int(rep), cid, int(us), int(rc)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--tools", default="kosit,mustang,wsv,api")
    ap.add_argument("--limit", type=int, default=0, help="only the first N cases (smoke test)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--reparse", default=None)
    ap.add_argument("--no-warm", action="store_true", help="skip the warm-path latency modes")
    a = ap.parse_args()
    cases = load_manifest()
    tools = [t for t in a.tools.split(",") if t]
    if a.limit:
        cases = cases[:: max(1, len(cases) // a.limit)][: a.limit]
    subset = set((ROOT / "harness" / "api_subset.txt").read_text().split())

    if a.reparse:
        outdir = Path(a.reparse); meta = json.loads((outdir / "meta.json").read_text())
        cases = [m for m in load_manifest() if m["id"] in set(meta["case_ids"])]
        tools = meta["tools"]
    else:
        outdir = Path(a.out) if a.out else ROOT / "results" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        outdir.mkdir(parents=True, exist_ok=True)
        print("preparing images ...")
        prepare_images([t for t in tools if t != "api"])
        meta = dict(env=env_info({k: v for k, v in IMAGES.items() if k in tools}), reps=a.reps, tools=tools, case_ids=[m["id"] for m in cases], api_subset=sorted(subset))
        for tool in [t for t in tools if t != "api"]:
            elig = [m for m in cases if input_for(tool, m)]
            print("running %s (%d cases) ..." % (tool, len(elig)))
            run_cli(tool, elig, a.reps, outdir)
        warm = {}
        if not a.no_warm:
            if "kosit" in tools:
                print("kosit daemon (warm) ...")
                warm["kosit_daemon"] = run_kosit_daemon([m for m in cases if input_for("kosit", m)], outdir)
            if "wsv" in tools:
                print("wsv single-process batch (warm) ...")
                warm["wsv_batch"] = run_wsv_batch([m for m in cases if input_for("wsv", m)], outdir)
        if "api" in tools:
            print("api free tier (anonymous, subset) ...")
            warm["api"] = run_api(cases, outdir, subset)
        meta["warm"] = warm
        try: meta["env"]["loadavg_end"] = open("/proc/loadavg").read().split()[:3]
        except Exception: pass
        (outdir / "meta.json").write_text(json.dumps(meta, indent=1))
    results = parse_all(outdir, cases, tools)
    timings = {t: read_timings(outdir, t) for t in tools if t != "api"}
    (outdir / "results.json").write_text(json.dumps(results, indent=1))
    md = report.build(cases, results, timings, meta, subset)
    (outdir / "REPORT.md").write_text(md)
    (outdir / "cases.csv").write_text(report.per_case_csv([t for t in ("kosit", "mustang", "wsv", "api") if t in results], cases, results))
    print("wrote", outdir / "REPORT.md")


if __name__ == "__main__":
    main()
