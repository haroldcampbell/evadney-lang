"""Black-box tests for the installed ev. Every worker has an independent short lifetime."""
import concurrent.futures
import ctypes
import json
import os
import re
from pathlib import Path
import shutil
import signal
import struct
import subprocess
import sys
import time

lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
parent = ctypes.create_string_buffer(4096)
assert lib.proc_pidpath(os.getppid(), parent, len(parent)) > 0
ev = os.fsdecode(parent.value)
folder = Path.cwd() / "job"
env = {"EV_CAPABILITIES": "process.exec"}
groups = set()


def call(*args, grant=True, pass_fds=()):
    answer = subprocess.run([ev, "run", "job.evb", "--", *map(str, args)], capture_output=True,
                            env=env if grant else {"EV_CAPABILITIES": ""}, pass_fds=pass_fds, timeout=7, check=True)
    values = list(map(int, answer.stdout.split()))
    if args[0] == "launch" and values == [0]:
        record = json.loads((Path(args[1]) / "job.json").read_bytes())
        groups.add((record["pid"], record["birth"]))
    return values


def identity(pid):
    data = ctypes.create_string_buffer(136)
    if lib.proc_pidinfo(pid, 3, 1, data, len(data)) != 136:
        return None
    seconds, micros = struct.unpack_from("QQ", data, 120)
    return (seconds * 1000000 + micros, struct.unpack_from("I", data, 4)[0])


def ended(pid):
    current = identity(pid)
    return current is None or current[1] == 5


def meta():
    return json.loads((folder / "job.json").read_bytes())


def remember():
    m = meta()
    groups.add((m["pid"], m["birth"]))
    return m


def launch(script="exec /bin/sleep 4", limit=5000, maximum=65536, target=folder, grant=True):
    result = call("launch", target, Path.cwd(), limit, maximum, "/bin/sh", "-c", script, grant=grant)
    if result == [0] and target == folder:
        remember()
    return result[0]


def poll(fn, seconds=4):
    end = time.monotonic() + seconds
    while True:
        value = fn()
        if value:
            return value
        assert time.monotonic() < end, "condition timed out"
        time.sleep(0.015)


def report(state, target=folder):
    def observe():
        result = call("check", target)
        return result if result[0] == state else None
    return poll(observe)


def footprint(pid):
    data = ctypes.create_string_buffer(512)
    assert lib.proc_pid_rusage(pid, 2, data) == 0
    scale = (ctypes.c_uint32 * 2)()
    assert ctypes.CDLL(None).mach_timebase_info(ctypes.byref(scale)) == 0
    cpu_ns = sum(struct.unpack_from("QQ", data, 16)) * scale[0] // scale[1]
    return struct.unpack_from("Q", data, 72)[0], cpu_ns


def kill_owner():
    m = remember()
    pid = m["supervisor"]
    who = identity(pid)
    assert who and who == identity(pid)
    os.kill(pid, signal.SIGKILL)
    poll(lambda: ended(pid))


def full_volume():
    import errno

    mount = Path.cwd() / "private-volume"
    mount.mkdir()
    image = Path.cwd() / "private-volume.dmg"
    create = subprocess.run(["/usr/bin/hdiutil", "create", "-size", "16m", "-fs", "HFS+",
                             "-volname", "M87Test", str(image)], capture_output=True, timeout=5)
    if create.returncode and b"Device not configured" in create.stderr:
        print("8732: disk-image creation denied; folder deletion exercised")
        return
    create.check_returncode()
    subprocess.run(["/usr/bin/hdiutil", "attach", "-nobrowse", "-mountpoint", str(mount),
                    str(image)], capture_output=True, check=True, timeout=5)
    m = None
    try:
        assert mount.stat().st_dev != mount.parent.stat().st_dev
        job = mount / "job"
        assert launch(target=job) == 0
        m = json.loads((job / "job.json").read_bytes())
        groups.add((m["pid"], m["birth"]))
        with (mount / "filler").open("wb", buffering=0) as filler:
            try:
                for _ in range(20 * 256):
                    filler.write(bytes(4096))
                raise AssertionError("disposable image did not fill")
            except OSError as exc:
                assert exc.errno == errno.ENOSPC
        poll(lambda: ended(m["pid"]), 2)
        assert report(7, job)[4] > 0
    finally:
        if m:
            current = identity(m["pid"])
            if current and current[0] == m["birth"] and current[1] != 5:
                os.killpg(m["pid"], signal.SIGKILL)
                poll(lambda: ended(m["pid"]), 2)
            poll(lambda: ended(m["supervisor"]), 2)
        subprocess.run(["/usr/bin/hdiutil", "detach", str(mount)], check=True, timeout=5)


def check_sys_slots(source):
    table = re.search(r'let table i64 = native.Call2\(native.Symbol\("calloc"\), native.Untag\((\d+)\)', source)
    assert table, "missing C function table allocation"
    size = int(table[1])
    slots = {}
    for call in re.findall(r'\bfunction\(([^)]*)\)', source):
        if call == "slot i64, name text":
            continue
        entry = re.fullmatch(r'(\d+),\s*"([^"]+)"', call)
        assert entry, call
        slot, name = int(entry[1]), entry[2]
        assert slot < size, f"slot {slot} exceeds table of {size}"
        assert slots.setdefault(slot, name) == name, f"slot {slot} names both {slots[slot]} and {name}"


def run(case):
    if case == 8720:
        import pty
        import fcntl
        import termios
        master, slave = pty.openpty()
        try:
            with subprocess.Popen([ev, "run", "job.evb", "--", "hold", str(folder), os.getcwd(),
                                   "4000", "1000", "/bin/sh", "-c", "/bin/sleep 0.4; echo survived"],
                                  start_new_session=True, preexec_fn=lambda: fcntl.ioctl(slave, termios.TIOCSCTTY, 0),
                                  stdin=slave, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env) as launcher:
                try:
                    poll(lambda: (folder / "job.json").exists())
                    remember()
                    launcher.kill()
                finally:
                    launcher.kill()
                    launcher.wait()
        finally:
            os.close(slave)
            os.close(master)
        report(2)
        assert (folder / "stdout").read_bytes() == b"survived\n"
        # Replace the launching executable after it acknowledges the job.
        copy = Path.cwd() / "replaceable-ev"
        shutil.copy2(ev, copy)
        other = folder.with_name("replace")
        result = subprocess.run([str(copy), "run", "job.evb", "--", "launch", str(other), "/",
                                 "1400", "1024", "/bin/sleep", "3"], env=env, capture_output=True, check=True)
        assert result.stdout == b"0"
        m = json.loads((other / "job.json").read_bytes())
        groups.add((m["pid"], m["birth"]))
        replacement = copy.with_suffix(".new")
        replacement.write_bytes(b"replaced")
        os.replace(replacement, copy)
        report(5, other)
    elif case == 8721:
        assert launch(limit=0) == launch(limit=86400001) == 1
        one = folder.with_name("one-ms")
        assert launch(limit=1, target=one) == 0
        report(5, one)
        assert launch("exit 0", limit=86400000) == 0
        report(2)
    elif case == 8722:
        assert launch("echo first; echo second >&2; exit 23") == 0
        result = report(2)
        assert result[1:3] == [23, 0] and 0 < result[3] <= result[4] and result[5] == 13
        assert call("stop", folder, 0) == result
        other = folder.with_name("signal")
        assert launch("kill -TERM $$", target=other) == 0
        signaled = report(3, other)
        assert signaled[2] == 15 and call("stop", other, 0) == signaled
    elif case == 8723:
        assert launch("(trap '' TERM; exec /bin/sleep 5) & echo $!; exit 17") == 0
        child = int(poll(lambda: (folder / "stdout").read_bytes()))
        report(1)
        started = time.monotonic()
        stopped = call("stop", folder, 80)
        assert stopped[0] == 4 and time.monotonic() - started < 2.08
        poll(lambda: ended(child))
        assert call("stop", folder, 0) == stopped
        natural = folder.with_name("natural")
        perl = '$SIG{TERM}="IGNORE"; $|=1; print "ready"; select undef,undef,undef,0.3; exit 31'
        assert call("launch", natural, "/", 3000, 100, "/usr/bin/perl", "-e", perl) == [0]
        poll(lambda: (natural / "stdout").read_bytes())
        assert call("stop", natural, 1200)[:2] == [4, 31]
        orphan = folder.with_name("caught-term")
        perl = '$SIG{TERM}=sub { exit 31 }; $|=1; print "ready"; sleep 4'
        assert call("launch", orphan, "/", 3000, 100, "/usr/bin/perl", "-e", perl) == [0]
        poll(lambda: (orphan / "stdout").read_bytes())
        owner = json.loads((orphan / "job.json").read_bytes())["supervisor"]
        os.kill(owner, signal.SIGKILL)
        poll(lambda: ended(owner))
        assert call("stop", orphan, 1000)[:3] == [4, 31, 0]
        short = folder.with_name("overlap")
        assert launch("trap '' TERM; echo ready; exec /bin/sleep 5", target=short) == 0
        m = json.loads((short / "job.json").read_bytes())
        groups.add((m["pid"], m["birth"]))
        poll(lambda: (short / "stdout").read_bytes())
        with concurrent.futures.ThreadPoolExecutor(1) as pool:
            first = pool.submit(call, "stop", short, 4000)
            poll(lambda: int.from_bytes((short / ".stop").read_bytes(), "little"))
            assert call("stop", short, 0)[0] == first.result()[0] == 4
    elif case == 8724:
        assert launch(limit=120) == 0
        poll(lambda: (folder / "result.json").exists())
        report(5)
        moved = folder.with_name("moved")
        # The helper creates its own group in this session. Only then can
        # the leader join it. Both have a short independent lifetime.
        perl = ('my $other=fork(); defined $other or die; if (!$other) {sleep 4; exit}; pipe(R,W) or die; my $kid=fork(); defined $kid or die; '
                'if (!$kid) { close R; setpgrp(0,0) or die; syswrite(W,"r"); close W; sleep 4; exit } '
                'close W; sysread(R,$b,1)==1 or die; close R; setpgrp(0,$kid) or die; '
                '$|=1; print "$kid $other"; sleep 4')
        assert call("launch", moved, "/", 600, 1024, "/usr/bin/perl", "-e", perl) == [0]
        helper, member = map(int, poll(lambda: (moved / "stdout").read_bytes()).split())
        who = identity(helper)
        other = identity(member)
        leader = json.loads((moved / "job.json").read_bytes())["pid"]
        try:
            assert os.getpgid(leader) == helper
            assert report(5, moved)[2] == 9 and ended(leader)
            poll(lambda: ended(member))
        finally:
            if who and identity(helper) == who:
                os.kill(helper, signal.SIGKILL)
            if other and identity(member) == other:
                os.kill(member, signal.SIGKILL)
            poll(lambda: ended(helper) and ended(member))
    elif case == 8725:
        assert launch("printf 1234; printf 5678 >&2; exec /bin/sleep 4", maximum=7) == 0
        assert report(6)[5] == 8
    elif case == 8726:
        assert launch("/bin/sleep 0.45; echo after") == 0
        kill_owner()
        report(1)
        report(7)
        assert (folder / "stdout").read_bytes() == b"after\n"
    elif case == 8727:
        assert launch() == 0
        kill_owner()
        clone = folder.with_name("stale")
        shutil.copytree(folder, clone)
        with subprocess.Popen(["/bin/sleep", "5"], start_new_session=True) as unrelated:
            try:
                m = meta()
                m.update(pid=unrelated.pid, birth=identity(unrelated.pid)[0] - 1)
                (clone / "job.json").write_text(json.dumps(m))
                report(7, clone)
                assert call("stop", clone, 0)[0] == 7 and unrelated.poll() is None
                stopped = call("stop", folder, 0)
                assert stopped[:2] == [4, 0] and stopped[2] in (9, 15)
            finally:
                unrelated.kill()
    elif case == 8728:
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(lambda _: launch("echo once"), range(2))) == [0, 3]
        report(2)
        assert (folder / "stdout").read_bytes() == b"once\n"
        link = folder.with_name("link")
        link.symlink_to(folder)
        assert launch(target=link) == 3 and call("check", link)[0] == 0
        assert call("check", str(link) + "/")[0] == 0
        assert launch(target=folder / "absent" / "child") == 4
        assert launch(target="relative") == 1
        missing = folder.with_name("failed")
        assert call("launch", missing, "/", 10, 100, "/no-such-job") == [4] and not missing.exists()
    elif case == 8729:
        perl = 'die if $ENV{JOB_TEST} ne "private-value"; die if sysread(STDIN,$b,1); opendir D,"/dev/fd"; @f=grep { /^\\d+$/ && $_>2 && $_!=fileno(D) } readdir D; exit scalar @f'
        with (Path.cwd() / "inherited-fd").open("wb") as canary:
            assert call("launch", folder, Path.cwd(), 2000, 100, "/usr/bin/perl", "-e", perl,
                        pass_fds=(canary.fileno(),)) == [0]
        remember()
        assert report(2)[1] == 0
        exact = folder.with_name("environment")
        assert call("launch", exact, "/", 2000, 4096, "/usr/bin/env") == [0]
        report(2, exact)
        assert (exact / "stdout").read_bytes() == b"JOB_TEST=private-value\n"
        assert folder.stat().st_mode & 0o777 == 0o700
        for p in folder.iterdir():
            assert p.stat().st_mode & 0o777 == 0o600 and b"private-value" not in p.read_bytes()
    elif case == 8730:
        assert launch(grant=False) == 2 and not folder.exists()
        assert launch() == 0
        assert call("stop", folder, 0, grant=False)[0] == call("check", folder, grant=False)[0] == 0
        report(1)
        assert call("stop", folder, 0)[0] == 4
    elif case == 8731:
        assert launch() == 0
        pid = meta()["supervisor"]
        paths = ctypes.create_string_buffer(4096)
        size = lib.proc_pidinfo(pid, 9, 0, paths, len(paths))
        # proc_vnodepathinfo has two equally sized vnode_info_path fields,
        # each ending in a MAXPATHLEN-byte path. First is the current cwd.
        assert size >= 2048 and paths.raw[size // 2 - 1024:size // 2].split(b"\0", 1)[0] == b"/"
        # Wait until setup finishes; compare two samples across a full idle second.
        poll(lambda: footprint(pid)[1] == footprint(pid)[1])
        before = footprint(pid)
        time.sleep(1.1)
        after = footprint(pid)
        print("physical bytes and CPU nanoseconds:", before, after)
        assert max(before[0], after[0]) <= 5000000 and before[1] == after[1]
        assert call("stop", folder, 0)[0] == 4
        busy = folder.with_name("busy")
        perl = 'alarm 5; for (;;) { syswrite(STDOUT, "output\\n") or die }'
        assert call("launch", busy, "/", 4500, 268435456, "/usr/bin/perl", "-e", perl) == [0]
        owner = json.loads((busy / "job.json").read_bytes())["supervisor"]
        output = busy / "stdout"
        start_size = poll(lambda: output.stat().st_size)
        cpu0 = footprint(owner)[1]
        start = time.monotonic_ns()
        time.sleep(1.25)
        elapsed = time.monotonic_ns() - start
        cpu = footprint(owner)[1] - cpu0
        growth = output.stat().st_size - start_size
        assert growth > 0 and elapsed >= 1000000000
        print(f"continuous output: {growth} bytes, {cpu} CPU ns / {elapsed} elapsed ns")
        assert cpu / elapsed < 0.05
        assert call("stop", busy, 0)[0] == 4
    elif case == 8732:
        assert launch() == 0
        m = remember()
        shutil.rmtree(folder)
        poll(lambda: ended(m["pid"]), 2)
        missing = folder.with_name("record-removed")
        assert launch(target=missing) == 0
        record = missing / "job.json"
        m = json.loads(record.read_bytes())
        record.unlink()
        poll(lambda: ended(m["pid"]), 2)
        poll(lambda: ended(m["supervisor"]), 2)
        full_volume()
    elif case == 8733:
        # Companion fixture uses RunControlled and Start/Poll/Cancel.
        answer = subprocess.run([ev, "run", "pipe.evb"], env=env, capture_output=True, timeout=6)
        assert answer.returncode == 0 and answer.stdout == b"ok"

    elif case == 8734:
        source = Path(ev).resolve().parents[1] / "share/ev"
        check_sys_slots((source / "bootstrap/native/sys/module.ev").read_text())
        names = (source / "toolchain/runner-dispatch.txt").read_text().splitlines()
        runner = (source / "bootstrap/native.runner.ev").read_text()
        table = runner.split("fn hostNumber(", 1)[1].split("\n}", 1)[0]
        entries = re.findall(r'if vmTextIs\(short, "([^"]+)"\) \{ return (\d+)\}', table)
        assert sorted("raw." + name for name, _ in entries) == sorted(names)
        numbers = [int(number) for _, number in entries]
        assert min(numbers) > 0 and len(set(numbers)) == len(numbers), entries
        for name, statement in [("Equality", "test.EqualI32(1, 2)"), ("Assertion", "test.Assert(false)")]:
            path = Path("negative") / name
            path.mkdir(parents=True)
            (path / "failure_test.ev").write_text(
                f"module failure\nuse std.test\nfn Test{name}() {{ {statement}}}\n")
            result = subprocess.run([ev, "test", str(path)], capture_output=True, timeout=5)
            log = result.stdout + result.stderr
            reason = b"expected 2, got 1" if name == "Equality" else b"expected true, got false"
            assert reason in log, log
            assert result.returncode == 1 and b"FAIL " in log and ("Test" + name).encode() in log, log
        print(f"{len(entries)} distinct host numbers; both intentional failures exited 1")


try:
    run(int(sys.argv[1]))
finally:
    for pid, birth in groups:
        now = identity(pid)
        if now and now[0] == birth:
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            current = identity(pid)
            if current and current[0] == birth and current[1] != 5:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
    for pid, birth in groups:
        poll(lambda: (identity(pid) or (0, 5))[0] != birth or ended(pid), 2)
