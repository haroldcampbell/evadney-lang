#!/usr/bin/python3
"""M86 S05 loopback-only TLS transport probes."""

import ctypes
import hashlib
import os
import select
import socket
import ssl
import struct
import subprocess
import sys
import threading
import time


if sys.argv[1:] == ["port", "0"]:
    available = socket.socket()
    available.bind(("127.0.0.1", 0))
    print(available.getsockname()[1])
    available.close()
    raise SystemExit(0)

MODE, PORT, CERT = sys.argv[1], int(sys.argv[2]), sys.argv[3]
ADDRESS = ("127.0.0.1", PORT)


def context(version=None):
    value = ssl.create_default_context(cafile=CERT)
    value.check_hostname = True
    if version is not None:
        value.minimum_version = version
        value.maximum_version = version
    return value


def connect(timeout=3.0):
    deadline = time.monotonic() + timeout
    while True:
        try:
            raw = socket.create_connection(ADDRESS, timeout=max(0.1, deadline - time.monotonic()))
            return context().wrap_socket(raw, server_hostname="localhost")
        except ConnectionRefusedError:
            if time.monotonic() >= deadline:
                raise


def response(request, receive=True):
    peer = connect()
    peer.sendall(request)
    data = bytearray()
    if receive:
        while True:
            part = peer.recv(65536)
            if not part:
                break
            data.extend(part)
    peer.close()
    return bytes(data)


def body(answer):
    head, content = answer.split(b"\r\n\r\n", 1)
    if b"transfer-encoding: chunked" not in head.lower():
        return content
    decoded = bytearray()
    while content:
        line, content = content.split(b"\r\n", 1)
        count = int(line, 16)
        if count == 0:
            break
        decoded.extend(content[:count])
        content = content[count + 2:]
    return bytes(decoded)


def curl(path, headers=False):
    command = ["/usr/bin/curl", "--http1.1", "--fail", "--silent", "--show-error",
               "--cacert", CERT, "--resolve", f"localhost:{PORT}:127.0.0.1"]
    if headers:
        command.append("--include")
    command.append(f"https://localhost:{PORT}{path}")
    deadline = time.monotonic() + 3
    while True:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)
        if result.returncode == 0:
            return result.stdout
        if result.returncode != 7 or time.monotonic() >= deadline:
            raise subprocess.CalledProcessError(result.returncode, command, result.stdout, result.stderr)


def terminate(tls=True):
    try:
        if tls:
            response(b"GET /terminate HTTP/1.1\r\nHost: localhost\r\n\r\n")
        else:
            raw = socket.create_connection(ADDRESS, timeout=2)
            raw.sendall(b"GET /terminate HTTP/1.1\r\nHost: localhost\r\n\r\n")
            while raw.recv(4096):
                pass
            raw.close()
    except (ConnectionError, OSError, ssl.SSLError):
        pass


def case_8680():
    assert curl("/") == b"page"
    assert curl("/route") == b"route"
    cookies = curl("/cookie", headers=True)
    assert cookies.count(b"Set-Cookie:") == 2
    assert b"first=one" in cookies and b"second=two; Path=/" in cookies
    assert curl("/stream") == b"bodyfirstsecond"
    large = response(b"GET /large HTTP/1.1\r\nHost: localhost\r\n\r\n")
    assert len(body(large)) == 1048576 and set(body(large)) == {0}
    payload = bytes((index % 251 for index in range(1048576)))
    request = (b"POST /echo HTTP/1.1\r\nHost: localhost\r\nContent-Length: 1048576\r\n\r\n" + payload)
    echoed = body(response(request))
    assert len(echoed) == len(payload)
    assert hashlib.sha256(echoed).digest() == hashlib.sha256(payload).digest()
    terminate()


def s_client(flag):
    command = ["/usr/bin/openssl", "s_client", "-connect", f"127.0.0.1:{PORT}",
               "-servername", "localhost", "-CAfile", CERT, flag, "-quiet"]
    return subprocess.run(command, input=b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n",
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)


def case_8682():
    old = s_client("-tls1_1")
    assert b"HTTP/1.1" not in old.stdout
    twelve = s_client("-tls1_2")
    thirteen = s_client("-tls1_3")
    assert twelve.returncode == 0 and b"\r\n\r\npage" in twelve.stdout
    assert thirteen.returncode == 0 and b"\r\n\r\npage" in thirteen.stdout
    terminate()


def wait_closed(peer, deadline):
    peer.setblocking(False)
    while time.monotonic() < deadline:
        ready, _, _ = select.select([peer], [], [], max(0, deadline - time.monotonic()))
        if not ready:
            continue
        try:
            if peer.recv(1) == b"":
                return True
        except (ConnectionResetError, ssl.SSLError, OSError):
            return True
    return False


def stalled_handshakes():
    stalled = [socket.create_connection(ADDRESS, timeout=2) for _ in range(3)]
    assert b"\r\n\r\npage" in response(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
    deadline = time.monotonic() + 2
    assert all(wait_closed(peer, deadline) for peer in stalled)
    for peer in stalled:
        peer.close()


def non_tls_clients():
    for message in (b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n", b"not a TLS record"):
        peer = socket.create_connection(ADDRESS, timeout=2)
        peer.sendall(message)
        assert wait_closed(peer, time.monotonic() + 2)
        peer.close()
    assert b"\r\n\r\npage" in response(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")


def quiet_departures():
    for _ in range(4):
        peer = connect()
        peer.sendall(b"GET /quiet HTTP/1.1\r\nHost: localhost\r\n\r\n")
        received = bytearray()
        while b"\r\n\r\n" not in received:
            received.extend(peer.recv(4096))
        peer.close()
    deadline = time.monotonic() + 2
    while True:
        try:
            assert b"\r\n\r\npage" in response(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
            return
        except (ConnectionError, OSError, ssl.SSLError):
            if time.monotonic() >= deadline:
                raise


def flooding_stream():
    peer = connect()
    peer.sendall(b"GET /quiet HTTP/1.1\r\nHost: localhost\r\n\r\n")
    received = bytearray()
    while b"\r\n\r\n" not in received:
        received.extend(peer.recv(4096))
    stopped = threading.Event()

    def flood():
        block = b"x" * 65536
        while not stopped.is_set():
            try:
                peer.sendall(block)
            except (OSError, ssl.SSLError):
                return

    thread = threading.Thread(target=flood)
    thread.start()
    try:
        assert b"\r\n\r\npage" in response(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
    finally:
        stopped.set()
        peer.close()
        thread.join(timeout=2)


def early_answers():
    tail = b"z" * (3 * 1024 * 1024)
    requests = [
        (b"POST /echo HTTP/1.1\r\nHost: localhost\r\nContent-Length: 20971520\r\n\r\n", b" 413 "),
        (b"POST /echo HTTP/1.1\r\nHost: localhost\r\nTransfer-Encoding: chunked\r\n\r\n", b" 501 "),
        (b"GET / HTTP/1.1\nHost: localhost\r\n\r\n", b" 400 "),
        (b"GET / HTTP/9.9\r\nHost: localhost\r\n\r\n", b" 400 "),
        (b"GET / HTTP/1.1\r\nX: " + b"h" * 9000 + b"\r\n\r\n", b" 431 "),
    ]
    for head, status in requests:
        peer = connect(timeout=5)
        try:
            peer.sendall(head + tail)
        except (BrokenPipeError, ssl.SSLError):
            pass
        answer = bytearray()
        try:
            while status not in answer:
                part = peer.recv(65536)
                if not part:
                    break
                answer.extend(part)
        except ssl.SSLError:
            pass
        peer.close()
        assert status in answer, (status, bytes(answer[:100]))


def write_timeout_and_departure():
    raw = socket.socket()
    raw.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1024)
    raw.settimeout(3)
    raw.connect(ADDRESS)
    slow = context().wrap_socket(raw, server_hostname="localhost")
    slow.sendall(b"GET /timeout-stream HTTP/1.1\r\nHost: localhost\r\n\r\n")
    assert b"\r\n\r\npage" in response(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
    assert b"\r\n\r\ndelayed" in response(b"GET /delay HTTP/1.1\r\nHost: localhost\r\n\r\n")
    slow.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
    closed = False
    while True:
        try:
            part = slow.recv(65536)
        except (ConnectionResetError, ssl.SSLError, OSError):
            closed = True
            break
        if not part:
            closed = True
            break
    slow.close()
    assert closed

    gone = connect()
    linger = struct.pack("ii", 1, 0)
    gone.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, linger)
    gone.sendall(b"GET /large HTTP/1.1\r\nHost: localhost\r\n\r\n")
    gone.close()
    assert b"\r\n\r\npage" in response(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")


def case_8683():
    stalled_handshakes()
    non_tls_clients()
    quiet_departures()
    flooding_stream()
    early_answers()
    write_timeout_and_departure()
    waiting = connect()
    waiting.sendall(b"GET /quiet HTTP/1.1\r\nHost: localhost\r\n\r\n")
    head = bytearray()
    while b"\r\n\r\n" not in head:
        head.extend(waiting.recv(4096))
    terminate()
    waiting.close()


def case_8684():
    raw = socket.create_connection(ADDRESS, timeout=2)
    raw.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
    answer = bytearray()
    while True:
        part = raw.recv(4096)
        if not part:
            break
        answer.extend(part)
    raw.close()
    assert b"\r\n\r\npage" in answer
    terminate(tls=False)


def server_kilobytes():
    owner = subprocess.run(["/usr/sbin/lsof", "-nP", "-t", f"-iTCP:{PORT}", "-sTCP:LISTEN"],
                           stdout=subprocess.PIPE, check=True).stdout.split()
    # Not ps: an agent's sandbox refuses to start it. rusage_info_v0 is a
    # 16-byte identifier and then 64-bit counters; the seventh is the resident size.
    usage = (ctypes.c_uint64 * 32)()
    libproc = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    if libproc.proc_pid_rusage(int(owner[0]), 0, usage) != 0:
        raise OSError(ctypes.get_errno(), "proc_pid_rusage")
    return usage[8] // 1024


def plain_page():
    raw = socket.create_connection(ADDRESS, timeout=5)
    raw.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
    while raw.recv(4096):
        pass
    # A reset leaves no TIME_WAIT entry, so repeated runs keep their ports.
    raw.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    raw.close()


def case_8613():
    for _ in range(500):
        plain_page()
    before = server_kilobytes()
    for _ in range(1500):
        plain_page()
    grown = server_kilobytes() - before
    # Bug 027 kept 544 KB a request: about 800 MB here.
    assert grown < 100 * 1024, f"server grew by {grown} KB in 1500 requests"
    terminate(tls=False)


try:
    globals()[f"case_{MODE}"]()
except Exception as error:
    print(f"{MODE}: {error!r}", file=sys.stderr)
    terminate(MODE not in ("8613", "8684"))
    raise
print("ok")
