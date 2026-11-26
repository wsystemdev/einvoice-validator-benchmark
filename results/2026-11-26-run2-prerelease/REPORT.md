# Benchmark report

> **PRE-RELEASE BUILD, not the released image.** Only the W System image was run, with a locally built, unreleased image (wsv 0.1.1.dev1, rule pack 2026.11.1; engine = KoSIT standard/CVD severity levels, W System branch engine-customlevel-prerelease 4de9d37). Numbers for the released image are in the run1 folder. Latencies are from a different, loaded session: do not compare them across runs.

Run: 2026-11-26T09:06:42.412433+01:00 (local time), repo commit `f8321b4`, 3 repetition(s) per file for CLI latency.

## Environment

- CPU: Intel(R) Xeon(R) Processor, 8 logical cores, 15.6 GB RAM; kernel/host: Linux-6.12.113+-x86_64-with-glibc2.41
- Docker 26.1.5+dfsg1; Java in the KoSIT and Mustang images: openjdk version "21.0.13.1" 2026-11-17 LTS
- Load average (1/5/15 min) at start: 0.83 1.06 2.21, at end: 6.45 3.57 2.70. The machine is not isolated, so absolute latencies are indicative; compare tools within this run.
- W System free validator image PRE-RELEASE build (wsv 0.1.1.dev1, rule pack 2026.11.1; engine = KoSIT standard/CVD severity levels, W System branch engine-customlevel-prerelease 4de9d37)
- Image ids: {"wsv": "sha256:ef1fa2756aa30a3f597b6e69092e88eb160ac80b19738b005c0cd5b8b4e6cc52|[]"}

## Corpus

279 files: official-cen 27, official-kosit 86, official-mustang 3, synthetic-format 11, synthetic-invalid 100, synthetic-pdf 12, synthetic-valid 36, synthetic-warning 4.

## Headline accuracy (local tools, full corpus)

| Tool | Files | Correct (verdict + expected rule ids) | False positives (valid file rejected) | False negatives (invalid file accepted) | Expected rule id found | Exact (no unexpected extra rule ids) | No result / crash |
|---|---:|---:|---:|---:|---:|---:|---:|
| W System image (pre-release) | 279 | **100.0%** (279/279) | 0.0% (0/158) | 0.0% (0/121) | 100.0% (113/113) | 93.2% (260/279) | 0 |

## Correct results by corpus group

| Group (files) | W System image (pre-release) |
|---|---:|
| KoSIT test suite (valid) (86) | 86/86 |
| CEN EN 16931 examples (valid) (27) | 27/27 |
| Mustang test files (3) | 3/3 |
| Synthetic valid (36) | 36/36 |
| Synthetic valid-by-policy, warning expected (4) | 4/4 |
| Synthetic invalid (expected rule ids) (100) | 100/100 |
| Format / schema failures (11) | 11/11 |
| ZUGFeRD / Factur-X PDFs (12) | 12/12 |

## Latency

**Cold: one process per file, measured inside the container (JVM / Python start-up included, container start excluded).**

| Tool | n | median ms | p95 ms | mean ms |
|---|---:|---:|---:|---:|
| W System image (pre-release) | 837 | 687 | 813 | 688 |

**Warm: long-running process or batch, start-up excluded.**

| Mode | n | median ms | p95 ms | mean ms | how measured |
|---|---:|---:|---:|---:|---|
| W System image, one process for the whole corpus | 816 | 3.0 | 18.0 | 7.5 | per-file `ms` reported by the tool (first file of each pass excluded) |
| W System image, same, wall time per file | 3 | 11.4 | 11.9 | 11.5 | total container wall time / files (includes container start) |

Mustang has no daemon or batch mode in its CLI, so it only appears in the cold table.

## Message quality (rule that is actually broken)

| Property of the message for the broken rule | W System image (pre-release) (n=120) |
|---|---:|
| official rule id | 100.0% |
| message text (>= 20 chars) | 100.0% |
| location (XPath or line) | 100.0% |
| line number in the source file | 86.7% |
| business term / group reference (BT-x, BG-x) | 90.8% |
| explicit fix hint | 100.0% |
| message in English | 73.3% |

## Where each tool fails

**W System image (pre-release)** — 0 not correct:


