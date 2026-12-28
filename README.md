# Data Conditioning Service

CSV data conditioning: schema validation, enrichment from internal services, and quarantine of invalid rows.

## Components

- **Library** (`src/data_conditioning/`): Pure Python library exposing `condition_csv()`
- **Service** (`service/`): FastAPI web service with LDAP authentication

## Quick Start

```bash
pip install -e .
```

### Library usage

```python
from data_conditioning import condition_csv, ColumnSpec, EnrichmentConfig

specs = [
    ColumnSpec(name="id", type="int", required=True),
    ColumnSpec(name="name", type="str", required=True),
]

enrich = EnrichmentConfig(
    join_column="id",
    field_mapping={"external_name": "full_name"},
)

result = condition_csv(csv_content, specs, enrich)
print(f"Valid: {result.stats['valid_rows']}, Quarantined: {result.stats['quarantined_rows']}")
```

### Web service

```bash
uvicorn service.app:app --reload
```

API endpoints:
- `POST /condition` — synchronous conditioning (files under 10 MB)
- `POST /condition/async` — asynchronous conditioning (files over 10 MB)
- `GET /jobs/{job_id}` — poll async job status

All endpoints require LDAP authentication via Basic auth header.

## Configuration

See `.env.example` for required environment variables:
- Conjur OSS credentials for enrichment service authentication
- Enrichment service URL
- LDAP server configuration

## Documentation

- [GLOSSARY.md](GLOSSARY.md) — Domain terminology
- [ADR-0001](docs/adr/0001-in-memory-job-storage.md) — In-memory job storage decision
- [ADR-0002](docs/adr/0002-functional-api-design.md) — Functional API design decision
