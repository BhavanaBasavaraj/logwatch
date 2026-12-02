"""Summarise records read from logwatch.otel.traces.v1.

Pipe the console consumer into it, with partition, offset and key printed:

  docker compose exec -T kafka /opt/kafka/bin/kafka-console-consumer.sh \
    --bootstrap-server localhost:9092 --topic logwatch.otel.traces.v1 \
    --from-beginning --timeout-ms 10000 \
    --formatter-property print.partition=true \
    --formatter-property print.offset=true \
    --formatter-property print.key=true | python3 scripts/peek_traces.py

For each record it prints where the record is, its key, and every span
inside it with the span's own trace ID, so you can check the key matches.
Standard library only.
"""
import json
import sys

records = 0
for line in sys.stdin:
    if not line.startswith("Partition:"):
        continue  # tool notices, not records
    try:
        partition, offset, key, value = line.rstrip("\n").split("\t", 3)
    except ValueError:
        print(f"unexpected line shape: {line[:80]!r}")
        continue
    records += 1
    print(f"{partition}  {offset}  key={key}")
    try:
        data = json.loads(value)
    except json.JSONDecodeError as exc:
        print(f"    value is not JSON: {exc}")
        continue
    for rs in data.get("resourceSpans", []):
        attrs = {a["key"]: a["value"] for a in rs.get("resource", {}).get("attributes", [])}
        service = attrs.get("service.name", {}).get("stringValue", "?")
        for ss in rs.get("scopeSpans", []):
            for span in ss.get("spans", []):
                trace_id = span.get("traceId", "")
                match = "matches key" if trace_id == key else "DIFFERENT from key"
                print(f"    {service:<20} {span.get('name', '')!r:<26} {trace_id} ({match})")
print(f"{records} record(s)")
