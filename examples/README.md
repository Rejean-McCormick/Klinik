# Synthetic example corpus

All data, identities, prices, sites, diseases and tests in this directory are fictional. They express no clinical estimate. Digests consisting of `a` are syntactic placeholders, **not verified artifact fingerprints**. They must be rejected for real admission without corresponding verified objects.

`index.json` associates each example with its definition in `contracts/domain.schema.json`. Examples cover isolated objects; they do not constitute a fully populated application database (notably referenced order and subject). The validator checks their shape, not nonexistent global referential integrity.

The binary probability oracle uses prevalence 0.10, sensitivity 0.80 and specificity 0.90 exclusively for arithmetic purposes. It is unsuitable for clinical use. The absence of an interval and calibration in this example is explicit.

Negative cases are constructed by the validator: unexpected property, out-of-range probability, score presented as probability and unknown observation with a value. Identity, temporal, unit and permission checks require the application tests described in the chapters.
