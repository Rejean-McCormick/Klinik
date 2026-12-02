# Structured contracts v0.2.0

- `domain.schema.json`: 107 definitions of types, objects and commands under `$defs`.
- `openapi.json`: 80 target operations in OpenAPI 3.1.0; relative references to the domain schema.

To validate an object, explicitly select its definition, for example `#/$defs/Observation`. The domain document root is a catalog of definitions, not a resource schema that automatically validates every payload. Adapters and the backend must use a complete JSON Schema Draft 2020-12 validator and application checks.

## Structural guarantees

DTOs are closed (`additionalProperties: false`). Types, required fields, enums, probability bounds, identifier shapes, date formats and observation/hypothesis branches are described. Dates and identifiers require a validator configured to check formats. Version/digest references must then be resolved and verified.

## Mandatory semantic checks

The schema does not prove patient identity, permission, temporal consistency, tenant, reference existence, source usage rights, appropriate unit, model applicability, calibration, ordering of interval bounds, sample compatibility, receipt authenticity or clinical validity.

Examples of additional checks: interval.low <= interval.high; slot.start < slot.end; consistent validity dates; sensitivity/specificity/prevalence within [0,1]; nonnegative likelihood ratio; existing protocol members and entry; valid transitions; adequate qualification references according to intended_use; no synthetic content admitted for clinical_advisory/clinical_execution.

A clinical command must not be authorized merely because its JSON is valid. Domain, freshness, authorization and admission guards are cumulative.

## Coverage

This initial contract is precise enough to build the core and its reference workflows. It is not an implementation of every administrative operation, FHIR profile, institutional endpoint or kOA contract. Chapters 13, 14 and 25 describe extensions and boundaries. Any public extension must have its contract and tests before being announced as available.

## Reproduction

`python tools/build_contracts.py` from the root recreates both files and examples from the documentation generator. `python tools/validate_reference.py` performs the documented local checks. This limited dependency-free validator is not a substitute for a complete OpenAPI, FHIR or Kristal validator.

## Extensions 0.2

`tools/contract_extensions.py` is called by the main generator. It defines catalogs, workflows, grouped results, care plans and follow-up tasks. `traceability.json` links the 32 requirements to their contracts and scenarios. Policy objects reference versioned artifacts; their body and admission are checked by the engines, not the DTO alone.

`Plan.comparisons`, `cost_snapshot_refs`, `computed_at` and `valid_until` are optional when reading old outputs; they are semantically required for any newly computed economic comparison. A result without these fields is not usable as a complete economic ranking. Empty observation lists in a batch, panel cycles, cross-tenant references, invalid time bounds and unadmitted policies are rejected by application guards.
