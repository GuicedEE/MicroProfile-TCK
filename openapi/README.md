# openapi

Official artifact: `org.eclipse.microprofile.openapi:microprofile-openapi-tck:4.1.1`.
Guiced runtime: `com.guicedee:openapi:2.7.0`. Engine: testng.

Selection: All inventoried concrete test classes, including nested and inherited tests.

Run through `python scripts/run_tcks.py --suite openapi` after the root setup steps.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.

The official suite reaches the deployment through its `test.url` property. The module sets it from `tck.http.port` (default 18080). The classpath lane cannot start the Guiced context, so run the JPMS lane, which resolves `com.guicedee.openapi` with its Guiced runtime modules and keeps the TCK on the classpath.

```sh
python scripts/prepare_jpms.py --suite openapi
python scripts/run_tcks.py --suite openapi --run-id openapi-jpms --jvm-args-file target/jpms-openapi/jvm.args
```
