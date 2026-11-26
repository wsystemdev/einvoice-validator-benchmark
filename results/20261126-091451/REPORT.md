# Benchmark report

Run: 2026-11-26T09:14:52.574322+01:00 (local time), repo commit `f8321b4`, 1 repetition(s) per file for CLI latency.

## Environment

- CPU: Intel(R) Xeon(R) Processor, 8 logical cores, 15.6 GB RAM; kernel/host: Linux-6.12.113+-x86_64-with-glibc2.41
- Docker 26.1.5+dfsg1; Java in the KoSIT and Mustang images: openjdk version "21.0.13.1" 2026-11-17 LTS
- Load average (1/5/15 min) at start: 2.90 2.05 2.17, at end: 6.90 4.48 3.10. The machine is not isolated, so absolute latencies are indicative; compare tools within this run.
- KoSIT validator 1.6.3 (+XRechnung config 2026-08-31)
- Mustang CLI 2.26.0
- W System free validator image 0.1.0-beta.2
- Image ids: {"kosit": "sha256:a89ca4d1af048bd012678e9274cb63fd198f291c544ebe3cd3d59b1ed307d8ae|[]", "mustang": "sha256:a92f24269090028feb0b9457f9234673421892c95ef4533bf14652724c080003|[]", "wsv": "sha256:d6b89c4d5e07f20ee2b6424d420c18ebd954ede64449f29c3aee2113267c6047|[\"ghcr.io/wsystemdev/einvoice-validator@sha256:515402cc3d8673f2bd1177953bdee2b1a9b0dc48abbcda0bc94d8be6909532b9\"]"}

## Corpus

30 files: official-cen 3, official-kosit 10, synthetic-format 2, synthetic-invalid 11, synthetic-pdf 1, synthetic-valid 3.

## Headline accuracy (local tools, full corpus)

| Tool | Files | Correct (verdict + expected rule ids) | False positives (valid file rejected) | False negatives (invalid file accepted) | Expected rule id found | Exact (no unexpected extra rule ids) | No result / crash |
|---|---:|---:|---:|---:|---:|---:|---:|
| KoSIT | 29 | **100.0%** (29/29) | 0.0% (0/16) | 0.0% (0/13) | 100.0% (12/12) | 96.6% (28/29) | 0 |
| Mustang | 30 | **96.7%** (29/30) | 0.0% (0/16) | 0.0% (0/14) | 91.7% (11/12) | 86.7% (26/30) | 0 |
| W System image | 30 | **100.0%** (30/30) | 0.0% (0/16) | 0.0% (0/14) | 100.0% (12/12) | 96.7% (29/30) | 0 |

## Correct results by corpus group

| Group (files) | KoSIT | Mustang | W System image |
|---|---:|---:|---:|
| KoSIT test suite (valid) (10) | 10/10 | 10/10 | 10/10 |
| CEN EN 16931 examples (valid) (3) | 3/3 | 3/3 | 3/3 |
| Mustang test files (0) | n/a | n/a | n/a |
| Synthetic valid (3) | 3/3 | 3/3 | 3/3 |
| Synthetic valid-by-policy, warning expected (0) | n/a | n/a | n/a |
| Synthetic invalid (expected rule ids) (11) | 11/11 | 10/11 | 11/11 |
| Format / schema failures (2) | 2/2 | 2/2 | 2/2 |
| ZUGFeRD / Factur-X PDFs (1) | n/a | 1/1 | 1/1 |

## Latency

**Cold: one process per file, measured inside the container (JVM / Python start-up included, container start excluded).**

| Tool | n | median ms | p95 ms | mean ms |
|---|---:|---:|---:|---:|
| KoSIT | 29 | 3799 | 4171 | 3789 |
| Mustang | 30 | 1607 | 2039 | 1586 |
| W System image | 30 | 704 | 902 | 711 |

**Warm: long-running process or batch, start-up excluded.**

| Mode | n | median ms | p95 ms | mean ms | how measured |
|---|---:|---:|---:|---:|---|

Mustang has no daemon or batch mode in its CLI, so it only appears in the cold table.

## Message quality (rule that is actually broken)

| Property of the message for the broken rule | KoSIT (n=14) | Mustang (n=13) | W System image (n=14) |
|---|---:|---:|---:|
| official rule id | 100.0% | 100.0% | 100.0% |
| message text (>= 20 chars) | 100.0% | 100.0% | 100.0% |
| location (XPath or line) | 100.0% | 100.0% | 100.0% |
| line number in the source file | 0.0% | 0.0% | 100.0% |
| business term / group reference (BT-x, BG-x) | 92.9% | 100.0% | 100.0% |
| explicit fix hint | 0.0% | 0.0% | 100.0% |
| message in English | 50.0% | 46.2% | 50.0% |

## Where each tool fails

**KoSIT** — 0 not correct:


**Mustang** — 1 not correct:

- `invalid-BR-CL-23-cii` expected invalid BR-CL-23; got invalid FX-SCH-A-000613 — missing BR-CL-23

**W System image** — 0 not correct:


