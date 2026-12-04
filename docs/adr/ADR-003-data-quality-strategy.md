# ADR-003: Data Quality Strategy: Rules-Based Validation at Ingestion

## Status
Accepted

## Context
Quantum processes real-world retail data with intentional quality issues:
- Missing values
- Duplicate transactions
- Invalid IBAN codes
- Incorrect date formats
- Negative quantities

Need a strategy to:
- Detect quality issues early
- Apply fixes transparently
- Document all transformations
- Enable users to understand data lineage

Options considered:
- Great Expectations: Powerful but complex, steep learning curve
- Pandera: Lightweight schema validation, Python-first
- Custom validation: Simple, explicit, easy to debug

## Decision
Implement custom rules-based validation in `src/quantum/quality.py` with:
1. **Validation Rules:** Define constraints per table/column
2. **Transformations:** Apply fixes with logging
3. **Reporting:** Dashboard shows what was fixed
4. **Testing:** Integration tests verify rules are correct

## Rationale
1. **Transparency:** Each fix is documented and reversible
2. **Control:** We understand exactly what happens to data
3. **Performance:** Minimal overhead, runs in pipeline
4. **Debugging:** Easy to trace issues back to specific rules
5. **Maintenance:** Data team can add rules without code changes

## Rules Implemented
- **Dates:** Parse multiple formats (DD/MM/YYYY, ISO, Excel serial)
- **Duplicates:** Remove perfect duplicates, keep first occurrence
- **Quantities:** Reject negative quantities, flag for review
- **IBANs:** Validate checksum (Mod 97)
- **Money:** Convert strings to decimals, handle currency
- **Nulls:** Fill with 0, mean, or flag as suspicious

## Consequences
- **Positive:**
  - Clear audit trail of all transformations
  - Easy to disable/modify rules
  - Testable: each rule has unit tests
  - Runs in pipeline automatically
  
- **Negative:**
  - Rules must be maintained as data evolves
  - Might mask real issues if rules are too lenient
  - No external validation tool (custom built)

## Measurement
- Quality dashboard shows:
  - % records with issues
  - % issues fixed automatically
  - % issues flagged for review
  - Trend over time

## Future
If quality issues grow, consider Great Expectations for enterprise-grade validation.
