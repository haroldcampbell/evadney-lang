"""Exercise independent programs using the installed runner that invoked this fixture."""
import ctypes
import json
import os
from pathlib import Path
import select
import signal
import stat
import subprocess
import sys
import time

path = ctypes.create_string_buffer(4096)
assert ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidpath(os.getppid(), path, len(path)) > 0
runner = [os.fsdecode(path.value), "run", "probe.evb", "--"]


def run(*args, env=None, code=0):
    result = subprocess.run(runner + list(args), env=env, capture_output=True, timeout=5)
    assert result.returncode == code, (args, result.returncode, result.stderr)
    return result.stdout


def start(*args):
    return subprocess.Popen(runner + list(args), stdin=subprocess.PIPE, stdout=subprocess.PIPE)


def line(child):
    assert select.select([child.stdout], [], [], 3)[0], "worker missed its deadline"
    return child.stdout.readline()


case = int(sys.argv[1])
if case == 9201:
    before = time.time_ns() // 1_000_000
    assert before - 1000 <= int(run("now")) <= time.time_ns() // 1_000_000 + 1000
elif case == 9202:
    start_time = time.monotonic()
    elapsed = int(run("clock"))
    assert 40 <= elapsed <= (time.monotonic() - start_time) * 1000 + 2
elif case == 9203:
    for ms, result in [(0, b"yes"), (-1, b"no"), (86400001, b"no")]:
        before = time.monotonic()
        assert run("sleep", str(ms)) == b"ready\n" + result
        assert time.monotonic() - before < 1
    child = start("sleep", "1250")
    try:
        before = time.monotonic_ns()
        assert line(child) == b"ready\n"
        time.sleep(.1)
        child.send_signal(signal.SIGSTOP)
        time.sleep(.04)
        child.send_signal(signal.SIGCONT)
        assert child.communicate(timeout=3)[0] == b"yes" and child.returncode == 0
        assert time.monotonic_ns() - before >= 1_250_000_000
    finally:
        child.kill()
        child.wait()
elif case == 9204:
    for sig in [signal.SIGINT, signal.SIGTERM]:
        child = start("sleep", "86400000")
        try:
            assert line(child) == b"ready\n"
            time.sleep(.45)
            child.send_signal(sig)
            assert select.select([child.stdout], [], [], 1)[0], "sleep ignored the signal"
            assert child.stdout.read(1) == b""
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
            assert child.returncode == -sig and usage.ru_utime + usage.ru_stime < .12
        finally:
            child.kill()
            child.wait()
elif case == 9210:
    for env, expected in [({}, b"unset:"), ({"X": ""}, b"set:"), ({"X": "café"}, "set:café".encode())]:
        assert run("env", "X", env=env) == expected
elif case == 9211:
    for key in ["", "SET=x", "nul", "BAD"]:
        assert run("env", key, env={b"SET": b"ok", b"BAD": b"\xff"}) == b"unset:"
elif case == 9220:
    child = start("hold", "lock")
    try:
        assert line(child) == b"locked\n"
        assert stat.S_IMODE(Path("lock").stat().st_mode) == 0o600
        assert run("try", "lock") == b"occupied\n"
    finally:
        child.kill()
        child.wait()
    assert run("stale", "lock") == b"locked\n"
elif case == 9221:
    assert run("stale", "lock") == b"locked\n"
    inode = Path("lock").stat().st_ino
    for mode, code in [("exit", 23), ("trap", 2)]:
        assert run(mode, "lock", code=code) == b"locked\n"
        assert run("try", "lock") == b"locked\n"
    child = start("hold", "lock")
    try:
        assert line(child) == b"locked\n"
    finally:
        child.kill()
        child.wait()
    assert Path("lock").stat().st_ino == inode and run("try", "lock") == b"locked\n"
elif case == 9222:
    job = Path.cwd() / "job"
    assert run("launch", "lock", str(job), env={"EV_CAPABILITIES": "process.exec"}) == b"locked\n"
    info = json.loads((job / "job.json").read_bytes())
    try:
        assert run("try", "lock") == b"locked\n"
        for process in ["pid", "supervisor"]:
            os.kill(info[process], 0)
        assert not (job / "result.json").exists()
    finally:
        deadline = time.monotonic() + 6
        while not (job / "result.json").exists() and time.monotonic() < deadline:
            time.sleep(.03)
        assert (job / "result.json").exists()
elif case == 9223:
    Path("regular").write_bytes(b"keep\x00this")
    Path("link").symlink_to("regular")
    Path("dangling").symlink_to("absent")
    os.mkfifo("fifo")
    for name in [".", "link", "dangling", "fifo"]:
        assert run("try", name) == b"kind\n", name
    assert run("try", "absent/lock") == b"missing\n"
    assert run("try", "") == b"invalid\n"
    assert run("try", "regular") == b"locked\n" and Path("regular").read_bytes() == b"keep\x00this"
elif case == 9224:
    for _ in range(50):
        workers = [start("race", "lock"), start("race", "lock")]
        try:
            for child in workers:
                assert line(child) == b"ready\n"
            for child in workers:
                child.stdin.close()
            assert sorted(line(child) for child in workers) == [b"locked\n", b"occupied\n"]
            Path("release").touch()
            assert all(child.wait(timeout=3) == 0 for child in workers)
        finally:
            for child in workers:
                child.kill()
                child.wait()
        Path("release").unlink()
elif case == 9230:
    offset = 2**32 + 513
    with open("log", "wb") as log:
        log.seek(offset)
        log.write(b"partial")
    assert run("range", "log", str(offset + 1), "4") == b"ok:arti"
    tail = Path("log").stat().st_size
    assert run("range", "log", str(tail), "17") == b"ok:"
    with open("log", "ab") as log:
        log.write(b"new line")
    assert run("range", "log", str(tail), "17") == b"ok:new line"
    assert run("range", "log", str(tail + 99), "1") == b"ok:"
    assert run("range", "log", str(2**63 - 1), "5") == b"ok:"
elif case == 9231:
    Path("regular").write_bytes(b"a")
    Path("link").symlink_to("regular")
    os.mkfifo("fifo")
    for path in ["link", ".", "fifo"]:
        assert run("range", path, "0", "0") == b"kind"
    assert run("range", "absent", "0", "1") == b"missing"
    for offset, limit in [("-1", "0"), ("0", "-1"), ("0", "1048577"), (str(-2**63), "0"), ("0", str(2**62))]:
        assert run("range", "regular", offset, limit) == b"invalid"
    assert run("range", "regular", "0", "0") == b"ok:"
    assert run("range", "regular", "0", "1048576") == b"ok:a"
    os.chmod("regular", 0)
    assert run("range", "regular", "0", "1") == b"denied"
elif case == 9240:
    Path("d/sub/deep").mkdir(parents=True)
    for name in ["b", ".hidden", "é"]:
        Path("d", name).write_bytes(b"")
    Path("d/link").symlink_to("absent")
    os.mkfifo("d/fifo")
    assert run("list", "d", "6").decode().split("\n") == ["ok", ".hidden", "b", "fifo", "link", "sub", "é"]
    assert run("list", "d/sub/deep", "0") == b"ok"
elif case == 9241:
    Path("d").mkdir()
    Path("d/a").write_bytes(b"")
    Path("d/b").write_bytes(b"")
    Path("link").symlink_to("d")
    assert run("list", "d", "1") == b"limit"
    for limit in ["-1", "4097"]:
        assert run("list", "d", limit) == b"invalid"
    assert run("list", "link", "9") == run("list", "d/a", "9") == b"kind"
    assert run("list", "absent", "9") == b"missing" and run("list", "", "9") == b"invalid"
    os.chmod("d", 0)
    try:
        assert run("list", "d", "9") == b"denied"
    finally:
        os.chmod("d", 0o700)
else:
    raise ValueError(case)
