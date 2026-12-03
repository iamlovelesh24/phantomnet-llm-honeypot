# Network Activity Safety Boundary

PhantomNet's network adapter is a **synthetic activity-to-telemetry adapter**, not a packet sniffer or production intrusion detection sensor.

## Accepted inputs

- A fixed allowlist of demonstration activity labels.
- A bounded session identifier.
- A short descriptive action label that does not contain credential-like values.
- A small metadata allowlist: source, protocol, interface, destination port, packet count, and synthetic flag.

Unknown activity labels, unsafe session identifiers, control characters, overlong action text, credential-like strings, unknown metadata keys, invalid types, and out-of-range numeric values are rejected before telemetry is written.

## Request normalization

`normalize_request_activity(method, path)` examines only the HTTP method and route path. It removes query values before classifying the route; query strings and request bodies are not recorded by this function.

## Local verification

Run:

```cmd
python -m pytest -q tests/test_network_interceptor.py
python -m py_compile network/interceptor.py
```

## Demonstration boundary

The adapter stores synthetic, normalized events in the local telemetry database. It does not sniff interfaces, capture packet payloads, collect passwords or tokens, or connect to production systems. Keep the dashboard bound to loopback unless authentication and deployment hardening are added separately.
