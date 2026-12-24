# LRA 2.0.2 standalone support: product gap, 24 December 2026

Issue: [MicroProfile-TCK #16](https://github.com/GuicedEE/MicroProfile-TCK/issues/16). Scope authority: [scope-7.1](scope-7.1/README.md) lists `lra` as standalone delivery that needs Guiced participants and a disposable coordinator.

## Finding

The Guiced product does not ship an LRA integration. There is no coordinator and no participant support, so no owner repository exists.

- No file in the DevSuite checkout outside this repository (GuicedEE, JWebMP, ActivityMaster, EntityAssist) references `org.eclipse.microprofile.lra`, the `Long-Running-Action` header, a coordinator or Narayana.
- No module among the 30 Guiced JARs in [guiced-snapshots.sha256](scope-7.1/guiced-snapshots.sha256) is an LRA API, coordinator or participant provider. The GuicedEE organisation has no LRA repository. The only other tracked LRA issues are this suite's #16, #17 and #36.
- The resolved test classpath contains the official `microprofile-lra-tck-2.0.2.jar` and `com.guicedee:rest:2.8.0`. It contains no `microprofile-lra-api`, no coordinator and no participant filter or interceptor. The TCK deployments fail to load `org.eclipse.microprofile.lra.LRAResponse`.

## Runs

Local runs at TCK commit `adb8e8794c95749b7ee529ec67e745428d3e9d75`, JDK 25, `MAVEN_ARGS=-Dguiced.version=2.8.0` so that Guiced 2.8.0 from the local repository was used instead of the uncommitted 2.9.0-SNAPSHOT bump in the shared working tree. Upstream `microprofile-lra-tck-2.0.2.jar` SHA-256 `4338665fc653b9d86c470f466b1a0411b0eaa5c4a675480629a62105b5c3a99a`.

| Run ID | Command | Result | Record |
| --- | --- | --- | --- |
| `lra-16-20261224230636` | `python scripts/run_tcks.py --suite lra --port-base 31180` | 13 invocations: 0 passed, 13 failed, 0 skipped | [result](lra-2.0.2-classpath-result.json) |
| `lra-16-cdi-20261224230722` | `python scripts/run_tcks.py --suite lra --with-cdi --port-base 31280` | 13 invocations: 5 passed, 8 failed, 0 skipped | [result](lra-2.0.2-with-cdi-result.json) |

Without the CDI bridge the five `TckInvalidSignaturesTests` cases fail on `jakarta.enterprise.inject.spi.BeanContainer`. With the bridge they pass, matching the October baseline of 5 passed and 8 failed. The eight remaining failures are the classes `TckCancelOnTests`, `TckContextTests`, `TckLRATypeTests`, `TckParticipantTests`, `TckRecoveryTests`, `TckTests`, `TckUnknownStatusTests` and `TckUnknownTests`, each failing in its `@Deployment` method on the missing LRA API. Nothing ran against a coordinator, so context propagation, termination, compensation and recovery are unobserved. The five passing cases run with no LRA API, coordinator or participant implementation present, so they are not credited as evidence of LRA support.

The raw Surefire XML and Maven logs stay in the ignored `target/runs/` directories. Their SHA-256 values are in the `rawFiles` section of each result file.

## Decision needed

Standalone closeout is blocked while the gap stands. The maintainer must choose one of:

1. Commission an LRA coordinator and participant integration. This needs a named owner repository, the LRA API and a disposable coordinator, with participant context propagation, termination, compensation and recovery. The suite then reruns against it.
2. Record an out-of-scope or optional disposition for `lra` in the scope ledger, which changes the approved scope-7.1 target. Until then #16 and #36 may report only the diagnostic failure above, with no pass credit.
