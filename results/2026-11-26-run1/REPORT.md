# Benchmark report

Run: 2026-11-26T07:23:26.929903+01:00 (local time), repo commit `6a0f481`, 3 repetition(s) per file for CLI latency.

## Environment

- CPU: Intel(R) Xeon(R) Processor, 8 logical cores, 15.6 GB RAM; kernel/host: Linux-6.12.113+-x86_64-with-glibc2.41
- Docker 26.1.5+dfsg1; Java in the KoSIT and Mustang images: openjdk version "21.0.13.1" 2026-11-17 LTS
- Load average (1/5/15 min) at start: 1.86 3.16 4.68, at end: 4.50 3.64 4.73. The machine is not isolated, so absolute latencies are indicative; compare tools within this run.
- KoSIT validator 1.6.3 (+XRechnung config 2026-08-31)
- Mustang CLI 2.26.0
- W System free validator image 0.1.0-beta.2
- W System API free tier (anonymous)
- Image ids: {"kosit": "sha256:a81b232777fdfd4b5bcab57c8a20552d36e0f129c3dce436ce862c391196db9a|[]", "mustang": "sha256:22bf8493601a0ae75e7caf53407b765829a50321cde8a0a89c986ffb466a9398|[]", "wsv": "sha256:d6b89c4d5e07f20ee2b6424d420c18ebd954ede64449f29c3aee2113267c6047|[\"ghcr.io/wsystemdev/einvoice-validator@sha256:515402cc3d8673f2bd1177953bdee2b1a9b0dc48abbcda0bc94d8be6909532b9\"]"}

## Corpus

279 files: official-cen 27, official-kosit 86, official-mustang 3, synthetic-format 11, synthetic-invalid 100, synthetic-pdf 12, synthetic-valid 36, synthetic-warning 4.

## Headline accuracy (local tools, full corpus)

| Tool | Files | Correct (verdict + expected rule ids) | False positives (valid file rejected) | False negatives (invalid file accepted) | Expected rule id found | Exact (no unexpected extra rule ids) | No result / crash |
|---|---:|---:|---:|---:|---:|---:|---:|
| KoSIT | 278 | **100.0%** (278/278) | 0.0% (0/158) | 0.0% (0/120) | 100.0% (113/113) | 92.8% (258/278) | 0 |
| Mustang | 279 | **95.0%** (265/279) | 5.7% (9/158) | 0.0% (0/121) | 95.6% (108/113) | 84.2% (235/279) | 0 |
| W System image | 279 | **98.6%** (275/279) | 2.5% (4/158) | 0.0% (0/121) | 100.0% (113/113) | 91.8% (256/279) | 0 |

### Same table on the 15 files that the API free tier could run (daily anonymous quota)

| Tool | Files | Correct (verdict + expected rule ids) | False positives (valid file rejected) | False negatives (invalid file accepted) | Expected rule id found | Exact (no unexpected extra rule ids) | No result / crash |
|---|---:|---:|---:|---:|---:|---:|---:|
| KoSIT | 15 | **100.0%** (15/15) | 0.0% (0/5) | 0.0% (0/10) | 100.0% (9/9) | 93.3% (14/15) | 0 |
| Mustang | 15 | **100.0%** (15/15) | 0.0% (0/5) | 0.0% (0/10) | 100.0% (9/9) | 80.0% (12/15) | 0 |
| W System image | 15 | **100.0%** (15/15) | 0.0% (0/5) | 0.0% (0/10) | 100.0% (9/9) | 93.3% (14/15) | 0 |
| W System API | 15 | **100.0%** (15/15) | 0.0% (0/5) | 0.0% (0/10) | 100.0% (9/9) | 93.3% (14/15) | 0 |

## Correct results by corpus group

| Group (files) | KoSIT | Mustang | W System image | W System API |
|---|---:|---:|---:|---:|
| KoSIT test suite (valid) (86) | 86/86 | 82/86 | 84/86 | 2/2 |
| CEN EN 16931 examples (valid) (27) | 27/27 | 24/27 | 27/27 | 1/1 |
| Mustang test files (3) | 3/3 | 3/3 | 3/3 | 1/1 |
| Synthetic valid (36) | 36/36 | 36/36 | 36/36 | 2/2 |
| Synthetic valid-by-policy, warning expected (4) | 4/4 | 2/4 | 2/4 | n/a |
| Synthetic invalid (expected rule ids) (100) | 100/100 | 95/100 | 100/100 | 6/6 |
| Format / schema failures (11) | 11/11 | 11/11 | 11/11 | 2/2 |
| ZUGFeRD / Factur-X PDFs (12) | 11/11 | 12/12 | 12/12 | 1/1 |

## Latency

**Cold: one process per file, measured inside the container (JVM / Python start-up included, container start excluded).**

| Tool | n | median ms | p95 ms | mean ms |
|---|---:|---:|---:|---:|
| KoSIT | 834 | 3740 | 5148 | 3951 |
| Mustang | 837 | 1504 | 1818 | 1516 |
| W System image | 837 | 687 | 808 | 687 |

**Warm: long-running process or batch, start-up excluded.**

| Mode | n | median ms | p95 ms | mean ms | how measured |
|---|---:|---:|---:|---:|---|
| KoSIT daemon (HTTP, localhost) | 556 | 6.3 | 18.5 | 8.4 | client wall time per POST, passes 2-3 (pass 1 is warm-up) |
| W System image, one process for the whole corpus | 816 | 4.0 | 20.0 | 8.4 | per-file `ms` reported by the tool (first file of each pass excluded) |
| W System image, same, wall time per file | 3 | 12.2 | 13.5 | 12.4 | total container wall time / files (includes container start) |
| W System API free tier (from this machine) | 14 | 214 | 656 | 346 | client wall time per request incl. network; one request per file (quota) |
| W System API free tier, server-side | 14 | 42.5 | 307 | 178 | `Server-Timing: app;dur` header |

Mustang has no daemon or batch mode in its CLI, so it only appears in the cold table.

## Message quality (rule that is actually broken)

| Property of the message for the broken rule | KoSIT (n=120) | Mustang (n=115) | W System image (n=120) | W System API (n=12) |
|---|---:|---:|---:|---:|
| official rule id | 100.0% | 100.0% | 100.0% | 100.0% |
| message text (>= 20 chars) | 100.0% | 100.0% | 100.0% | 100.0% |
| location (XPath or line) | 91.7% | 91.3% | 100.0% | 100.0% |
| line number in the source file | 0.0% | 0.0% | 86.7% | 0.0% |
| business term / group reference (BT-x, BG-x) | 82.5% | 86.1% | 90.8% | 100.0% |
| explicit fix hint | 0.0% | 0.0% | 100.0% | 100.0% |
| message in English | 73.3% | 72.2% | 73.3% | 58.3% |

## Where each tool fails

**KoSIT** — 0 not correct:


**Mustang** — 14 not correct:

- `cen-cii-CII_example5` expected valid ; got invalid (no rule id)
- `cen-cii-XRechnung-O` expected valid ; got invalid FX-SCH-A-000589,FX-SCH-A-000616
- `cen-cii-huf_example_cii` expected valid ; got invalid (no rule id)
- `kosit-extension-04.05a-INVOICE_uncefact` expected valid ; got invalid BR-CL-10,BR-CL-21
- `kosit-extension-05.01a-INVOICE_ubl` expected valid ; got invalid BR-CO-16
- `kosit-technical-cases-cvd-02.01a-cvd_INVOICE_ubl` expected valid ; got invalid BR-CL-13
- `kosit-technical-cases-cvd-02.01a-cvd_INVOICE_uncefact` expected valid ; got invalid BR-CL-13
- `invalid-BR-CL-01-cii` expected invalid BR-CL-01; got invalid FX-SCH-A-000555 — missing BR-CL-01
- `invalid-BR-CL-04-cii` expected invalid BR-CL-04; got invalid FX-SCH-A-000595,FX-SCH-A-000606 — missing BR-CL-04
- `invalid-BR-CL-14-cii` expected invalid BR-CL-14; got invalid FX-SCH-A-000580 — missing BR-CL-14
- `invalid-BR-CL-16-cii` expected invalid BR-CL-16; got invalid FX-SCH-A-000609 — missing BR-CL-16
- `invalid-BR-CL-23-cii` expected invalid BR-CL-23; got invalid FX-SCH-A-000613 — missing BR-CL-23
- `warning-WARN-BR-CL-23-xrechnung-cii` expected valid ; got invalid BR-CL-23
- `warning-WARN-BR-CL-23-xrechnung-ubl` expected valid ; got invalid BR-CL-23

**W System image** — 4 not correct:

- `kosit-technical-cases-cvd-02.01a-cvd_INVOICE_ubl` expected valid ; got invalid BR-CL-13
- `kosit-technical-cases-cvd-02.01a-cvd_INVOICE_uncefact` expected valid ; got invalid BR-CL-13
- `warning-WARN-BR-CL-23-xrechnung-cii` expected valid ; got invalid BR-CL-23
- `warning-WARN-BR-CL-23-xrechnung-ubl` expected valid ; got invalid BR-CL-23

**W System API** — 0 not correct:


