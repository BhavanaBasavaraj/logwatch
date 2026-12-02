#!/bin/sh
# Create LogWatch's Kafka topics. Safe to re-run: --if-not-exists skips a
# topic that already exists.
#
# --if-not-exists does NOT change an existing topic. Partition count is
# fixed at creation in practice: adding partitions later moves keys to
# different partitions. A change of partitioning means a new topic (.v2).
set -eu
cd "$(dirname "$0")/.."

topics() {
  docker compose exec -T kafka /opt/kafka/bin/kafka-topics.sh \
    --bootstrap-server localhost:9092 "$@"
}

# Spans from the Collector, keyed by trace ID. 3 partitions = up to 3
# consumers in one group. 7 days retention = the replay window (ADR 2).
topics --create --if-not-exists --topic logwatch.otel.traces.v1 \
  --partitions 3 --replication-factor 1 \
  --config retention.ms=604800000

# Messages the consumer could not process. Low volume, order irrelevant,
# kept longer (30 days) so failures can be inspected and replayed.
topics --create --if-not-exists --topic logwatch.dlq.v1 \
  --partitions 1 --replication-factor 1 \
  --config retention.ms=2592000000

topics --describe --topic logwatch.otel.traces.v1
topics --describe --topic logwatch.dlq.v1
