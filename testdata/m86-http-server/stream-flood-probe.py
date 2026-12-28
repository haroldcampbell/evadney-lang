import socket
import sys
import threading
import time
import os


port = int(sys.argv[2])
marker = sys.argv[3]


def request(path, timeout=4):
    deadline = time.monotonic() + timeout
    while True:
        try:
            client = socket.create_connection(("127.0.0.1", port), timeout)
            break
        except OSError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.01)
    client.sendall(b"GET " + path + b" HTTP/1.1\r\nHost: x\r\n\r\n")
    return client


def read_all(client):
    answer = b""
    while True:
        part = client.recv(65536)
        if not part:
            return answer
        answer += part


def wait_path(path, timeout=3):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if os.path.exists(path):
            return
        time.sleep(0.005)
    raise RuntimeError("missing marker " + path)


# Accept the competing connection first but leave it idle. The stream is then
# the newer connection, so once both become readable the server visits the
# flooding stream first; this avoids a timing race in the fairness check.
ordinary = socket.create_connection(("127.0.0.1", port), 4)
stream = request(b"/flood")
if b"Transfer-Encoding: chunked" not in stream.recv(65536):
    raise RuntimeError("no stream headers")

running = True
started = threading.Event()


def flood():
    sent = 0
    block = b"x" * 262144
    try:
        while running:
            stream.sendall(block)
            sent += len(block)
            if sent >= 4 * 1024 * 1024:
                started.set()
    except OSError:
        pass


sender = threading.Thread(target=flood)
sender.daemon = True
blocker = request(b"/block")
wait_path(marker + ".block")
sender.start()
if not started.wait(3):
    raise RuntimeError("sender did not establish a sustained flood")

problem = None
try:
    ordinary.sendall(b"GET /ok HTTP/1.1\r\nHost: x\r\n\r\n")
    answer = read_all(ordinary)
    if not answer.endswith(b"ok"):
        problem = RuntimeError("flood blocked another client: " + repr(answer[-100:]))
except Exception as error:
    problem = error
ordinary.close()
blocker.close()

running = False
try:
    stream.shutdown(socket.SHUT_RDWR)
except OSError:
    pass
stream.close()

stop = request(b"/terminate")
read_all(stop)
stop.close()
if problem is not None:
    raise problem
print("ok")
