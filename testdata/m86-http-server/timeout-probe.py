"""Loopback probes for cooperative handler and shutdown deadlines."""
import os
import signal
import socket
import ssl
import sys
import time
from contextlib import ExitStack
from pathlib import Path

mode, port = sys.argv[1:3]
if mode == "port":
    with socket.socket() as available:
        available.bind(("127.0.0.1", 0))
        print(available.getsockname()[1])
    sys.exit(0)

root = Path(sys.argv[3])
address = ("127.0.0.1", int(port))
clock = time.monotonic


def marker(name, timeout=4):
    end = clock() + timeout
    while not (root / name).exists():
        assert clock() < end, name
        time.sleep(0.005)


def peer(stack, path, small=False, partial=False, endpoint=address):
    sock = stack.enter_context(socket.socket())
    sock.settimeout(5)
    if small:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
    sock.connect(endpoint)
    if mode == "tls":
        context = ssl.create_default_context(cafile=str(root / "tls-test-cert.pem"))
        sock = stack.enter_context(context.wrap_socket(sock, server_hostname="localhost"))
    ending = b"" if partial else b"\r\n"
    sock.sendall(b"GET /" + path.encode() + b" HTTP/1.1\r\nHost: localhost\r\n" + ending)
    return sock


def read(sock):
    data = bytearray()
    while True:
        part = sock.recv(65536)
        if not part:
            return bytes(data)
        data.extend(part)


def refused():
    try:
        with socket.create_connection(address, timeout=0.2):
            return False
    except ConnectionRefusedError:
        return True
    except (socket.timeout, ConnectionResetError):
        # macOS resets a connection still queued when the listener closes.
        return False


marker("server.pid")
pid = int((root / "server.pid").read_text())
try:
    with ExitStack() as stack:
        end = clock() + 4
        while True:
            try:
                page = peer(stack, "")
                assert read(page).endswith(b"page")
                break
            except ConnectionRefusedError:
                assert clock() < end
                time.sleep(0.01)

        if mode in ("child", "next"):
            start = clock()
            answer = read(peer(stack, {"child": "child", "next": "next"}[mode]))
            elapsed = clock() - start
            if mode == "child":
                assert answer.endswith(b"cancelled child"), answer
            else:
                assert answer.endswith(b"b\r\nfresh limit\r\n0\r\n\r\n"), answer
            assert (0.60 if mode == "next" else 0.16) <= elapsed < 2.4, elapsed
        elif mode == "nested":
            with socket.socket() as available:
                available.bind(("127.0.0.1", 0))
                inner_address = available.getsockname()
            outer = peer(stack, f"nested?{inner_address[1]}")
            end = clock() + 3
            while True:
                try:
                    inner = peer(stack, "", endpoint=inner_address)
                    break
                except ConnectionRefusedError:
                    assert clock() < end
                    time.sleep(0.01)
            assert read(inner).endswith(b"inner")
            start = clock()
            os.kill(pid, signal.SIGTERM)
            assert read(outer).endswith(b"outer expired")
            marker("done")
            assert clock() - start < 1.5
        elif mode in ("signal", "tls", "handler-first"):
            if mode == "signal":
                # Keep a writer blocked across Wait and the return to the poll loop.
                stalled = peer(stack, "large", small=True)
                assert stalled.recv(1, socket.MSG_PEEK)
            incomplete = peer(stack, "", partial=True)
            if mode == "handler-first":
                # Accepted first, but its request arrives while the handler runs.
                queued = stack.enter_context(socket.create_connection(address, timeout=5))
                time.sleep(0.2)
            waiting = peer(stack, "wait")
            marker("waiting")
            if mode == "handler-first":
                queued.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
            time.sleep(0.08)
            start = clock()
            os.kill(pid, signal.SIGTERM)
            while not refused():
                assert clock() - start < 1.5, "listener stayed open"
                time.sleep(0.01)
            assert not (root / "cancelled").exists(), "listener closed only after callback returned"
            answer = read(waiting)
            assert answer.startswith(b"HTTP/1.1 503") and answer.endswith(b"handler cancelled"), answer
            if mode == "handler-first":
                assert read(queued).endswith(b"page"), "a request that had arrived was dropped"
            assert read(incomplete) == b""
            marker("done")
            assert 0.65 <= clock() - start < 2.2, clock() - start
            if mode == "signal":
                returned = int((root / "done").read_text())
                cancelled = int((root / "cancelled").read_text())
                assert returned - cancelled < 650, "poll loop restarted shutdown clock"
        elif mode == "drain":
            stalled = peer(stack, "large", small=True)
            assert stalled.recv(1, socket.MSG_PEEK)
            writing = peer(stack, "part", small=True)
            # Consume the chunk header so this is a part in flight.
            header = bytearray()
            while not header.endswith(b"100000\r\n"):
                byte = writing.recv(1)
                assert byte, "stream closed before first part"
                header.extend(byte)
                assert len(header) < 512
            waiting = peer(stack, "stream")
            marker("streaming")
            start = clock()
            os.kill(pid, signal.SIGINT)
            assert read(waiting).endswith(b"first\r\n")
            assert read(writing) == bytes(1048576) + b"\r\n"
            marker("done")
            assert not (root / "extra").exists()
            assert 0.45 <= clock() - start < 1.8, clock() - start
            assert len(read(stalled)) < 1048576
        else:
            assert mode == "idle"
            assert read(peer(stack, "short")).endswith(b"short wait")
            start = clock()
            os.kill(pid, signal.SIGTERM)
            marker("done")
            elapsed = clock() - start
            assert elapsed < 0.8, elapsed
finally:
    if not (root / "done").exists():
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
print("ok")
