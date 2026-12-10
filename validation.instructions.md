---
applyTo: "app/services/validation/**"
---
Pure functions only, no database or network calls. Each returns
pass/warn/flag plus a detail string. Thresholds come from config. Every
rule needs unit tests using the three seed cases.
