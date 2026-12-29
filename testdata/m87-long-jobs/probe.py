import ctypes
import http.server
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading

# Resolve the ev that started this probe, including a scratch installation.
lib = ctypes.CDLL("/usr/lib/libproc.dylib")
path = ctypes.create_string_buffer(4096)
assert lib.proc_pidpath(os.getppid(), path, len(path)) > 0
ev = os.fsdecode(path.value)
case = sys.argv[1]
token = b'Bearer "\\' + secrets.token_hex(16).encode()
env = {"EV_CAPABILITIES": "network,process.exec", "TMPDIR": "/dev/null"}
received = []
arrived = threading.Event()
release = threading.Event()


class Server(http.server.BaseHTTPRequestHandler):
    def handle_request(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        received.append((self.headers.get_all("Authorization"), body, self.headers))
        if self.path == "/hold":
            arrived.set()
            release.wait(8)
        if self.path == "/fail":
            return
        self.send_response(302 if self.path == "/redirect" else 200)
        if self.path == "/redirect":
            self.send_header("Location", "/followed")
        self.end_headers()
        self.wfile.write(b"OK")

    do_GET = do_POST = do_PATCH = do_PUT = handle_request

    def log_message(self, *args):
        pass


def live_arguments(pid):
    children = (ctypes.c_int * 32)()
    n = lib.proc_listchildpids(pid, children, ctypes.sizeof(children))
    if n > 0:
        for child in children:
            if child and lib.proc_pidpath(child, path, len(path)) > 0 and path.value == b"/usr/bin/curl":
                # Darwin KERN_PROCARGS2 includes argc, executable, argv and envp.
                import errno
                libc = ctypes.CDLL(None, use_errno=True)
                mib = (ctypes.c_int * 3)(1, 49, child)
                buffer = ctypes.create_string_buffer(262144)
                size = ctypes.c_size_t(len(buffer))
                if libc.sysctl(mib, 3, buffer, ctypes.byref(size), None, 0) == 0:
                    data = buffer.raw[:size.value]
                    assert b"--config\0-\0" in data and token not in data
                    assert b"private request body" not in data
                    return
                assert ctypes.get_errno() in (errno.EPERM, errno.EACCES)
                try:
                    result = subprocess.run(["/bin/ps", "eww", "-p", str(child), "-o", "command="],
                                            capture_output=True)
                except PermissionError:
                    print("8702: live curl identified; sandbox denied argv/environment inspection")
                    return
                assert result.returncode == 0 and b"--config -" in result.stdout
                assert token not in result.stdout and b"private request body" not in result.stdout
                return
    raise AssertionError("no live curl child")


with http.server.HTTPServer(("127.0.0.1", 0), Server) as server:
    base = "http://127.0.0.1:" + str(server.server_port)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
    thread.start()

    def fetch(mode="plain", method="GET", url=None, auth=token, expect=b"200 OK"):
        with subprocess.Popen([ev, "run", "client.evb", "--", mode, url or base, method],
                              env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
            if mode == "private" and url.endswith("/hold"):
                child.stdin.write(auth)
                child.stdin.close()
                child.stdin = None
                try:
                    assert arrived.wait(5)
                    live_arguments(child.pid)
                finally:
                    release.set()
                auth = None
            out, err = child.communicate(auth, timeout=10)
        assert token not in out + err
        assert child.returncode == 0 and out == expect + b"0\n", (mode, child.returncode, out, err)

    try:
        if case == "8701":
            fetch()
            assert received[0][0] == [token.decode()]
        elif case == "8702":
            Path("config.json").write_text(json.dumps(dict(scopes=["network", "process.exec"], maxEvents=100,
                                                          output=str(Path("trace.json").resolve()))))
            env["EV_SCOPE_TRACE_CONFIG"] = str(Path("config.json").resolve())
            fetch("private", "POST", base + "/hold")
            trace_path = Path("trace.json")
            first_trace = trace_path.read_bytes()
            assert json.loads(first_trace)["events"]
            trace_path.unlink()
            fetch("private", "POST", base + "/fail", expect=b"transport")
            assert received[0][:2] == ([token.decode()], b"private request body")
            trace = trace_path.read_bytes()
            assert json.loads(trace)["events"]
            trace += first_trace
            assert token[-32:] not in trace and b"private request body" not in trace
        elif case == "8703":
            for host in ("localhost.evil.example", "127.0.0.1.evil.example", "127.0.0.1@evil.example",
                         "localhost:80@evil.example", "[::1].evil.example", "192.0.2.1"):
                fetch(url="http://" + host, expect=b"invalid")
            assert not received
            fetch(url=base.replace("127.0.0.1", "LoCaLhOsT"))
            fetch(url="http://[::1]:0/", expect=b"transport")
            fetch(url="https://127.0.0.1:0/", expect=b"transport")
        elif case == "8704":
            fetch("redirects", url=base + "/redirect", expect=b"invalid")
            fetch(url=base + "/redirect", expect=b"302 OK")
            assert len(received) == 1
        elif case == "8705":
            for value in [bytes([i]) for i in (*range(32), 127, 255)] + [b"x" * 4097, b" ", b" x", b"x "]:
                fetch(auth=value, expect=b"invalid")
            fetch("header", expect=b"invalid")
            assert not received
            fetch(auth=b"x" * 4096)
            assert received[0][0] == ["x" * 4096]
        elif case == "8706":
            fetch("large", "POST", expect=b"invalid")
            fetch("zero", "POST", expect=b"invalid")
            fetch("body", "POST")
            assert len(received) == 1 and received[0][1] == b"@" + bytes(1 + i % 255 for i in range(1, 32768))
        elif case == "8707":
            for method in ("POST", "PUT", "PATCH"):
                fetch(method=method, auth=b"")
                fetch(method=method)
                left, right = received[-2:]
                assert left[0] is None and left[1] == right[1] == b""
                assert all(left[2].get(k) == right[2].get(k) for k in ("Content-Type", "Content-Length"))
            fetch("limit", expect=b"response-limit")
            fetch(url=base + "/redirect", auth=b"", expect=b"redirect-limit")
        else:
            raise ValueError(case)
    finally:
        release.set()
        server.shutdown()
        thread.join()
