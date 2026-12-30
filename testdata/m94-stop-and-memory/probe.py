"""Exercise the candidate through its installed CLI and real loopback sockets."""
import contextlib
import ctypes
import os
from pathlib import Path
import re
import resource
import signal
import socket
import subprocess
import sys
import time

path = ctypes.create_string_buffer(4096)
assert ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidpath(os.getppid(), path, len(path)) > 0
runner = [os.fsdecode(path.value), "run", "probe.evb", "--"]
clock = time.monotonic


def until(predicate, seconds):
    deadline = clock() + seconds
    while not predicate():
        assert clock() < deadline, f"deadline after {seconds}s"
        time.sleep(.005)


def unused_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextlib.contextmanager
def child(command, stdout, network=False):
    env = dict(os.environ, EV_CAPABILITIES="network" if network else "")
    p = subprocess.Popen(command, env=env, stdout=stdout, start_new_session=False)
    try:
        yield p
    finally:
        p.kill()
        p.wait(timeout=2)


def request(port, path):
    sock = socket.create_connection(("127.0.0.1", port), timeout=1)
    try:
        sock.sendall(f"GET /{path} HTTP/1.1\r\nHost: localhost\r\n\r\n".encode())
        return sock
    except BaseException:
        sock.close()
        raise


def ready(port):
    try:
        with request(port, "") as sock:
            reply = sock.recv(1024)
            assert b"200" in reply, reply
            return True
    except ConnectionRefusedError:
        return False


log = Path("observed")
stop = Path("stop")


@contextlib.contextmanager
def server(mode):
    port = unused_port()
    stop.unlink(missing_ok=True)
    with log.open("wb") as out, child(runner + [mode, f"127.0.0.1:{port}"], out, True) as p:
        until(lambda: ready(port), 3)
        yield p, port


def polls():
    return [int(t) for t in re.findall(r"^poll (\d+)$", log.read_text(), re.M)]


def serve_cases(case):
    if case == 9401:
        for busy in (False, True):
            with server("stop") as (p, port):
                deadline = clock() + 3
                while len(polls()) < 3:
                    assert clock() < deadline, "missing Stop calls"
                    if busy:
                        assert ready(port)
                    else:
                        time.sleep(.02)
                times = polls()
                assert max(b - a for a, b in zip(times, times[1:])) <= 1050, times
                stop.touch()
                assert p.wait(timeout=1.35) == 0 and "closed" in log.read_text()
        with server("long") as (p, port), request(port, "busy") as sock:
            sock.settimeout(3)
            assert b"200" in sock.recv(1024)
            times = polls()
            assert len(times) >= 3 and max(b-a for a, b in zip(times, times[1:])) <= 1050, times
            stop.touch()
            assert p.wait(timeout=1.35) == 0
    elif case == 9402:
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        with server("unset") as (p, port):
            # Allow a full Stop interval to pass while the server is idle.
            time.sleep(1.2)
            assert ready(port) and not polls()
            p.terminate()
            assert p.wait(timeout=1) == 0 and "closed" in log.read_text()
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        assert (after.ru_utime + after.ru_stime) - (before.ru_utime + before.ru_stime) < .15
    elif case == 9403:
        with server("stop") as (p, port), contextlib.ExitStack() as sockets:
            stream = sockets.enter_context(request(port, "stream"))
            assert b"text/event-stream" in stream.recv(1024)
            sockets.enter_context(request(port, "large"))
            partial = sockets.enter_context(socket.create_connection(("127.0.0.1", port), timeout=1))
            partial.sendall(b"GET / HTTP/1.1\r\n")
            stop.touch()
            until(lambda: "stop\n" in log.read_text(), 1.2)
            assert p.wait(timeout=.32) == 0
            assert log.read_text().split("stop\n")[1].splitlines() == ["closed"]
    else:
        for mode in ("spin", "sleep", "fail"):
            with server(mode) as (p, port):
                stop.touch()
                until(lambda: "entered" in log.read_text(), 1.2)
                code = p.wait(timeout=.9)
                assert "late" not in log.read_text()
                if mode == "fail":
                    assert code == 2
                else:
                    assert code == 0 and "closed" in log.read_text()


def roots_case():
    # Bug 078: a handler that calls the host and then collects memory must
    # not lose what the program that called Serve still holds.
    port = unused_port()
    command = runner[:2] + ["roots.evb", "--", f"127.0.0.1:{port}"]
    with log.open("wb") as out, child(command, out, True) as p:
        def answered():
            try:
                with request(port, "") as sock:
                    sock.settimeout(6)
                    reply = sock.recv(1024)
                    assert b" 200 " in reply, reply
                    return True
            except ConnectionRefusedError:
                assert p.poll() is None, log.read_text()
                return False
        until(answered, 5)
        for _ in range(9):
            assert answered(), "the server stopped"
        p.terminate()
        assert p.wait(timeout=2) == 0 and log.read_text().splitlines()[0] == "damaged 0", log.read_text()


def parent_case(case):
    port = unused_port()
    args = ["parent"] if case == 9410 else ["watch", f"127.0.0.1:{port}"]
    # The launcher stays the direct parent until the observer kills it.
    # The launcher passes its child's output through a pipe. EOF proves the
    # child actually exited, even after launchd becomes its parent.
    launch = [sys.executable, "-I", "-c",
              "import subprocess,sys; from pathlib import Path; p=subprocess.Popen(sys.argv[1:]); "
              "Path('child-pid').write_text(str(p.pid)); p.wait(timeout=8)", *runner, *args]
    with child(launch, subprocess.PIPE, case == 9411) as parent, contextlib.ExitStack() as clients:
        try:
            until(lambda: Path("child-pid").exists() and Path("child-pid").stat().st_size, 3)
            if case == 9411:
                until(lambda: ready(port), 3)
                stream = clients.enter_context(request(port, "stream"))
                assert b"text/event-stream" in stream.recv(1024)
            else:
                import select
                assert select.select([parent.stdout], [], [], 3)[0]
                assert int(os.read(parent.stdout.fileno(), 64)) == parent.pid
            parent.kill()
            output, _ = parent.communicate(timeout=3)
            if case == 9410:
                adopted = int(output)
                assert adopted > 0 and adopted != parent.pid
            else:
                assert b"closed\n" in output
        finally:
            # On a timeout the orphan may still own the pipe and listener.
            if parent.stdout and not parent.stdout.closed and Path("child-pid").exists():
                try:
                    os.kill(int(Path("child-pid").read_text()), signal.SIGKILL)
                except ProcessLookupError:
                    pass


def vm_stat():
    output = subprocess.check_output(["/usr/bin/vm_stat"], text=True, timeout=2)
    page = int(re.search(r"page size of (\d+)", output)[1])
    counts = dict(re.findall(r"^([\w -]+):\s+(\d+)\.", output, re.M))
    return page * sum(int(counts[k]) for k in
                      ("Pages free", "Pages speculative", "File-backed pages", "Pages purgeable"))


def memory():
    # Other programs can move a gigabyte between the readings (bug 095), so
    # take them again. A wrong value disagrees every time.
    readings = []
    for _ in range(5):
        before = vm_stat()
        result = subprocess.check_output(runner + ["memory"], timeout=3, env=dict(os.environ, EV_CAPABILITIES=""))
        observed = int(result)
        after = vm_stat()
        assert observed > 0
        if min(abs(observed - n) for n in (before, after)) <= max(after // 10, 512 << 20):
            return observed
        readings.append((before, observed, after))
        time.sleep(.2)
    raise AssertionError(readings)


def hold_memory():
    import mmap
    block = os.urandom(1 << 20)

    def allocate():
        pages = mmap.mmap(-1, 1 << 30)
        for _ in range(1024):
            pages.write(block)
        return pages

    # Warm up and release the same size before the observer takes its
    # baseline. Otherwise compression of unrelated programs during the
    # first allocation can offset the change in available pages.
    allocate().close()
    Path("released").touch()
    until(lambda: Path("allocate").exists(), 10)
    with allocate():
        Path("held").touch()
        until(lambda: Path("measured").exists(), 12)


if sys.argv[1] == "hold":
    hold_memory()
    sys.exit(0)

case = int(sys.argv[1])
if case <= 9404:
    serve_cases(case)
elif case == 9405:
    roots_case()
elif case <= 9411:
    parent_case(case)
elif case == 9420:
    memory()
else:
    with child([sys.executable, "-I", __file__, "hold"], subprocess.DEVNULL) as holder:
        until(lambda: Path("released").exists(), 10)
        before = memory()
        Path("allocate").touch()
        until(lambda: Path("held").exists(), 10)
        # VM counters can lag the write. Sample while the allocation is live.
        deadline = clock() + 6
        while True:
            after = memory()
            if before - after >= 768 << 20:
                break
            assert clock() < deadline, (before, after)
            time.sleep(.15)
        Path("measured").touch()
        assert holder.wait(timeout=2) == 0
