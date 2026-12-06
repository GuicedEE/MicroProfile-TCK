# config

Official artifact: `org.eclipse.microprofile.config:microprofile-config-tck:3.1.2`.
Guiced runtime: `guiced.net:config:2.7.0-SNAPSHOT`. Engine: testng.

Selection: All inventoried concrete test classes, including nested and inherited tests.

Run through `python scripts/run_tcks.py --suite config` after the root setup steps.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.

For the JPMS diagnostic, resolve the product modules and run the same official selection.

```sh
python scripts/prepare_jpms.py --suite config
python scripts/run_tcks.py --suite config --run-id config-jpms --jvm-args-file target/jpms-config/jvm.args
```

The archive-isolation acceptance test runs separately from the official selection. After preparing the Config JPMS arguments, run this command from the repository root.

```sh
mvn -f config/pom.xml test -Dtest=ArchiveIsolationIT "-Dtck.jvm.args=@$PWD/target/jpms-config/jvm.args"
```
