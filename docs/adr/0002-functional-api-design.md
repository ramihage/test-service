# ADR-0002: Functional API Over Class-Based Design

## Status
Accepted

## Context
The Data Conditioning Service is delivered as a Python library. The library's public API needs to expose the data conditioning functionality (schema validation, enrichment, quarantine). Several API design styles were considered:

- **Functional**: A single function `condition_csv(file, schema, enrich_config) -> result`
- **Class-based**: A `DataConditioner` class with methods like `.process(file)`
- **Builder pattern**: `DataConditioner().with_schema(s).with_enrichment(e).process(file)`
- **Stream-based**: Generator/iterator interface for large files

The library is focused on a single, well-defined operation: conditioning a CSV file according to a schema and enrichment configuration.

## Decision
Expose a functional API centered on a single `condition_csv()` function. The function takes the CSV file, column specification, and enrichment configuration as parameters and returns the conditioning result.

## Consequences

**Easier:**
- Simple, stateless interface — no object lifecycle to manage
- Easy to test — pure function with clear inputs and outputs
- Minimal API surface — one function to learn and document
- Natural fit for the focused, single-operation use case

**Harder:**
- If the API grows to support multiple related operations, a class-based wrapper may be needed later
- No method chaining for progressive configuration
- State (if any) must be passed explicitly as parameters

**Neutral:**
- A class-based wrapper can be added later without breaking the functional API
- The functional core remains the simplest, most testable interface
