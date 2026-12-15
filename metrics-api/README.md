# metrics-api

Official artifact: `org.eclipse.microprofile.metrics:microprofile-metrics-api-tck:5.1.2`.
Guiced runtime: `guiced.net:metrics:2.7.0-SNAPSHOT`. Engine: junit4.

Selection: All inventoried concrete test classes, including nested classes and classes with inherited tests. The standard suite run checks the Maven classpath artifact against the inventory coordinate and SHA-256. Its `result.json` records expected and reported class totals, missing and unexpected classes, and the invocation records from Surefire XML. Class coverage does not establish that every parameterized invocation ran.

The matrix lists this version as `legacy-standalone`. Acceptance still requires the scope ledger's disposition, an accepted candidate revision, and evidence from its independent run.

Run through `python scripts/run_tcks.py --suite metrics-api` after the root setup steps.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.
