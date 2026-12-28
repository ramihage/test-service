# ADR-0001: In-Memory Job Storage for Async Processing

## Status
Accepted

## Context
The Data Conditioning Service processes CSV files synchronously when they are under 10 MB and asynchronously when they exceed that threshold. For async processing, the service needs to store job state (status, result URLs, error information) so that clients can poll for completion.

Candidate approaches:
- **In-memory**: Job state stored in a Python dictionary or similar structure within the running process
- **Redis**: External in-memory data store, standard for job queues
- **Database**: Persistent storage via SQL or NoSQL
- **File system**: Jobs stored as files on disk

The service is designed for lightweight CSV workloads — small to medium files, infrequent restarts, internal use only.

## Decision
Use in-memory storage for async job state. Job status and results are kept in a process-local dictionary. Jobs are lost on service restart.

## Consequences

**Easier:**
- No external dependencies (Redis, database) to deploy or operate
- Minimal latency for job status lookups
- Simple implementation — just a dictionary with TTL cleanup
- Fits the lightweight use case: small files, internal service, infrequent restarts

**Harder:**
- Jobs are lost if the service restarts — clients must resubmit
- No horizontal scaling — each instance has its own job state
- No persistence across deployments

**Neutral:**
- Acceptable trade-off given the lightweight, internal-only, small-file use case
- Can be replaced with Redis later if requirements change
