# health

Official artifact: `org.eclipse.microprofile.health:microprofile-health-tck:4.0.2`.
Guiced runtime: `guiced.net:health:2.7.0-SNAPSHOT`. Engine: testng.

Selection: All inventoried concrete test classes, including nested and inherited tests.

Run through `python scripts/run_tcks.py --suite health` after the root setup steps.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.

For the JPMS diagnostic, resolve the product modules and run the same official selection.

```sh
python scripts/prepare_jpms.py --suite health
python scripts/run_tcks.py --suite health --run-id health-jpms --jvm-args-file target/jpms-health/jvm.args
```
