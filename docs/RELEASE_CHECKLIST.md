# Before the repository goes public

1. QA review of corpus, labels (`LABEL_REVIEW.md`) and wording.
2. Re-run `make bench` against the released W System image (set the image digest in `harness/bench.py`, `WSV_IMAGE_PINNED`) and the live API; add `results/<date>-run3/`.
3. Replace the headline tables and the "Where W System loses" section of `README.md` with the run 3 numbers (the pre-release run 2 shows the fix; it must not be presented as released behaviour).
4. `make verify`, then flip the repository to public.
