import ctypes
import http.server
import os
import subprocess
import sys
import threading

lib = ctypes.CDLL("/usr/lib/libproc.dylib")
path = ctypes.create_string_buffer(4096)
assert lib.proc_pidpath(os.getppid(), path, len(path)) > 0
ev = os.fsdecode(path.value)
requests = []
case = sys.argv[1]
large_body = ((b"abc\r\nHTTP/1.1 299 Fake\r\nX: ignored\r\n\r\n" + bytes(range(256))) * 4096)[:1048573]


class Server(http.server.BaseHTTPRequestHandler):
    def respond(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        requests.append((self.command, self.headers, body))
        status = b"HTTP/1.1 200 text: HTTP/1.1 404\r\n"
        fields = b""
        payload = b"ok"
        if self.path == "/aggregate":
            self.wfile.write(b"HTTP/1.1 103 Early Hints\r\nPadding: " + b"p" * 33000 + b"\r\n\r\n")
            fields = b"More: " + b"p" * 33000 + b"\r\n"
        if self.path in ("/redirect", "/cross"):
            target = base.replace("127.0.0.1", "localhost") if self.path == "/cross" else base
            self.wfile.write(b"HTTP/1.1 302 Redirect\r\nEarlier: no\r\nLocation: " +
                             target.encode() + b"/final\r\nContent-Length: 0\r\n\r\n")
            return
        if self.path == "/final":
            self.wfile.write(b"HTTP/1.1 103 Early Hints\r\nHint: forgotten\r\n\r\n")
            fields = b"Second: 2\r\nX-Test: HTTP/1.1 999: still a value\r\nSecond: 3\r\n"
        if self.path == "/lookup":
            fields = b"Retry-After:\t 13  \t\r\nretry-after: 42\r\nEmpty:\r\n"
        if self.path == "/trailers":
            self.wfile.write(status + b"Transfer-Encoding: chunked\r\n\r\n2\r\nok\r\n0\r\nAfter: trailer\r\n\r\n")
            return
        if self.path == "/stalled":
            self.wfile.write(status + b"Padding: " + b"p" * 65536 + b"\r\nContent-Length: 1\r\n\r\n")
            self.connection.settimeout(3)
            self.rfile.read(1)
            return
        if self.path in ("/65536", "/65537", "/102500"):
            size = int(self.path[1:])
            fields = b"Padding: " + b"p" * (size - len(status + b"Padding: \r\n\r\n")) + b"\r\n"
        if self.path == "/encoding":
            fields = (b"Bad Name: discard\r\nBroken: \xff\r\nGood: caf\xc3\xa9\r\n"
                      b" continuation: ignored\r\nLast: yes\r\n")
        if self.path == "/65536" and self.headers.get("With-Body"):
            payload = large_body
        if self.command == "HEAD":
            fields += b"Content-Length: 123456\r\n"
            payload = b""
        self.wfile.write(status + fields + b"\r\n" + payload)
        if self.command == "HEAD":
            # Keep the connection open until curl finishes or the client times out.
            self.connection.settimeout(3)
            self.rfile.read(1)

    do_GET = do_HEAD = do_OPTIONS = respond


with http.server.HTTPServer(("127.0.0.1", 0), Server) as server:
    base = "http://127.0.0.1:" + str(server.server_port)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
    thread.start()

    def fetch(endpoint="/", method="GET", mode="plain", headers=()):
        result = subprocess.run([ev, "run", "headers.evb", "--", base + endpoint, method, mode, *headers],
                                env={"EV_CAPABILITIES": "network,process.exec"},
                                capture_output=True, timeout=5)
        assert result.returncode == 0 and result.stdout.endswith(b"0\n"), (result.stdout[:300], result.stderr)
        return result.stdout[:-2]

    try:
        if case == "8760":
            expected = b"200 ok\nSecond=2\nX-Test=HTTP/1.1 999: still a value\nSecond=3\n"
            assert fetch("/redirect", mode="follow") == expected
            assert fetch("/redirect", mode="signed").startswith(b"302 \nEarlier=no\nLocation=")
            assert requests[-1][1]["Authorization"] == "Bearer local-fixture" and len(requests) == 3
        elif case == "8761":
            assert fetch("/lookup") == b"200 ok\nRetry-After=13\nretry-after=42\nEmpty=\nfirst=13\nempty present\n"
        elif case == "8762":
            for name in ("hOST", "Content-LENGTH", "Transfer-ENCODING", "conNECTION", "ExPECT",
                         "aUTHORIZATION", "prOxy-Authorization", "COOKIE", "@file", "Name;", "Name:", ""):
                assert fetch(headers=(name, "value")) == b"invalid", name
            for value in ("", " \t "):
                assert fetch(headers=("Field", value)) == b"invalid"
            assert not requests
            assert fetch(headers=("user-AGENT", "one", "ACCEPT", "two", "X-API-Version", "@2026")) == b"200 ok\n"
            h = requests[0][1]
            assert [h.get_all(k) for k in ("User-Agent", "Accept", "X-API-Version")] == [["one"], ["two"], ["@2026"]]
        elif case == "8763":
            assert fetch("/65536").startswith(b"200 ok\nPadding=")
            assert fetch("/65537") == b"limit"
            assert fetch("/102500") == b"limit"
            assert fetch("/aggregate") == b"limit"
            assert fetch("/stalled", mode="maximum") == b"limit"
            assert len(large_body) == 1048573
            # Repeated, because losing part of a large response can depend on timing.
            for _ in range(20):
                combined = fetch("/65536", mode="maximum", headers=("With-Body", "yes"))
                assert combined.startswith(b"200 " + large_body + b"\nPadding=")
            assert fetch("/trailers") == b"200 ok\nTransfer-Encoding=chunked\n"
        elif case == "8764":
            assert fetch("/encoding") == "200 ok\nGood=café\nLast=yes\n".encode()
        elif case == "8765":
            assert fetch(method="HEAD", mode="body") == b"invalid" and not requests
            assert fetch("/redirect", "HEAD", "follow") == (b"200 \nSecond=2\nX-Test=HTTP/1.1 999: still a value\n"
                                                          b"Second=3\nContent-Length=123456\n")
            assert [r[0] for r in requests] == ["HEAD", "HEAD"]
            assert fetch(method="OPTIONS", mode="body") == b"200 ok\n"
            assert requests[-1][0::2] == ("OPTIONS", b"payload")
        elif case == "8766":
            for name in ("X-API-Key", "User-Agent"):
                assert fetch("/cross", mode="follow", headers=(name, "private")) == b"invalid"
            assert not requests
            fetch("/cross", mode="follow", headers=("aCCept", "text/plain", "CONTENT-Type", "text/example"))
            assert len(requests) == 2 and requests[0][1]["Host"] != requests[1][1]["Host"]
            for _, h, _ in requests:
                assert h.get_all("Accept") == ["text/plain"] and h.get_all("Content-Type") == ["text/example"]
        else:
            raise ValueError(case)
    finally:
        server.shutdown()
        thread.join()
