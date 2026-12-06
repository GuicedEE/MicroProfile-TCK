# Guiced 2.7 MicroProfile certification target

On 4 December 2026 the maintainer approved **MicroProfile 7.1 with the complete Jakarta EE Core Profile 10 TCK**, on Linux x86-64, JDK 25, with Guiced running on JPMS. The classpath lane is diagnostic. The maintainer confirmed that the standalone services and JPMS modules are in scope. Each standalone feature below has a delivery gate. This sign-off fixes the target for [scope issue #3](https://github.com/GuicedEE/MicroProfile-TCK/issues/3). Compatibility evidence and release approval come later.

## Product and inputs

The assembly under test is the **Guiced 2.7 MicroProfile runtime**. Start the Guiced injection and CDI modules with Vert.x, Web, REST, JSON representations, Config, Health, Fault Tolerance, JWT, OpenAPI, REST Client and Telemetry. The standalone configurations add the Guiced GraphQL, Metrics and Vert.x services and the LRA integration. Load the shipped providers through the product module graph. Run the official TCK client, engine and Arquillian adapter outside the product. Each acceptance run must identify its root modules, resolved JARs, providers, launcher arguments and deployment archive. The dedicated graph and packaging issues own the runnable assembly and provider verification. [Runtime graph #8](https://github.com/GuicedEE/MicroProfile-TCK/issues/8) · [Reproducible candidate](https://github.com/GuicedEE/DevelopmentSuite/issues/16)

The resolved product JAR descriptors identify the following modules. The provider owners must also demonstrate that the selected LRA coordinator and Operators engine are discoverable in the matching standalone configuration.

| Function | JPMS module names from the published JARs |
| --- | --- |
| Injection, CDI and client lifecycle | `com.guicedee.guicedinjection`, `com.guicedee.cdi`, `com.guicedee.client` |
| Vert.x, Web and REST | `com.guicedee.vertx`, `com.guicedee.vertx.web`, `com.guicedee.rest` |
| Platform components | `com.guicedee.microprofile.config`, `com.guicedee.health`, `com.guicedee.faulttolerance`, `com.guicedee.microprofile.jwt`, `com.guicedee.openapi`, `com.guicedee.rest.client`, `com.guicedee.telemetry` |
| GraphQL and Metrics | `com.guicedee.vertx.graphql`, `com.guicedee.metrics` |

| Input | Identity used to establish scope |
| --- | --- |
| Product source baseline | [DevelopmentSuite a9bb94f](https://github.com/GuicedEE/DevelopmentSuite/tree/a9bb94f2eac7550a9acd6106238524a80f218796) and its gitlinks, including [BOM 1e8a600](https://github.com/GuicedEE/BOM/tree/1e8a600e7571f709402fa3ba0517a8ea107a5589) |
| Published product inputs | [Timestamped BOM, 30 Guiced JARs and their POMs](guiced-snapshots.sha256), from the [Guiced snapshot repository](https://maven.guiced.net/snapshots/). These are the observed diagnostic inputs. The candidate freeze must lock the complete runtime and third-party graph and prove its source provenance. |
| Harness and build | [TCK c93f64f](https://github.com/GuicedEE/MicroProfile-TCK/tree/c93f64f388debc149b4343ad00c1d4e946bce06f), Maven 4.0.0-rc-7, Temurin 25.0.5.1, Ubuntu 26.04 x86-64. Use Java SE 11 source and target compatibility where the platform specification requires it of applications. [Diagnostic run 47221116675](https://github.com/GuicedEE/MicroProfile-TCK/actions/runs/47221116675) |
| Diagnostic selection | [Matrix](https://github.com/GuicedEE/MicroProfile-TCK/blob/c93f64f388debc149b4343ad00c1d4e946bce06f/matrix.json), SHA-256 `9163fdcfa703e3c093756f73bf1d5574c654b1e092ab9b7772723ecd3d96769c`. [Per-suite coordinates, hashes and discovered classes/methods](https://github.com/GuicedEE/MicroProfile-TCK/blob/c93f64f388debc149b4343ad00c1d4e946bce06f/reports/inventory.json), SHA-256 `44578cebe537e022049f7a06bc9fb11759ef76d5f493d80f6ec45b9652a9b283`. Runtime invocation totals come from the engine, including factories and data providers. |

The published 7.1 specification requires Core 10, Config 3.1, Health 4.0, Fault Tolerance 4.1, JWT 2.1, OpenAPI 4.1, REST Client 4.0 and Telemetry 2.1. The 7.2 release record allows Core 11, while the tagged requirements explicitly require the Core 10 TCK and advance JWT to 2.2, OpenAPI to 4.2 and Telemetry to 2.2. The approved target uses the 7.1 requirements throughout. Any proposal to use the Core 11 alternative needs clarification from the specification project and a separate target decision. [7.1 specification](https://download.eclipse.org/microprofile/microprofile-7.1/microprofile-spec-7.1.html) · [7.2 release record](https://projects.eclipse.org/projects/technology.microprofile/releases/microprofile-7.2) · [7.2 tagged requirements](https://github.com/microprofile/microprofile/blob/6e2f62bf90a6c8fa01179c24a9898504724b8c28/spec/src/main/asciidoc/required-apis.asciidoc)

## BOM alignment

| Target | What the candidate supplies or must demonstrate |
| --- | --- |
| Config 3.1, Health 4.0, Fault Tolerance 4.1 | The corresponding published Guiced service JARs embed API metadata for 3.1.3, 4.0.2 and 4.1.2. Exercise the target TCK patches below against those services. |
| JWT 2.1 | The Guiced JWT API wrapper embeds upstream 2.2.1. Prove the 2.1 contract with its own TCK. Retain the existing 2.2 diagnostic result independently. |
| OpenAPI 4.1, REST Client 4.0, Telemetry 2.1 | The BOM selects Guiced OpenAPI, REST Client and Telemetry. Identify the delivered specification APIs and providers on JPMS. Check the application-visible APIs, required defaults and behavior. The diagnostic REST Client wrapper also supplies a test-scoped upstream API. |
| Core 10 | The BOM selects Annotations 3.0.0, CDI 4.1.0, Interceptors 2.2.0 and REST 4.0.0. Core 10 specifies 2.1, 4.0 Lite, 2.1 and 3.1 respectively. Injection 2.0.1, JSON-B 3.0.4 and JSON-P 2.1.3 are on the targeted API lines. Resolve these differences against the delivered graph and execute signatures on the shipped APIs. |

[Candidate version properties](https://github.com/GuicedEE/BOM/blob/1e8a600e7571f709402fa3ba0517a8ea107a5589/Versioner/pom.xml) · [Core API alignment](https://github.com/GuicedEE/BOM/issues/10) · [Shipped signatures](https://github.com/GuicedEE/BOM/issues/11)

## Suite selections

The first column maps the 26 historical matrix IDs plus one newly required lane. The version column specifies the acceptance TCK unless the disposition is diagnostic. Use the existing Surefire 3.5.5 providers with TestNG 7.12.0, JUnit 4.13.2 or Jupiter 5.12.2 as identified below. CDI Lite uses TestNG 7.4.0. Preserve upstream package selections, groups, lifecycle, configuration variants, listeners and factory invocations. Changes to execution wiring and proofs of selection belong to [artifact selection #5](https://github.com/GuicedEE/MicroProfile-TCK/issues/5) and [selection validation #7](https://github.com/GuicedEE/MicroProfile-TCK/issues/7).

| Matrix ID | TCK / engine | Gate and selection |
| --- | --- | --- |
| `config` | 3.1.2 / TestNG | Platform. Run the Config TCK package and its configuration-source and converter deployments. |
| `health` | 4.0.2 / TestNG | Platform. Run all required Health deployments, including startup, readiness and liveness. |
| `fault-tolerance` | 4.1.2 / TestNG | Platform. Run the full Fault Tolerance TCK package with its required configuration. |
| `jwt` | 2.2 tests classifier / TestNG | Diagnostic on the newer Guiced API line. Preserve its historical selection and report. |
| `jwt-2.1` (new) | 2.1 tests classifier / TestNG | Platform. Load the JAR's `suites/tck-base-suite.xml`. Keep its base groups and exclusions. Full-suite EE container integrations are outside this target. |
| `openapi` | 4.1.1 / TestNG | Platform. Run the official suite. Include the Bean Validation tests when the product includes validation. Record the shipped graph before applying the upstream conditional exclusion. |
| `rest-client` | 4.0 / TestNG | Platform. Run the complete REST Client package, including asynchronous, streaming and SSE fixtures. |
| `telemetry-tracing` | 2.1 / TestNG | Platform. Run required propagation and tracing. Keep optional B3 and Jaeger results distinct under the upstream optional-tests group. |
| `telemetry-metrics` | 2.1 / TestNG | Platform. Run the separate application and runtime JVM metrics selections using their specified SDK and exporter settings. |
| `telemetry-logs` | 2.1 / TestNG | Platform. Run both the application and runtime-initialization selections in the logs TCK. Optional logging integrations do not replace either selection. |
| `core-profile` | 10.0.1 / Jupiter | Core. Run the distribution's integration tests and the component gates below. |
| `cdi-lite` | 4.0.13 / TestNG 7.4.0 | Core. Apply the 10.0.1 CDI Lite suite XML and listeners to both the CDI and Interceptors packages. Exclude the upstream cdi-full and se groups. Run the CDI and interceptor signatures against product classes. |
| `cdi-lang-model` | 4.0.13 / TestNG driver | Core. Execute the official language-model verifier through the product build-compatible extension. Require evidence that the verifier actually ran. |
| `jakarta-rest` | 3.1.5 / Jupiter | Core. Use the 10.0.1 rest-tck-suite extension and its sanctioned selection with the REST distribution, including signatures. Retain results for the broader historical selection separately. |
| `jsonb` | 3.0.4 / Jupiter | Core. Run the standalone distribution and signature checks with the shipped binding provider. |
| `jsonp` | 2.1.1 / Jupiter | Core. Run standalone and Core container configurations, including the supplied Core extension and JSON-P signatures. |
| `jsonp-pluggability` | 2.1.1 / Jupiter | Core component. Run the separate provider-pluggability module from the JSON-P distribution. |
| `jakarta-inject` | 2.0.2 distribution / JUnit 4 | Core. Execute the supplied suite factory and reconcile its generated cases. The historical Maven JAR is 2.0.1. The official 2.0.2 ZIP contains the required test JAR. |
| `annotations-signature` | 10.0.1 signature map / SigTest | Core. Use the distribution's JDK 11 signature map for Annotations 2.1 and the shipped API on JDK 25. The historical comparison JAR is 3.0.0 and the wrapper uses SigTest plugin 1.4. |
| `context-propagation` | 1.3 / TestNG | Standalone delivery. Run the official suite against the shipped executor and context providers. |
| `graphql` | 2.0 / TestNG | Standalone delivery. Run all upstream cases, including provider-generated operations, against the Guiced GraphQL endpoint. |
| `reactive-messaging` | 3.0.1 / JUnit 4 | Standalone delivery. Run the official messaging tests against Guiced's JPMS service providers. |
| `reactive-streams` | 3.0.1 / TestNG factory | Standalone delivery. Resolve the shipped Operators engine and run the official factory verification for that provider. |
| `lra` | 2.0.2 / JUnit 4 | Standalone delivery. Run the LRA TCK with Guiced participants and a disposable coordinator, including recovery and cleanup. |
| `metrics-api` | 5.1.2 / JUnit 4 | Standalone delivery. Run the legacy Metrics API TCK. |
| `metrics-rest` | 5.1.2 / JUnit 4 | Standalone delivery. Run the legacy Metrics REST TCK on the product endpoint. |
| `metrics-optional` | 5.1.2 / JUnit 4 | Selected optional standalone delivery. Exercise both REST statistics and base metrics and report the two features explicitly. |

[JWT base suite](https://github.com/microprofile/microprofile-jwt-auth/blob/2.1/tck/src/test/resources/suites/tck-base-suite.xml) · [OpenAPI TCK](https://github.com/microprofile/microprofile-open-api/blob/4.1.1/tck/README.adoc) · [Telemetry tracing](https://github.com/microprofile/microprofile-telemetry/blob/2.1/tck/tracing/README.adoc) · [Telemetry metrics](https://github.com/microprofile/microprofile-telemetry/blob/2.1/tck/metrics/README.adoc) · [Telemetry logs](https://github.com/microprofile/microprofile-telemetry/blob/2.1/tck/logs/README.adoc) · [Standalone Metrics TCK](https://github.com/microprofile/microprofile-metrics/blob/5.1.2/tck/README.adoc)

## Distribution identities and acceptance

| Upstream input | SHA-256 |
| --- | --- |
| [Jakarta Core 10.0.1](https://download.eclipse.org/jakartaee/coreprofile/10.0/jakarta-core-profile-tck-10.0.1.zip) | `0fa5ead035817dc8e408354d9a70053802383d503fe1413abb33491daba263f8` |
| [CDI 4.0.13](https://download.eclipse.org/jakartaee/cdi/4.0/cdi-tck-4.0.13-dist.zip) | `566c547e1a9c66792eefcc6feafea87ab0c0f2e3f71385bf96865359a685df00` |
| [REST 3.1.5](https://download.eclipse.org/jakartaee/restful-ws/3.1/jakarta-restful-ws-tck-3.1.5.zip) | `93bf5bd22a217fd1950026feaeec6a234c7a67137657d64a13bb56b105b0fb2e` |
| [JSON-B 3.0.4](https://download.eclipse.org/jakartaee/jsonb/3.0/jsonb-tck-3.0.4.zip) | `d6a75fb52c75c4fd5c4a71f312098dee63847528e8d3ac84b9a728dbcfba6163` |
| [JSON-P 2.1.1](https://download.eclipse.org/jakartaee/jsonp/2.1/jakarta-jsonp-tck-2.1.1.zip) | `949f203de84deffa8c7892b555918e42f1dd220ccb7b6800741ea58af62737c1` |
| [Dependency Injection 2.0.2](https://download.eclipse.org/jakartaee/dependency-injection/2.0/jakarta.inject-tck-2.0.2-bin.zip) | `23bce4317ca061c3de648566cdf65c74b57e1264d6891f366567955d6b834972` |
| [JWT 2.1 tests JAR](https://repo.maven.apache.org/maven2/org/eclipse/microprofile/jwt/microprofile-jwt-auth-tck/2.1/microprofile-jwt-auth-tck-2.1-tests.jar) | `fa4648a58beeba1ea1d4d4eb28e7d9578e7fee23fc7654b399be72c10a28886d` |

Use the component binaries and signature maps from these distributions. The Core archive's example runner contains older version overrides. The CDI distribution and Central JARs for CDI core and language-model have identical uncompressed entries but different whole-JAR hashes. Record the distribution hashes for acceptance. The Injection 2.0.2 JAR inside the published ZIP has SHA-256 `2fccb61e3203628771419bbf25fa8af0e6efcd572083a0867c42b69201f48155`.

1. Reconstruct one versioned product assembly from pinned inputs in an empty Maven repository. Record the third-party closure, effective POMs, JPMS resolution, runtime API origin and launcher. Keep the upstream TCK binaries intact.
2. Demonstrate archive isolation, CDI porting, process lifecycle and service discovery on the shipped module path. Preserve the official selections, compare discovered and executed invocations, and retain raw logs, XML and signature reports. A missing required case, timeout, unapproved exclusion or unsupported fixture keeps its gate open. [Harness acceptance](https://github.com/GuicedEE/MicroProfile-TCK/issues/11)
3. Pass the complete required platform and Core gates, including individual component signatures, on the same frozen product. Reconcile selected optional and standalone cases against their own delivery gates. Preserve historical diagnostic evidence and version identities. [26-suite reconciliation](https://github.com/GuicedEE/MicroProfile-TCK/issues/20) · [Frozen-candidate verification](https://github.com/GuicedEE/MicroProfile-TCK/issues/18)
4. Prepare the certification record from verified results with the product identity, environment and reproducer. The certification and publication issues own any external claim. [Certification record](https://github.com/GuicedEE/MicroProfile-TCK/issues/19)

To verify the observed Guiced inputs independently, save the checksum file as `guiced-snapshots.sha256` in an empty directory and run these commands. Each timestamped path resolves directly in the public repository.

```sh
set -eu
while read -r digest path; do
    mkdir -p "$(dirname "$path")"
    curl -fsSLo "$path" "https://maven.guiced.net/snapshots/$path"
done < guiced-snapshots.sha256
sha256sum -c guiced-snapshots.sha256
```
