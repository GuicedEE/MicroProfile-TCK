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

To run against the full assembly, prepare its checksum manifest with the candidate Config JAR from the same Maven repository used to run the suite.

```sh
python scripts/prepare_jpms.py --suite config --runtime-manifest "$manifest" --runtime-repository "$repository"
python scripts/run_tcks.py --suite config --isolate-suite config --run-id config-3.1.2-verified-jpms \
  --port-base 45600 --class-jobs 4 --jvm-args-file target/jpms-config/jvm.args
```

The archive-isolation acceptance test runs separately from the official selection. After preparing the Config JPMS arguments, run this command from the repository root.

```sh
./mvnw -B -ntp -f config/pom.xml test -Dtest=ArchiveIsolationIT -Dtck.http.port=45829 \
  "-Dtck.jvm.args=@$PWD/target/jpms-config/jvm.args"
```

The 101-JAR verification run passed all 378 selected methods across 34 classes and all seven archive-isolation checks. Health also passed all 28 methods on the same runtime artifacts. [Method results and Surefire report hashes](../reports/config-3.1.2-verified-jpms.json)
