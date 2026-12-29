#!/bin/sh
# Run manually with the installed candidate ev as the only argument.
set -eu
ev=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
fixture=$(cd "$(dirname "$0")" && pwd)
root=$(mktemp -d "${TMPDIR:-/tmp}/ev-job-8721.XXXXXX")
export EV_CAPABILITIES=process.exec
cleanup() {
    if [ -f "$root/job/job.json" ]; then
        "$ev" run "$root/job.evb" -- stop "$root/job" 0 >/dev/null
    fi
    rm -rf "$root"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
"$ev" build -o "$root/job.evb" "$fixture/job.ev"
test "$("$ev" run "$root/job.evb" -- launch "$root/job" / 315000 1024 /bin/sleep 301)" = 0
# The job enforces its own deadline. Bound the proof independently.
for i in $(seq 1 320); do
    if [ -f "$root/job/result.json" ]; then
        exec_result=$("$ev" run "$root/job.evb" -- check "$root/job")
        set -- $exec_result
        test "$1" = 2 && test "$2" = 0 && test "$(($5 - $4))" -gt 300000
        exit $?
    fi
    sleep 1
done
exit 1
