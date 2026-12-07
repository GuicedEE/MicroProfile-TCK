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

To verify the same selection on the full assembly, use the runtime manifest emitted by the DevelopmentSuite replay.

```sh
python scripts/prepare_jpms.py --suite health --runtime-manifest "$manifest" --runtime-repository "$repository"
python scripts/run_tcks.py --suite health --isolate-suite health --run-id health-4.0.2-frozen-jpms \
  --port-base 45500 --class-jobs 3 --jvm-args-file target/jpms-health/jvm.args
```

The frozen 101-JAR run passed all 28 selected methods across 20 classes. It covered the UP and DOWN HTTP responses, the root, liveness, readiness and startup routes, response-schema checks, and the separate sets of checks deployed by each archive. [Method results and Surefire report hashes](../reports/health-4.0.2-frozen-jpms.json)
