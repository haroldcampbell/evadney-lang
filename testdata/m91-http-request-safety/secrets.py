import ctypes
import http.server
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading

lib = ctypes.CDLL("/usr/lib/libproc.dylib")
path = ctypes.create_string_buffer(4096)
assert lib.proc_pidpath(os.getppid(), path, len(path)) > 0
ev = os.fsdecode(path.value)
case = sys.argv[1]
marker = secrets.token_hex(24).encode()
env = {"EV_CAPABILITIES": "network,process.exec"}
received = []
arrived = threading.Event()
release = threading.Event()


class Server(http.server.BaseHTTPRequestHandler):
    def respond(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        received.append((self.headers, body))
        if self.path == "/hold":
            arrived.set()
            release.wait(6)
        if self.path != "/fail":
            self.send_response(200)
            self.end_headers()

    do_GET = do_POST = respond

    def log_message(self, *args):
        pass


def inspect_curl(parent):
    children = (ctypes.c_int * 32)()
    assert lib.proc_listchildpids(parent, children, ctypes.sizeof(children)) > 0
    for pid in children:
        if pid and lib.proc_pidpath(pid, path, len(path)) > 0 and path.value == b"/usr/bin/curl":
            # Darwin KERN_PROCARGS2 contains both argv and envp.
            mib = (ctypes.c_int * 3)(1, 49, pid)
            data = ctypes.create_string_buffer(262144)
            size = ctypes.c_size_t(len(data))
            if ctypes.CDLL(None).sysctl(mib, 3, data, ctypes.byref(size), None, 0) == 0:
                snapshot = data.raw[:size.value]
                assert b"--config\0-\0" in snapshot and marker not in snapshot
            else:
                result = subprocess.run(["/bin/ps", "eww", "-p", str(pid), "-o", "command="], capture_output=True)
                assert result.returncode == 0 and b"--config -" in result.stdout and marker not in result.stdout
            return
    raise AssertionError("live curl child missing")


def inspect_files():
    for item in Path.cwd().rglob("*"):
        if item.is_file():
            assert marker not in item.read_bytes(), "secret in working folder"


with http.server.HTTPServer(("127.0.0.1", 0), Server) as server:
    base = "http://127.0.0.1:" + str(server.server_port)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
    thread.start()

    def fetch(mode="single", url=None, name="X-Field", value=marker, expect=b"200"):
        with subprocess.Popen([ev, "run", "secret.evb", "--", mode, url or base, name], env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
            if url == base + "/hold":
                child.stdin.write(value)
                child.stdin.close()
                child.stdin = None
                value = None
                try:
                    assert arrived.wait(5), "request did not arrive"
                    inspect_curl(child.pid)
                    inspect_files()
                finally:
                    release.set()
            out, err = child.communicate(value, timeout=12)
        assert marker not in out + err
        assert child.returncode == 0 and out == expect + b"0\n", "unexpected client outcome"

    try:
        if case == "9120":
            value = b"!" + bytes(range(32, 127)) + ' café 🦊'.encode() + b'\\'
            fetch("multiple", value=value)
            fields = received[0][0]
            assert fields["X-Field"].encode("latin-1") == value
            assert fields["X-Second"] == "second" and fields["X-Visible"] == "third"
        elif case == "9121":
            trace = Path("trace.json").resolve()
            config = Path("config.json").resolve()
            config.write_text(json.dumps(dict(scopes=["network", "process.exec"], maxEvents=100, output=str(trace))))
            env["EV_SCOPE_TRACE_CONFIG"] = str(config)
            for endpoint, outcome in (("/hold", b"200"), ("/fail", b"transport")):
                fetch(url=base + endpoint, expect=outcome)
                assert received[-1][0]["X-Field"].encode() == marker
                assert json.loads(trace.read_bytes())["events"]
                inspect_files()
                trace.unlink()
        elif case == "9122":
            fetch("redirect", expect=b"invalid")
            fetch(url="http://192.0.2.1:0", expect=b"invalid")
            assert not received
            fetch(url=base.replace("127.0.0.1", "localhost"))
            fetch(url="https://127.0.0.1:0", expect=b"transport")
        elif case == "9123":
            fetch("large", expect=b"invalid")
            fetch("zero", expect=b"invalid")
            assert not received
            fetch("body")
            assert received[0][1] == bytes(1 + i % 255 for i in range(32768))
        elif case == "9124":
            for name in ("Host", "cONTENT-length", "Transfer-Encoding", "Connection", "Expect",
                         "Authorization", "Proxy-Authorization", "Cookie", "", "x:", "@file"):
                fetch(name=name, expect=b"invalid")
            for value in (b"", b" x", b"x ", b"x\ty", b"x\x7f", b"x\xff", b"x\n", b"x\0", b"x" * 4097):
                fetch(value=value, expect=b"invalid")
            fetch("overlap", expect=b"invalid")
            fetch("too-many", expect=b"invalid")
            assert not received
            fetch("limit", value=b"x" * 4096)
            assert len(received[0][0].get_all("X-Public")) == 31 and received[0][0]["X-Field"] == "x" * 4096
        elif case == "9125":
            fetch()
            fetch("both")
            assert [fields.get("Authorization") for fields, _ in received] == [None, "Bearer fixture"]
            assert all(fields["X-Field"].encode() == marker for fields, _ in received)
        elif case == "9126":
            fetch("public")
            fields, body = received[0]
            assert fields.get("X-Field") is None and len(fields.get_all("X-Public")) == 32
            assert body == bytes(32769)
        else:
            raise ValueError(case)
    finally:
        release.set()
        server.shutdown()
        thread.join()
