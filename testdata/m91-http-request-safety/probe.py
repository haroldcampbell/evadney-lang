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
marker = root / "handled"
host = "hOsT: example.TEST:8080"
origin = "oRiGiN: https://example.test:8080"
fetch = "sEc-FeTcH-sItE: "


def check(method, headers, reason=None):
    if marker.exists():
        marker.unlink()
    lines = [method + " / HTTP/1.1", *headers, "Content-Length: 0", "", ""]
    with socket.create_connection(("127.0.0.1", int(port)), timeout=3) as sock:
        sock.sendall("\r\n".join(lines).encode("ascii"))
        with sock.makefile("rb") as stream:
            response = stream.read()
    fields, body = response.split(b"\r\n\r\n", 1)
    status = int(fields.split()[1])
    assert marker.exists() == (reason is None), (method, headers, "handler marker")
    assert status == (200 if reason is None else 403), (headers, status)
    if method == "HEAD":
        assert not body
    elif reason:
        assert reason.encode() in body and len(body) < 100, (headers, body)
    else:
        assert body == b"ok"
    if reason:
        assert b"content-type: text/plain" in fields.lower().split(b"\r\n")


def cases():
    if mode == "9101":
        for method in ("GET", "HEAD", "OPTIONS", "POST", "PATCH"):
            for headers in ([], [host, host], ["Host: changed.test"], ["Host: example.test:8081"]):
                check(method, headers, "Host")
            check(method, [host])
    elif mode == "9102":
        for method in ("GET", "HEAD", "OPTIONS"):
            check(method, [host, fetch + "cross-site", "Origin: null"])
    elif mode == "9103":
        for method in ("POST", "DELETE"):
            for value in ("same-origin", "none"):
                check(method, [host, fetch + value, "Origin: null"])
            for value in ("cross-site", "same-site", "", "Same-Origin", "unknown"):
                check(method, [host, fetch + value, origin], "Sec-Fetch-Site")
    elif mode == "9104":
        check("POST", [host, origin])
        check("POST", ["Host: [::1]:8080", "Origin: HTTP://[::1]:8080"])
        for value in ("null", "", "https:/example.test:8080", "https://other.test:8080",
                      "https://example.test", "https://user@example.test:8080",
                      "https://example.test:8080/", "https://example.test:8080?x",
                      "https://example.test:8080#x", "https://[::1", "https://example.test:no"):
            check("POST", [host, "Origin: " + value], "Origin")
        check("POST", ["Host: example.test", "Origin: https://example.test:443"], "Origin")
    elif mode == "9105":
        check("POST", [host])
        check("PUT", [host])
    elif mode == "9106":
        trusted = "Origin: https://admin.EXAMPLE.test"
        check("POST", [host, trusted])
        check("POST", [host, fetch + "cross-site", trusted])
        check("POST", ["Host: unknown.test", trusted], "Host")
        for value in ("http://admin.example.test", "https://admin.example.test:443",
                      "https://admin.example.test/", "https://changed.test"):
            check("POST", [host, "Origin: " + value], "Origin")
    elif mode == "9107":
        for headers, reason in (([fetch + "none", "Sec-Fetch-Site: none"], "Sec-Fetch-Site"),
                                ([origin, "Origin: null", fetch + "same-origin"], "Origin")):
            check("POST", [host, *headers], reason)
            for method in ("GET", "HEAD", "OPTIONS"):
                check(method, [host, *headers])
    elif mode == "empty":
        for method in ("GET", "HEAD", "POST", "OPTIONS"):
            check(method, [host], "Host")
    else:
        raise ValueError(mode)


deadline = time.monotonic() + 4
pid_file = root / "server.pid"
while not pid_file.exists():
    assert time.monotonic() < deadline, "missing server pid"
    time.sleep(0.01)
try:
    while True:
        try:
            with socket.create_connection(("127.0.0.1", int(port)), timeout=0.1):
                break
        except ConnectionRefusedError:
            assert time.monotonic() < deadline, "listener did not start"
            time.sleep(0.01)
    cases()
    print("ok")
finally:
    os.kill(int(pid_file.read_text()), signal.SIGTERM)
    pid_file.unlink()
