# lra

Official artifact: `org.eclipse.microprofile.lra:microprofile-lra-tck:2.0.2`.
Guiced runtime: `com.guicedee:rest:2.7.0`. Engine: junit4.

Selection: All inventoried concrete test classes, including nested and inherited tests.

Run through `python scripts/run_tcks.py --suite lra` after the root setup steps.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.

Standalone LRA support is a product gap: Guiced ships no LRA API, coordinator or participant integration. See the [gap record](../reports/lra-2.0.2-standalone-gap.md).
