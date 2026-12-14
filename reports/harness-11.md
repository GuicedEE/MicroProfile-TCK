# Harness acceptance scope for issue 11

The [harness workflow](../.github/workflows/project7.yml) records the exact commands on a clean checkout.
It exercises one pinned selection per engine. Full compatibility and the remaining cases belong to the
separate matrix. Local extensions are limited to the [Arquillian adapter](../harness/README.md),
[CDI porting hooks](../cdi-lite/src/test/java/com/guicedee/tck/porting), and the
[Jakarta Inject adapter](../jakarta-inject/src/test/java/com/guicedee/tck/InjectionVerificationTest.java).
The workflow changes only a local fixture for the negative control. No upstream classes are modified.
[Provenance verification](../scripts/verify_harness.py) checks the SHA-256 pins and detached OpenPGP
signatures on Config and JSON-P from Maven Central and the [Core Profile 10](https://jakarta.ee/specifications/coreprofile/10/)
and [Inject 2.0](https://jakarta.ee/specifications/dependency-injection/2.0/) distributions. The two Jakarta
ZIP signatures are historical SHA-1 signatures made in 2022 under the Specification Committee signing
subkey, expired in 2024. Only the two independently SHA-256-pinned archives use historical verification.
The key fingerprints identify the observed signers. No current trust or certification is inferred.

## Reproduction and boundaries

Replay the commands in the archived commands.yml on Temurin 25. Keep the provider manifests, module
resolution logs, JVM arguments and classpath hashes with the result. Snapshot names alone are insufficient
to replay the exact inputs. Compare hashes before reusing this evidence for a component. Only the
listed selections count toward the harness smoke. Each engine uses its upstream test classes, the
[Config 3.1](https://microprofile.io/specifications/config/3-1/) TestNG deployment, the complete upstream
Inject factory with static and private tests enabled, the [JSON-P](https://jakarta.ee/specifications/jsonp/2.1/)
Jupiter class or the unaltered Core signature map. No exclusions, replaced providers or rewritten tests
are permitted. The [reconciler](../scripts/reconcile_harness.py) compares selected names and multiplicities
against XML, refuses skips, and checks the runtime hashes. The factory is independently reconciled by class
and method in run_tcks.py. This scope does not claim complete platform conformance.

[HTTP contract](https://github.com/GuicedEE/GuicedVertxWeb/blob/e3b001bc8ed92dfebcb8752fc9674c04308215ea/src/test/java/com/guicedee/vertx/web/test/ManagedHttpListenerTest.java)
exercises isolated alpha and beta listeners on loopback. Both return 200 with independent counters,
wrong and cross-archive paths return 404, the removed listener refuses connections, and beta remains live.
The separate Arquillian fixture uses two named deployment workers, asserts distinct PIDs, classloader
and resource isolation and service identity, checks process and directory removal, and redeploys one
archive while retaining the sibling counter. These are separate listener and archive contracts.
They do not establish Servlet support. The negative control must fail Maven with the injected marker
in the XML and log and records its actual exit status.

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

## Upstream execution rules and selected inputs

* [Config TCK instructions](https://github.com/eclipse/microprofile-config/blob/3.1.2/tck/README.adoc) require TestNG with Arquillian, an explicit selection and specified environment and system properties. Compare the archived config-pom.xml with that list. The runner sets both case-sensitive string variables, the integer, boolean, dummy, ordinal and customer variables, plus the three system properties. The generated deployment arguments forward the properties. The official ArrayConverterTest class supplies its deployment. No local appender changes the test.
* The signed Inject ZIP README under “Running the TCK” requires the implementation to bootstrap a JUnit 4 suite. InjectionVerificationTest.java binds Car to Convertible, the qualified driver seat, engine and spare tire, requests static injection and passes the implementation-created car to Tck.testsFor with both optional flags true. Compare factory-selection.txt with the 61 class and method identities in result.json and raw XML. The JDK 25 run is harness evidence, not an assertion of platform qualification against the older guide.
* [JSON-P runner guide](https://github.com/jakartaee/jsonp-api/blob/2.1.1-tck/tck/tck-docs/userguide/src/main/jbake/content/using.adoc) permits individual Maven test selections and an implementation provider. The standalone Jupiter selector runs every method of the named upstream JSON string class with Parsson. It makes no container or pluggability claim.
* The Core Profile reference guide identifies CDI as the full Annotations compatibility route. This independent SigTest engine smoke uses the bundled JDK 11 common-annotations map, the package jakarta.annotation and the API approved in issue 21. See sigtest-pom.xml, sigtest.log and the complete TEST-annotations.xml. This smoke grants no CDI compatibility credit.

The evidence ZIP contains full logs, XML, manifest.json, module-resolution.log and jvm.args per applicable graph, the Inject fixture identity, and frozen Guiced snapshot JARs. Restore target/frozen-snapshots relative to an isolated Maven repository, verify snapshots.json and compare every resolved SHA-256 before treating a replay as equivalent. The release inputs remain available from their recorded coordinates. The harness and adapters are built from the recorded source revision.

## Scope and handoff for this run

The Config guide states “The TCK uses `TestNG` and `Arquillian`.” The isolation fixture now asserts
all seven environment values and all three forwarded system properties in deployed workers.
The Inject README specifies a “JUnit 4.x Test suite” bootstrapped from the implementation.
JSON-P documents “mvn verify -Dtest={singleTestExample}”. The class selector uses that Surefire
mechanism in the upstream verify lifecycle. JsonProviderIdentityTest records the service implementation and JAR in
the same invocation, separately from the three upstream methods. SigTest checks one signature map
without modifying it. Compatibility of the complete CDI suite is outside the engine smoke.
The HTTP fixture is pinned to GuicedVertxWeb master commit e3b001bc8ed92dfebcb8752fc9674c04308215ea.
No downstream production code is changed by the harness run. The remaining streaming follow-up is
[issue 13](https://github.com/GuicedEE/MicroProfile-TCK/issues/13). The release and matrix handoff
remains [issue 2](https://github.com/GuicedEE/MicroProfile-TCK/issues/2).
