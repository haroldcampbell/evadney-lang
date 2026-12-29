"""Each socket, startup, and signal assertion has its own deadline."""
import os
import signal
import socket
import sys
import time
from pathlib import Path

mode, port = sys.argv[1:3]
if mode == "port":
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
    path = mode if mode in ("stream", "native", "local", "input") else "cpu"
    if mode == "input":
        os.mkfifo(root / "input")
        fifo = os.open(root / "input", os.O_RDWR | os.O_NONBLOCK)
        os.write(fifo, b"x")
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
    start = time.monotonic()
    conn = request(path)
    while not (root / "entered").exists():
        assert time.monotonic() - start < 1
        time.sleep(.002)
    if mode in ("term", "int"):
        start = time.monotonic()
        os.kill(pid, signal.SIGTERM if mode == "term" else signal.SIGINT)
    response = read(conn)
    elapsed = time.monotonic() - start
    if mode in ("term", "int"):
        assert elapsed < .5, elapsed
    else:
        assert elapsed < 1.2, elapsed
        if mode == "stream":
            assert b"first" in response and b"late" not in response and response.count(b"HTTP/") == 1, response
        else:
            assert b"504" in response and b"deadline" in response, response
        assert read(request("fast")).endswith(b"ready 1")
        os.kill(pid, signal.SIGTERM)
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
    if fifo is not None:
        os.close(fifo)
