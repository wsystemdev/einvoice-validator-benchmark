# Run 2 (pre-release build): W System image only

Not a published result. Only the W System free image was run, built locally from branch `engine-customlevel-prerelease`
(wsv 0.1.1.dev1, same rule pack 2026.11.1), which applies the KoSIT standard-XRechnung and CVD scenario severity levels
(customLevel). The released image 0.1.0 (run 1, `../2026-11-26-run1/`) rejects 4 files that KoSIT accepts; this build does not.
Run 1 stays the reference until the fix is released; the README headline is to be replaced with the released image's numbers
on the release date (see `docs/RELEASE_CHECKLIST.md`). Latency is from a loaded, shared machine in a different session than
run 1: compare latencies only within one run.

Reproduce: build the image from the engine-customlevel-prerelease branch, then
`DOCKER="sudo docker" WSV_IMAGE=<local image tag> python3 harness/bench.py --tools wsv --reps 3 --out results/<dir>`.
