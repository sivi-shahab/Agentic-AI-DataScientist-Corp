---
name: neon-streaming
description: In-house Kafka/Flink streaming playbook for real-time scoring features in an air-gapped bank - exactly-once producer/consumer settings, durable idempotent sinks, internal Schema Registry with BACKWARD compatibility, Flink event-time/watermarks/checkpoints with the current KafkaSource/KafkaSink API, PII rules for keys and logs, and operations (DLQ, lag). Use for ml-engineer online feature pipelines and scoring event streams.
---

# Neon streaming (Kafka + Flink, on-prem)

Corrects known anti-patterns in the community `streaming-data` skill (kept as library only).
Brokers, Schema Registry, Flink cluster and checkpoint storage are all internal; no Confluent Cloud or public object
storage. Client libraries (`confluent-kafka`, `apache-flink`) come from the internal mirror.

## 1. Kafka exactly-once
| Side | Setting |
|---|---|
| Producer | `enable.idempotence=true`, `acks=all`, `transactional.id=<service>-<instance>` (unique per instance), `max.in.flight.requests.per.connection<=5` |
| Consumer | `isolation.level=read_committed`, `enable.auto.commit=false`; commit offsets inside the transaction (`send_offsets_to_transaction`) for read-process-write |
| Broker / topic | `replication.factor=3`, `min.insync.replicas=2`; transaction state log RF 3 / min ISR 2 (never lower it "for latency") |
- Exactly-once stops at Kafka. External sinks must be **durably idempotent**: upsert / unique constraint on the
  business key (e.g. `application_id_hash` + `event_ts`). Never an in-memory "processed ids" set.

## 2. Schemas
- Every topic has an Avro or Protobuf schema in the internal Schema Registry, compatibility `BACKWARD`, checked in CI
  before deploy. No schemaless JSON topics for scoring data.
- Schema changes to feature topics follow the data-contract process (`DATA_CONTRACT_PARITY`).

## 3. Flink
- Use `KafkaSource` / `KafkaSink` (`DeliveryGuarantee.EXACTLY_ONCE`, transactional id prefix); not the removed
  `FlinkKafkaConsumer`/`FlinkKafkaProducer`.
- Event time with watermarks (`forBoundedOutOfOrderness`, bound from measured lateness); allowed lateness + side
  output for late events, never silently dropped.
- State backend RocksDB; checkpoint every ~60 s, `EXACTLY_ONCE` mode, to internal storage; savepoint before every
  upgrade or rescale. Set state TTL for per-customer state.
- Online feature logic must produce the same values as the offline pipeline: parity test `<= 1e-5` on a replayed
  sample (`neon-mlops` §1). Point-in-time: a feature only uses events with `event_ts < application_ts`.

## 4. Privacy
- Message keys and partition keys use pseudonymous IDs (`cif_hash`), never NIK/phone/email/account numbers.
- No payload logging; log offsets, keys (hashed) and error codes only. DLQ topics have the same ACLs and retention
  as the source topic.

## 5. Operations
DLQ topic per consumer group with retry + backoff; alerts on consumer lag and DLQ rate; partitions >= consumers;
keys chosen for the ordering you need (per customer). Deployments of stream jobs go through GitOps after the
release gate, never `flink run` against production by the agent.
