# fault-tolerance

Official artifact: `org.eclipse.microprofile.fault-tolerance:microprofile-fault-tolerance-tck:4.1.2`.
Guiced runtime: `guiced.net:fault-tolerance:2.7.0-SNAPSHOT`. Engine: testng.

Selection: All inventoried concrete test classes, including nested and inherited tests.

Run through `python scripts/run_tcks.py --suite fault-tolerance` after the root setup steps.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.

The full-suite runner records the matrix coordinate, inventory SHA-256 and observed TCK jar under `faultToleranceInput` in `result.json`. A missing or mismatched jar makes the run unsuccessful and preserves the reported cases. Scope approval and reconciliation of TestNG invocations with the accepted upstream selection are still required for candidate acceptance.
