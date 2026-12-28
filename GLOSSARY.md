# Glossary

## Terms

### Data Conditioning
The process of validating, enriching, and transforming CSV data to improve its quality and usability. Encompasses schema validation, enrichment from internal services, and quarantine of invalid rows.

### Schema Validation
Verification that a CSV file conforms to an expected structure: correct column names, column order, and presence of required fields. Does not include type checking or referential integrity. The expected schema is provided by the user as a simple column specification per request.

### Column Specification
A user-provided definition of the expected CSV structure: column names, types, and required flags. Provided as a Python dict for the library API and JSON for the web API. A lightweight alternative to JSON Schema, sufficient for schema validation needs.

### Enrichment
The process of fetching additional data columns from an internal service and appending them to existing CSV rows. Credentials are retrieved from Conjur OSS. The enrichment service URL is configured via environment variable. The user specifies which CSV column to use as the query key and maps external field names to output column names. Missing enrichment data is filled with null values. Failed lookups are retried with backoff. Enrichment runs after validation: only rows that pass schema validation are enriched.

### Conjur OSS
CyberArk's open-source secrets management solution. Used by the data conditioning service to retrieve API keys and credentials for authenticating to the enrichment service. Credentials are never stored in or provided through the service API.

### Field Mapping
The user-defined correspondence between field names returned by the enrichment service and the column names in the output CSV. Allows the user to control output schema naming.

### Quarantine
The practice of isolating invalid data rows into a separate output rather than rejecting the entire file or silently dropping them. Quarantined rows are annotated with error reasons explaining why they failed validation.

### Sync/Async Threshold
The file size cutoff (10 MB) above which processing shifts from synchronous (immediate response) to asynchronous (job ID + polling) model. Job state is stored in-memory, suitable for lightweight CSV workloads.

### Functional API
The Python library exposes a function-based interface (`condition_csv`) rather than a class-based or builder-pattern API. Simple, stateless, and easy to test.
