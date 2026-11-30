"""Send one hand-made GenAI span to the Collector over OTLP/HTTP (JSON).

A smoke test for the transport path, independent of QueryGuard. The span
is labelled service.name=logwatch-smoke-test so it can never be mistaken
for real telemetry.

Usage: python3 scripts/send_test_span.py [endpoint]
Standard library only, so it runs without the venv.
"""
import json
import secrets
import sys
import time
import urllib.request

ENDPOINT = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:4319/v1/traces"


def attr(key, value):
    """One OTLP attribute. bool is checked before int: in Python, True is an int."""
    if isinstance(value, bool):
        v = {"boolValue": value}
    elif isinstance(value, int):
        v = {"intValue": str(value)}      # int64 travels as a string in OTLP/JSON
    elif isinstance(value, float):
        v = {"doubleValue": value}
    else:
        v = {"stringValue": str(value)}
    return {"key": key, "value": v}


trace_id = secrets.token_hex(16)          # 32 hex chars
span_id = secrets.token_hex(8)            # 16 hex chars
end_ns = time.time_ns()
start_ns = end_ns - 1_200_000_000         # pretend the call took 1.2s

payload = {
    "resourceSpans": [{
        "resource": {"attributes": [
            attr("service.name", "logwatch-smoke-test"),
            attr("deployment.environment", "local"),
        ]},
        "scopeSpans": [{
            "scope": {"name": "logwatch.smoke"},
            "spans": [{
                "traceId": trace_id,
                "spanId": span_id,
                "name": "chat gemini-3.6-flash",
                "kind": 3,                # CLIENT
                "startTimeUnixNano": str(start_ns),
                "endTimeUnixNano": str(end_ns),
                "attributes": [
                    attr("gen_ai.operation.name", "chat"),
                    attr("gen_ai.provider.name", "gcp.gemini"),
                    attr("gen_ai.request.model", "gemini-3.6-flash"),
                    attr("gen_ai.usage.input_tokens", 450),
                    attr("gen_ai.usage.output_tokens", 60),
                    attr("queryguard.cache_hit", False),
                ],
                "status": {"code": 1},    # OK
            }],
        }],
    }],
}

req = urllib.request.Request(
    ENDPOINT,
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=5) as resp:
    print(resp.status, resp.read().decode() or "(empty body)")
print("trace_id", trace_id)
