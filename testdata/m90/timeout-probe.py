"""Each socket, startup, and signal assertion has its own deadline."""
import hashlib
import json
import os
import signal
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

mode, port = sys.argv[1:3]
if mode == "port":
    root = Path(__file__).resolve().parent
    fixture = root / "foreign-wait.c"
    if fixture.exists():
        libraries = {}
        for name in ("waiter", "handles"):
            image = root / (name + ".dylib")
            subprocess.run(["/usr/bin/clang", "-dynamiclib", "-install_name", str(image),
                            "-current_version", "1.0.0", "-o", str(image), str(fixture)],
                           check=True, timeout=20)
            libraries[name] = dict(path=str(image), abi="1.0.0", dependencies={},
                                   sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                                   symbols={"wait_for_test": "()->i32", "acquire": "()->owned:Fixture:release",
                                            "read_owned": "(handle)->i32:Fixture", "release": "(release)->void:Fixture"})
        (root / "ffi.json").write_text(json.dumps({"libraries": libraries}))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        print(sock.getsockname()[1])
    sys.exit(0)

root = Path(sys.argv[3])
address = ("127.0.0.1", int(port))


def request(path):
    sock = socket.create_connection(address, timeout=2)
    sock.sendall(f"GET /{path} HTTP/1.0\r\nHost: localhost\r\n\r\n".encode())
    return sock


def read(sock):
    with sock:
        return b"".join(iter(lambda: sock.recv(4096), b""))


pid = None
fifo = None
database = None
try:
    end = time.monotonic() + 4
    while True:
        try:
            pid = int((root / "pid").read_text())
            assert read(request("fast")).endswith(b"ready 0")
            break
        except (ConnectionRefusedError, FileNotFoundError):
            assert time.monotonic() < end
            time.sleep(.005)
    path = mode if mode in ("stream", "native", "local", "input", "open", "output", "sqlite", "sleep") else "cpu"
    if mode == "input":
        os.mkfifo(root / "input")
        fifo = os.open(root / "input", os.O_RDWR | os.O_NONBLOCK)
        os.write(fifo, b"x")
    if mode in ("open", "output"):
        os.mkfifo(root / "input")
        if mode == "output":
            fifo = os.open(root / "input", os.O_RDONLY | os.O_NONBLOCK)
    if mode == "sqlite":
        database = sqlite3.connect(root / "db")
        database.execute("BEGIN IMMEDIATE")
    if mode == "nested":
        with socket.socket() as spare:
            spare.bind(("127.0.0.1", 0))
            path = f"nested?{spare.getsockname()[1]}"
    if mode == "race":
        for visit in range(1, 7):
            answer = read(request("race"))
            assert answer.count(b"HTTP/") == 1, answer
            assert (b" 200 " in answer and answer.endswith(b"finished")) or (b" 504 " in answer and b"deadline" in answer), answer
            assert read(request("fast")).endswith(f"ready {visit}".encode())
        os.kill(pid, signal.SIGTERM)
        print("ok")
        sys.exit(0)
    draining = mode in ("term", "int", "foreign-term", "foreign-int")
    foreign = mode.startswith("foreign")
    if foreign:
        assert read(request("acquire")).endswith(b"acquired")
        assert read(request("inspect")).endswith(b"42")
        path = "stream" if mode == "foreign-stream" else "foreign"
    start = time.monotonic()
    conn = request(path)
    while not (root / "entered").exists():
        assert time.monotonic() - start < 1
        time.sleep(.002)
    if draining:
        start = time.monotonic()
        os.kill(pid, signal.SIGTERM if mode.endswith("term") else signal.SIGINT)
    response = read(conn)
    elapsed = time.monotonic() - start
    if draining:
        assert elapsed < .5, elapsed
    else:
        assert elapsed < 1.2, elapsed
        if mode in ("stream", "foreign-stream"):
            assert b"first" in response and b"late" not in response and response.count(b"HTTP/") == 1, response
        else:
            assert b"504" in response and b"deadline" in response, response
        assert read(request("fast")).endswith(b"ready 1")
        if foreign:
            assert read(request("inspect")).endswith(b"42")
            assert read(request("restart")).endswith(b"restarted")
            assert read(request("release")).endswith(b"released")
        os.kill(pid, signal.SIGTERM)
    if foreign:
        if draining:
            while time.monotonic() - start < .5:
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    break
                time.sleep(.002)
            else:
                raise AssertionError("server survived the drain bound")
        worker = int((root / "entered").read_text())
        assert worker != pid
        try:
            os.kill(worker, 0)
        except ProcessLookupError:
            pass
        else:
            raise AssertionError(f"foreign worker {worker} survived recovery")
        assert not (root / "native-late").exists()
    assert not (root / "late").exists()
    print("ok")
except Exception:
    if pid is not None:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    raise
finally:
    if database is not None:
        database.close()
    if fifo is not None:
        os.close(fifo)
