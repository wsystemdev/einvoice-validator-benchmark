# One command: `make bench`  (needs docker, curl, python3; set DOCKER="sudo docker" if needed)
.PHONY: bench quick corpus verify clean
bench:
	python3 harness/bench.py

quick:
	python3 harness/bench.py --reps 1 --limit 30 --no-warm --tools kosit,mustang,wsv

verify:          ## check corpus files against the SHA-256 values in corpus/manifest.json
	python3 tools/verify_corpus.py

corpus:          ## rebuild the corpus from pinned upstream sources (needs lxml, poppler-utils, docker)
	sh tools/fetch_upstream.sh
	python3 tools/build_corpus.py --upstream vendor/upstream --kosit-config vendor/kosit-config
