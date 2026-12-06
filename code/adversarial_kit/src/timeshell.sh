#!/bin/sh
# make SHELL wrapper: logs "<nanoseconds>\t<command>" for every recipe line to $TLOG
s=$(date +%s%N); /bin/sh "$@"; rc=$?; e=$(date +%s%N); printf '%s\t%s\n' "$((e-s))" "$(printf '%s' "$2" | tr '\n\t' '  ' | cut -c1-160)" >> "$TLOG"; exit $rc
