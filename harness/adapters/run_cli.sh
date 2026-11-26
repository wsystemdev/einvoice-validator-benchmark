#!/bin/sh
# Runs one validator CLI once per file, per repetition, timing each process with date +%s%N.
# usage: run_cli.sh TOOL REPS   (reads /work/list.tsv: id<TAB>container path; writes /out)
TOOL=$1; REPS=${2:-1}
true
: > /out/timings.tsv
rep=1
while [ "$rep" -le "$REPS" ]; do
  while IFS="$(printf '\t')" read -r id f; do
    [ -z "$id" ] && continue
    if [ "$rep" -eq 1 ]; then o=/out/$id; else o=/tmp/discard; fi
    tmp=$(mktemp -d)
    s=$(date +%s%N)
    case "$TOOL" in
      kosit)   (cd /opt/config && java -jar /opt/validator.jar -s scenarios.xml -r /opt/config -o "$tmp" "$f" >"$o.out" 2>"$o.err" </dev/null); rc=$? ;;
      mustang) java -jar /opt/mustang.jar --action validate --disable-file-logging --source "$f" >"$o.out" 2>"$o.err" </dev/null; rc=$? ;;
      wsv)     wsv validate --format json "$f" >"$o.out" 2>"$o.err" </dev/null; rc=$? ;;
      *) echo "unknown tool $TOOL" >&2; exit 2 ;;
    esac
    e=$(date +%s%N)
    if [ "$rep" -eq 1 ] && [ "$TOOL" = kosit ]; then cp "$tmp"/*-report.xml "$o.report.xml" 2>/dev/null; fi
    rm -rf "$tmp"
    printf '%s\t%s\t%s\t%s\n' "$rep" "$id" $(( (e - s) / 1000 )) "$rc" >> /out/timings.tsv
  done < /work/list.tsv
  rep=$((rep + 1))
done
