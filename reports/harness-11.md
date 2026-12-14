# Harness acceptance scope for issue 11

The [harness workflow](../.github/workflows/project7.yml) records the exact commands on a clean checkout.
It exercises one pinned selection per engine. Full compatibility and the remaining cases belong to the
separate matrix. Local extensions are limited to the [Arquillian adapter](../harness/README.md),
[CDI porting hooks](../cdi-lite/src/test/java/com/guicedee/tck/porting), and the
[Jakarta Inject adapter](../jakarta-inject/src/test/java/com/guicedee/tck/InjectionVerificationTest.java).
The workflow changes only a local fixture for the negative control. No upstream classes are modified.
The checked inventory establishes SHA-256 identity. It does not establish a cryptographic signer.

| Engine | Selection | Runtime |
| --- | --- | --- |
| TestNG | Config 3.1.2 ArrayConverterTest, all 138 cases | Generated Config JPMS graph with explicit CDI |
| JUnit 4 | Jakarta Inject 2.0.2 adapter, all 61 cases | Generated Jakarta Inject JPMS graph |
| JUnit 5 | JSON-P 2.1.1 jsonstringtests.ClientTests | JSON-P wrapper with Parsson |
| SigTest | Core 10.0.1 common annotations signature | [Approved Jakarta Annotations 2.1.1 and SHA-256](https://github.com/GuicedEE/MicroProfile-TCK/issues/21). The default matrix retains the 3.0.0 diagnostic |

Use the uploaded inventory, JVM argument files, raw XML, command log and negative-control log for the tested
revision. The seven isolation tests run on the plain Config graph. The negative control requires a failed
Maven process, the injected marker and an XML failure or error.

## Work register review

| Item | Implementation or remaining work |
| --- | --- |
| HARNESS-001 | [Archive isolation fixture](../config/src/test/java/com/guicedee/tck/isolation/ArchiveIsolationIT.java) covers overlapping deployments, resource and service visibility, redeploy and teardown. Other component lanes still need independent evidence. |
| HARNESS-002 | [Porting contract](../cdi-lite/src/test/java/com/guicedee/tck/porting/PortingContractTest.java) checks adapters. Full CDI lifecycle coverage remains in the [work register](WORK_REGISTER.md). |
| HARNESS-003 | [Web runtime work](https://github.com/GuicedEE/GuicedVertxWeb/issues/2) and [deployment protocol](../harness/src/main/java/com/guicedee/tck/DeploymentProtocol.java) cover the worker boundary. Full Servlet support is outside the scope of this evidence. |
| HARNESS-004 | [Generated module paths](../scripts/prepare_jpms.py) preserve distinct CDI and plain graphs. No classpath fallback is used for the Config isolation check. |
| HARNESS-005 | [Class deadlines](../scripts/run_classes.py) preserve incomplete work as failures. [REST Client streaming](https://github.com/GuicedEE/MicroProfile-TCK/issues/13) remains outstanding. |
| HARNESS-006 | [Discovery](../cdi-lite/src/test/java/com/guicedee/tck/porting/CdiSuiteDiscovery.java) and [scheduling](../scripts/run_classes.py) preserve the upstream selection. |
| HARNESS-007 | [Parameter resolution](../harness/src/main/java/com/guicedee/tck/CdiParameters.java) is verified by [enrichment tests](../harness/src/test/java/com/guicedee/tck/CdiParameterEnrichmentTest.java). |
