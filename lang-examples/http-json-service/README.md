# HTTP JSON service

This package runs a bounded echo service. It requires host-granted network
authority, accepts only JSON `POST` bodies up to 256 bytes, admits at most 16
connections, and limits each response to 256 bytes. The handler has a 150 ms
deadline and the server has 300 ms to drain. The example records its parent process number before serving.
Its optional `Stop` function compares that number with `process.ParentID()`
on each poll, so killing the parent also ends the service. An unset function
leaves shutdown to the usual signals. A failing or overlong stop callback
closes the listener under the same recovery rules as a handler.

```sh
ev build -o "$out/http-json-service" ./lang-examples/http-json-service
EV_CAPABILITIES=network ev run "$out/http-json-service" -- 127.0.0.1:8080
```

The portable M6 offline gate verifies compilation and denied authority without
opening a listener. Network execution remains a host-ABI verification workload
outside that offline gate.

In a network-enabled host harness, post a value from another terminal with
`curl -X POST --data '{"value":42}' http://127.0.0.1:8080/`. Stop the service
with `SIGTERM`; it prints peak RSS metrics followed by the entry result.
Without `EV_CAPABILITIES=network`, it returns `3` without opening a socket.
The program returns `2` when the address argument is missing and `4` when the
address is invalid or the listener cannot start. Pass both a host and port;
`localhost` alone is not a valid service address for this adapter.

`http.MetricsJSON()` is part of `std.http`. Its Evadney wrapper is defined in
[`bootstrap/stdlib/http/module.ev`](../../bootstrap/stdlib/http/module.ev); the native runner
provides the process-metrics primitive.
