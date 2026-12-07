# jakarta-inject

The Core Profile gate uses the official Jakarta Inject 2.0.2 distribution with JUnit 4. `scripts/prepare_core.py` verifies the [distribution ZIP](https://download.eclipse.org/jakartaee/dependency-injection/2.0/jakarta.inject-tck-2.0.2-bin.zip) and installs its original `jakarta.inject:jakarta.inject-tck:2.0.2` JAR in the selected local Maven repository.

The adapter calls `org.atinject.tck.Tck.testsFor` with static and private injection enabled. Guice supports both, so the factory supplies 61 methods. The runner compares the reported cases against the factory output and checks the resolved TCK JAR checksum.

Run from the TCK root after the [setup steps](../README.md). Use the runtime manifest and repository from the same Core Profile assembly as the other component gates.

```sh
python scripts/prepare_jpms.py --suite jakarta-inject \
  --runtime-manifest "$replay_evidence/core-profile-10-modulepath.json" \
  --runtime-repository "$runtime_repository"
python scripts/run_tcks.py --suite jakarta-inject --run-id candidate-jakarta-inject \
  --jvm-args-file target/jpms-jakarta-inject/jvm.args
```

`factory-selection.txt`, `artifacts.json` and the Surefire XML are retained under `target/runs/<run-id>/jakarta-inject/`. The XML records the loaded TCK, Jakarta Inject API, Guice, and Guiced Injection runtime origins.

The JPMS launcher adds the original 2.0.2 JAR as the `jakarta.inject.tck` application module and registers that module for scanning. The runtime manifest lists it separately from the shipped product JARs. JUnit and the runner stay on the test classpath.

See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.
