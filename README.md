# Guiced MicroProfile TCK

Official TCK modules, a diagnostic Guiced deployment adapter, and a durable baseline of failures to investigate before changing Guiced functionality.

The [approved Guiced 2.7 target manifest](reports/scope-7.1/README.md) defines the MicroProfile 7.1 and Jakarta Core Profile 10 acceptance gates.

## Coverage

The `com.guicedee.tck` reactor contains a shared harness and 27 suite modules. [matrix.json](matrix.json) pins every coordinate, version and engine. [reports/inventory.json](reports/inventory.json) records upstream JAR hashes, concrete test candidates and annotated methods. Factories and data providers determine actual invocation counts at runtime.

| Area | Modules |
| --- | --- |
| MicroProfile platform components | Config, Health, Fault Tolerance, JWT, OpenAPI, REST Client |
| Telemetry | Tracing, metrics, logs |
| Additional specifications | Context Propagation, GraphQL, Reactive Messaging, Reactive Streams Operators, LRA |
| Legacy Metrics | API, REST, optional |
| Jakarta Core prerequisites | Core integration, CDI Lite, CDI language model, REST, JSON-B, JSON-P, JSON-P pluggability, injection, annotations signatures |

The platform reference is [MicroProfile 7.1](https://microprofile.io/releases/7-1/). JWT 2.2 follows Guiced's current API. This is a diagnostic matrix, not a claim that Guiced's Jakarta API versions align with Core Profile 10. The signature check makes that mismatch visible. Jakarta REST runs the Core Profile selection of the published test artifact (see the Jakarta REST lane below); the wider artifact is a separate inventory diagnostic. CDI Lite uses the Core Profile group selection and applies the accepted upstream Java 21+ exclusion for `ManagedBeanTypesTest`. [CDI TCK challenge #485](https://github.com/jakartaee/cdi-tck/issues/485)

## Run

Use JDK 25 and Python 3.11+. CI uses Temurin 25. The repository wrapper downloads Maven 4.0.0-rc-7 and verifies the distribution SHA-256. The Python runners use the same wrapper. Maven loads the public Guiced release and snapshot repositories from the [project settings](.mvn/settings.xml). From the repository root, run the following commands (use `mvnw.cmd` on Windows).

```sh
java -version
./mvnw -v
./mvnw -B -ntp validate
python scripts/prepare_core.py
python scripts/inventory.py
python scripts/validate.py
./mvnw -B -ntp -pl harness -am install
./mvnw -B -ntp -fae test-compile
python scripts/run_tcks.py --with-cdi --jobs 2 --isolate-suite rest-client --isolate-suite cdi-lite
```

The harness installation builds infrastructure only. The final command runs the actual TCKs, continues through failures, and returns nonzero for failures, timeouts, skips or missing results. Every run uses a fresh report directory. Surefire is configured to fork per test class with a 240-second timeout, but the original REST Client run exceeded that limit. `--isolate-suite rest-client` enforces an outer process deadline for each selected class, kills that process tree on timeout, and continues through the full inventory. Other suites default to a 30-minute deadline. Timeouts remain incomplete results.

```sh
python scripts/run_tcks.py --suite config --suite health --run-id config-health
python scripts/run_tcks.py --suite jwt --port-base 19080 --run-id jwt-investigation
python scripts/run_classes.py --suite rest-client --jobs 4 --timeout 240 --run-id rest-client-classes
```

Use nonoverlapping port ranges for simultaneous runner processes. Individual suites can run with `./mvnw -f <suite>/pom.xml test` after installing the harness. A Maven `-Dtest=...` filter is an investigation tool, not a complete baseline.

Class mode derives selections from the inventory or official factory driver. For CDI Lite, the pinned TestNG engine compares the original suite, the suite with challenge #485 applied, and the generated per-class XML. The runner verifies that the challenge accounts for the entire difference and that the class suites select every remaining method. The selection manifest records the excluded methods and both suite hashes. Other official XML selections and signature suites remain protected from class filtering. Compilation happens once before read-only Surefire invocations with separate reports and ports. Separate class processes do not solve archive isolation or multi-deployment semantics within a class.

The CDI Lite JPMS lane resolves Guiced CDI and runs each deployment in its own Guiced JVM using the official group-filtered selection.

```sh
python scripts/prepare_jpms.py
python scripts/run_tcks.py --suite cdi-lite --isolate-suite cdi-lite --run-id cdi-jpms --port-base 29080 --jvm-args-file target/jpms-cdi/jvm.args
```

The Jakarta Inject lane loads the adapter from Guiced CDI. Guice reads the classpath containing the official TCK fixture so it can inject package-private members.

```sh
python scripts/prepare_jpms.py --suite jakarta-inject
python scripts/run_tcks.py --suite jakarta-inject --run-id jakarta-inject-jpms --jvm-args-file target/jpms-jakarta-inject/jvm.args
```

Each archive-worker test invocation enters a Guiced call on its own Vert.x context before Arquillian enriches the test and exits after execution. The local protocol brackets its before/after events so field injection and the test method share a request. The CDI porting adapter can suspend, resume and destroy the request context during a test.

The porting adapters delegate serialization, context lookup and EL access where possible. Proxy introspection delegates to Guiced CDI. Unsupported context lifecycle operations throw explicit errors. These are diagnostic adapters, not replacement CDI functionality. CDI method parameter resolution uses only the real BeanContainer's Lite APIs rather than supplying null arguments or requiring CDI Full metadata APIs.

The Lite/Full API boundary follows the [CDI 4.0 programmatic container access specification](https://jakarta.ee/specifications/cdi/4.0/jakarta-cdi-spec-4.0.html). Unsupported Full-only metadata operations are not treated as Lite defects.

## Optional CDI bridge

Plain Guiced has no dependency on the Guiced CDI implementation. The shared
Arquillian harness uses the CDI API only for compilation and its own tests.
The four wrappers listed in cdi-suites.json explicitly depend on the bridge.
Naming one with --suite selects that add-on runtime. An unnamed diagnostic run
omits those four and records the omission. Use --with-cdi for the full 26-suite
matrix, including mixed suites with CDI tests. No official methods are removed.
Plain diagnostics cannot establish Jakarta Core Profile compatibility.

Config, Health and standalone Jakarta REST do not add a CDI root by default.
For an optional CDI component run, use --with-cdi for both prepare_jpms.py
and run_tcks.py and supply an add-on-inclusive graph for manifest replay.
Optional component graphs use a separate target/jpms-<suite>-with-cdi directory.
Manifest replay retains all input JARs, verifies their checksums and rejects
a bridge mismatch. The standalone REST path is a startup check. The REST
signature tests still require the full replay manifest and its API artifacts.

Run the bridge checks with JDK 25 from the repository root.

    python scripts/prepare_jpms.py --suite inject
    python scripts/prepare_jpms.py --suite config
    python scripts/prepare_jpms.py --suite health
    python scripts/prepare_jpms.py --suite jakarta-rest --rest-smoke
    python scripts/prepare_jpms.py --suite config --with-cdi
    python scripts/prepare_jpms.py --suite health --with-cdi
    python scripts/prepare_jpms.py --suite jakarta-rest --rest-smoke --with-cdi
    python scripts/prepare_jpms.py --suite cdi-lite
    python scripts/check_bridge.py

The same named application starts and awaits the real injector in each graph.
Each add-on launch verifies the provider returned by CDI.current(). Plain
source builds reject both the bridge and the Jakarta CDI API on the module
path. The hosted snapshot diagnostic uses --published to warn on a transitive
API JAR, while still rejecting the bridge and checking that a resolved API
cannot supply a CDI provider. No artifacts are removed from the path.

## Evidence

- [Baseline results](reports/baseline-2026-10-23/README.md)
- [Work register](reports/WORK_REGISTER.md)
- [Execution follow-up](reports/execution-followup-2026-10-23/README.md): hosted baseline and bounded REST Client class execution.
- [CDI follow-up](reports/cdi-followup-2026-10-23/README.md): official selection proof, porting hooks, and separate classpath/JPMS results.
- Raw logs, XML, dumps, classpaths, dependency hashes and environment metadata: `target/runs/<run-id>/`.
- The TCK runner appends its suite verdict and invocation totals to the GitHub Actions job summary when `GITHUB_STEP_SUMMARY` is available. The verdict covers the selected suites and requires a passing result with recorded invocations for each suite.

For a hosted run, open the run ID in the repository's Actions tab and download its evidence from **Artifacts** when available. Use `environment.json` to identify the harness revision and reported toolchain. Use `summary.json` and each suite's `result.json` to reconcile the disposition with the retained Surefire XML, Maven logs and dependency hashes. If execution or reconciliation raises a runner exception, look for `runner-error.log` alongside that suite's existing evidence.

Retain a new baseline with completed run IDs in order; later records replace earlier records for a suite:

```sh
python scripts/record_baseline.py --run <run-id> --output reports/<baseline-name>
```

The recorder refuses an incomplete suite set. Lifecycle failures, skipped methods, unobserved classes and blocked factories are not counted as specification passes.

## Harness boundaries

See the [Arquillian deployment worker interface](harness/README.md) for the shared deployment, invocation, HTTP metadata and shutdown contract.

The Arquillian adapter starts the real Guiced runtime, exports official deployment archives, enriches test objects through its injector, and exposes HTTP metadata. It does not add replacement CDI, REST Client, JSON-B or Reactive Streams implementations.

In the prepared CDI Lite, Config and Health JPMS lanes, the archive protocol starts one Guiced JVM per deployed archive. Arquillian routes each in-container invocation to the runtime in that deployment's protocol metadata. Client tests use the deployment's own HTTP endpoint. The child places the deployment on the module path and includes its module name in Guiced discovery. A WAR contributes its classes and libraries to one deployment module. Arquillian test auxiliaries and explicit support libraries stay on the test classpath. Its working directory and runtime log are under the suite's `target/deployments/runtime-*/`.

The classpath lanes use the embedded Local protocol and load the deployment in a child module layer. The CDI adapter supports explicit destruction of application and request targets, synchronous observers fired through the bean container, and producer disposers. It releases dependents at the end of each callback. Full web.xml semantics remain open. See the [work register](reports/WORK_REGISTER.md) for diagnostic coverage.

Some upstream TCKs declare their APIs as provided dependencies. The harness supplies these test APIs, not implementations; their presence does not prove Guiced bundles them. The signature suite separately checks the annotations API version currently supplied by Guiced.

`prepare_core.py` downloads the official Core Profile distribution, verifies its pinned SHA-256 and installs its support artifacts locally. The official lane uses the published integration JAR byte for byte. [Core Profile 10.0.1 distribution](https://download.eclipse.org/jakartaee/coreprofile/10.0/jakarta-core-profile-tck-10.0.1.zip)

### Core Profile 10 integration on JPMS

The Core Profile compatibility runner opts in to the test-scoped RESTEasy client.
The standalone Jakarta REST suite uses the default Guiced runtime. The
`jakarta-rest-core-profile` profile adds the RESTEasy client to the test controller
for the Jakarta Core Profile distribution.

Run on Linux x86-64 with JDK 25. Use the Maven repository and `core-profile-10-modulepath.json` from the [DevelopmentSuite runtime replay](https://github.com/GuicedEE/DevelopmentSuite/tree/master/tools/tck-runtime). Run the commands from this checkout after installing the harness and the official TCK artifacts into that repository.

```sh
export MAVEN_ARGS="-Dmaven.repo.local=$runtime_repository -nsu"
python scripts/prepare_jpms.py --suite core-profile \
  --runtime-manifest "$replay_evidence/core-profile-10-modulepath.json" \
  --runtime-repository "$runtime_repository"
python scripts/run_tcks.py --suite core-profile --isolate-suite core-profile \
  --run-id candidate-core-profile --class-jobs 4 --port-base 45200 \
  --jvm-args-file target/jpms-core-profile/jvm.args
```

The runner checks each runtime JAR against the manifest and launches deployments with the full module path. The worker loads each application archive in a child module layer so its service providers can be found alongside the platform defaults. The Arquillian controller uses the RESTEasy client and JSON-B binding for its HTTP requests, following the example in the official distribution. The archive worker receives the product modules and the packaged test support. Its classpath excludes the controller dependencies. The run reconciles Surefire's method names against the 13 pinned integration methods and retains the raw XML under `target/runs/<run-id>/`.

### Jakarta REST lane

The `jakarta-rest` suite runs the upstream Core Profile REST selection (`CoreProfileRestTCKSuite` over the Jakarta REST TCK 3.1.5) against the product runtime on the same module path as the Core Profile lane. Reproduce it from pushed repositories only:

1. Check out DevelopmentSuite and initialize the submodules at the recorded revisions, then build and install the runtime graph from `tools/tck-runtime/core-profile-10/pom.xml` into a private Maven repository (the `tools/tck-runtime/replay.py` replay does this). Install this harness and the official TCK artifacts into the same repository. On Windows run `git config core.longpaths true` (in DevelopmentSuite, or `git -c core.longpaths=true submodule update ...`) first, because the nested submodules have paths longer than the 260 character Windows limit and the checkout fails without it.

   `replay.py` builds into one fresh repository and has no hook for a read-only repository of released third-party jars (it requires every module path jar to sit in its own repository), so a reader who keeps one runs its steps directly from the DevelopmentSuite root, with the same flags. The private repository receives the Guiced `2.9.0-SNAPSHOT` jars and Maven reads the released ones from the tail, which it never writes to:

   ```sh
   python -c "import sys; sys.path.insert(0, 'tools/tck-runtime'); import replay; replay.checkout_sources()"
   export MAVEN_ARGS="-Dmaven.repo.local=$runtime_repository -Dmaven.repo.local.tail=$released_repository -nsu"
   build="-B -ntp -s tools/native-toolchain/central-settings.xml -is tools/native-toolchain/central-settings.xml -Dmaven.test.skip=true -Dmaven.javadoc.skip=true -Dgpg.skip=true -Dspotless.skip=true -Dmaven.consumer.pom=false"
   ./mvnw $build -f GuicedEE/services/Maven/flatten-maven-plugin/pom.xml clean install
   ./mvnw $build -Pguicedee-boms clean install
   ./mvnw $build -Ptck-runtime clean install
   ```

   Then, from this checkout, `python scripts/prepare_core.py` and `./mvnw -pl harness -am install` install the official artifacts and the harness into the same private repository. These direct commands do not run the replay's signature, probe and fixture checks.
2. Resolve the runtime classpath of that graph and record it as the manifest. Maven 4 writes the reactor-built SNAPSHOTs of step 1 to `<DevelopmentSuite>/.mvn/target/project-local-repo` as well and resolves from there when asked to build a classpath, which gives `runtime_manifest.py` paths under a different repository (`--exclude com/guicedee/cdi` then misses the bridge and `prepare_jpms.py` stops at "CDI bridge on the module path must match suite requirements and --with-cdi"). Point `maven.reactor.outputRepository` at an empty directory, as `replay.py` does, so the jars resolve from the private repository (on a shell that parses `-D` arguments, such as PowerShell, quote the `-Dmdep.*` and `-Dmaven.*` arguments):

```sh
export MAVEN_ARGS="-Dmaven.repo.local=$runtime_repository -nsu"   # add -Dmaven.repo.local.tail=$released_repository if you keep one
./mvnw -f "$devsuite/tools/tck-runtime/core-profile-10/pom.xml" dependency:build-classpath \
  -Dmaven.reactor.outputRepository="$(mktemp -d)" \
  -Dmdep.includeScope=runtime -Dmdep.outputFile="$runtime_repository/core-profile-10.classpath"
python scripts/runtime_manifest.py "$runtime_repository/core-profile-10.classpath" "$runtime_repository/core-profile-10-modulepath.json"
# the plain lane has no CDI bridge on its module path
python scripts/runtime_manifest.py "$runtime_repository/core-profile-10.classpath" "$runtime_repository/plain-modulepath.json" --exclude com/guicedee/cdi
```

3. Prepare the module path and run the suite. The plain lane is the headline: it has no CDI bridge on the module path. Add `--with-cdi` to both commands, and use `core-profile-10-modulepath.json`, for the lane with the bridge; `check_launch_graph` refuses an argument file whose CDI root differs from the requested lane.

```sh
python scripts/prepare_jpms.py --suite jakarta-rest \
  --runtime-manifest "$runtime_repository/plain-modulepath.json" --runtime-repository "$runtime_repository"
python scripts/run_tcks.py --suite jakarta-rest --run-id candidate-rest --port-base 45300 \
  --jvm-args-file target/jpms-jakarta-rest/jvm.args
```

The run reconciles the invocations Surefire reports against the discovery of the upstream suite, so a class that is not applicable to Guiced REST is left out of both the same way: `matrix.json` records it under `applicability`, and `RestApplicabilityFilter` removes it from the suite run and the discovery (`SeBootstrapIT` is recorded as unsupported by design). Each run keeps its temporary directory under `target/runs/<run-id>/jakarta-rest/tmp`, and the TCK's own `cts.tmp` setting points at it.

Reading the summary: the gate is `BLOCKED` while any invocation fails or is skipped, and the skips are upstream `@Disabled` methods. Surefire's suite header declares different `tests=` and `skipped=` totals than the per-invocation records it writes for the same suite (a full run declared 1689 and 4 against 2654 and 132 records, while failures plus errors agreed), so `REPORT_COUNT_MISMATCH` is recorded; the cause is in how Surefire totals a JUnit Platform suite and is not something the harness can correct; the authoritative count is the reconciliation with the upstream discovery in `result.json` (`selection.expected` equals `selection.reported` with no missing or unexpected invocation).

The per-method statuses of a run are kept with `scripts/record_ledger.py`, which reads a run's `result.json` and writes one sorted `class#method<TAB>status` line per recorded invocation. It also compares two runs per method, which is how the plain and with-CDI lanes are shown to be identical:

```sh
python scripts/record_ledger.py target/runs/candidate-rest/jakarta-rest/result.json --out reports/jakarta-rest-3.1.5-ledger.tsv \
  --providers reports/jakarta-rest-3.1.5-providers.json
python scripts/record_ledger.py target/runs/candidate-rest/jakarta-rest/result.json \
  --compare target/runs/candidate-rest-cdi/jakarta-rest/result.json
```

Each deployment JVM ends when its context is destroyed: `ArchiveWorker` exits the ordinary way (shutdown hooks run) instead of returning from `main`, and lists any non-daemon thread the deployment left behind on its console. A fixture can leave one, as the upstream `completionstage` resource does with an executor it creates per request and never shuts down, and such a thread would otherwise keep an idle JVM alive until a garbage collection happens to find the executor unreachable, which made a teardown error ("Deployment did not stop within 35 seconds") depend on GC timing. A deployment that hangs while it is destroyed, or in a shutdown hook, still fails at the controller's 35 second limit.

The runtime graph carries no Jakarta REST client implementation: the Guiced products use Vert.x and the Guiced `rest-client`, and RESTEasy may only ever be an opt-in extra tied to the CDI add-on. A deployment that calls `ClientBuilder` therefore finds no provider, so `spec.context.server.JAXRSClientIT#applicationInjectionTest`, which builds a client inside its `Application`, fails with `Provider for jakarta.ws.rs.client.ClientBuilder cannot be found`. That is an open required-case gap, not an exclusion and not `NOT_APPLICABLE`; the open decision is whether Guiced ships its own CDI-free Vert.x-based `ClientBuilder` or the method is accepted as a gap for the submission. The RESTEasy client on the Arquillian controller's test classpath (the `jakarta-rest-core-profile` profile) is the TCK's own HTTP client and is not part of the product graph; the deployment JVMs have no RESTEasy jar. The module path is therefore the same for the controller and the deployments, and no client-specific handling remains in `prepare_jpms.py` or `ArchiveRuntime`. An earlier revision carried the RESTEasy client in the graph (2515 passed, 0 failed, 132 skipped); that result is superseded.

#### StackWalker diagnostic on JDK 25

The Core Profile 10.0.1 helper that records JSON provider calls creates a `StackWalker` without `RETAIN_CLASS_REFERENCE` and then tries to read each frame's method descriptor. Three methods stop there on JDK 25. Jakarta accepted the corresponding challenge for Core Profile 11. [Upstream correction](https://github.com/jakartaee/platform-tck/commit/9597841d73e5ad16569161a9ae5951fb0665e707) · [Challenge #2730](https://github.com/jakartaee/platform-tck/issues/2730)

To check the integration behavior with the one-line correction, run the full selection with a separate run ID and ports.

```sh
python scripts/run_tcks.py --suite core-profile --isolate-suite core-profile \
  --run-id candidate-core-profile-stackwalker --class-jobs 4 --port-base 45210 \
  --jvm-args-file target/jpms-core-profile/jvm.args --core-profile-stackwalker-diagnostic
```

The diagnostic compiles the Apache-licensed integration sources from the checksum-verified distribution into a separate local Maven artifact. The one-line change is confined to the StackWalker helper. The evidence records the official binary, source and diagnostic JAR checksums and the upstream correction. Use the official lane for acceptance evidence. The diagnostic results carry no Core Profile 10 compatibility credit.

### REST Client lane

The `rest-client` suite runs the official MicroProfile REST Client 4.0 TCK (`microprofile-rest-client-tck`, TestNG and Arquillian) against `com.guicedee:rest-client` on the same runtime graph as the Jakarta REST lane. Build and install the graph and the manifests exactly as above (the recipe in step 1 and 2), then:

```sh
# The lane with the CDI bridge carries the whole selection, so it is the one that gives the result.
python scripts/prepare_jpms.py --suite rest-client --with-cdi --port-base 45400 \
  --runtime-manifest "$runtime_repository/core-profile-10-modulepath.json" --runtime-repository "$runtime_repository"
python scripts/run_tcks.py --suite rest-client --with-cdi --isolate-suite rest-client --class-jobs 1 --class-timeout 300 \
  --run-id candidate-rest-client-cdi --port-base 45500 --jvm-args-file target/jpms-rest-client-with-cdi/jvm.args

# The plain lane, without the CDI module on the module path.
python scripts/prepare_jpms.py --suite rest-client --port-base 45400 \
  --runtime-manifest "$runtime_repository/plain-modulepath.json" --runtime-repository "$runtime_repository"
python scripts/run_tcks.py --suite rest-client --isolate-suite rest-client --class-jobs 1 --class-timeout 300 \
  --run-id candidate-rest-client --port-base 45500 --jvm-args-file target/jpms-rest-client/jvm.args
```

**The two `--port-base` values must differ.** `prepare_jpms.py` gives the fixtures the four ports from its base (WireMock, SSL, SSE and the unreachable address: 45400 to 45403 above) and writes them into `jvm.args`. `run_tcks.py` gives every test class its own Arquillian port from its base, one per class in order (45500 onward above, 62 classes). With the same value for both, the first class's deployment port is the one WireMock already listens on and that class fails with a `BindException`. Keep the two ranges apart, and keep the ports of a run free of any other process. `--with-cdi` goes on both commands, because the CDI lane's module path and `jvm.args` live in their own folder, `target/jpms-rest-client-with-cdi/`, and `run_tcks.py` reads the fixture ports from the file it is given.

The lane differs from the others in what the TCK needs around the deployment:

- **Fixtures.** The tests call an external WireMock server, an SSL server and an SSE server. `run_tcks.py` starts WireMock once for the run (`scripts/WireMockFixture.java`, launched with the suite's test classpath) and stops it afterwards. The ports are `--port-base` for WireMock, then the SSL, SSE and unreachable-address ports at the next three numbers, and the per-class Arquillian ports follow from `--port-base` as in the other lanes. `--class-jobs` stays at 1 because the stubs are shared.
- **Test classpath.** The deployment JVM adds the TCK's test libraries (Jetty, WireMock, Hamcrest and the others, resolved from `rest-client/pom.xml`) as a classpath through `tck.deployment.classpath`, because they are not Guiced modules. The RESTEasy client and the Servlet 6.1 API are left off this lane's module path: the TCK's own servers need Servlet 5, and the lane must test the Guiced client rather than a second one.
- **Leading-slash resources.** The SSL tests read `/META-INF/certificates-dir.txt` through the context class loader, which application servers accept and `ClassLoader` does not. The deployment loader of this lane tolerates the slash (`tck.deployment.leading.slash`).
- **API jar.** The MicroProfile REST Client API reaches the lane only as the Guiced Services wrapper `com.guicedee.services:microprofile-rest-client-api` (the named module `microprofile.rest.client.api`), the module `com.guicedee.rest.client` requires. The upstream jar is an automatic module in the same packages, so `rest-client/pom.xml` depends on the wrapper and excludes the upstream API from the TCK's own dependencies, and `prepare_jpms.py` stops when the upstream jar shows up on the module path or on the fixture classpath, or when the wrapper is missing.
- **Diagnostics.** `tck.deployment.logs` keeps each deployment JVM's console output under `target/jpms-rest-client/deployment-logs`, because TestNG reports a Jetty or fixture failure only as a failed assertion.

The plain lane has no CDI bridge, so the tests that inject a `@RestClient` or a `BeanManager` fail there by construction; the lane with the bridge (`--with-cdi` on both commands, with `core-profile-10-modulepath.json` and `target/jpms-rest-client-with-cdi/jvm.args`) is the one that carries the whole selection. `com.guicedee:rest-client` binds `@RestClient` injection through Guice (`MicroProfileRestClientModule`) when no container supplies the clients; with the CDI module present, that module registers each `@RegisterRestClient` interface as a synthetic `@RestClient` bean with its scope, a creator, a disposer that closes the client and the CDI interceptors of the interface, and the Guice binding steps aside (`ClientInjectionProvider`). The skipped Reactive Streams invocations are the ones that `PublisherVerification` itself skips: optional multicast requirements, rules it marks "Not verified by this TCK", and two that need a failed publisher the MicroProfile TCK does not supply.

#### REST Client scope dispositions

Two classes of the 62 are recorded in `matrix.json` as `NOT_APPLICABLE`, by the maintainer's scope decision of 29 Dec 2026: Guiced runs on Vert.x with no servlets and no HTTP session, so the CDI session and conversation scopes are intentionally not provided and no code changes for them.

| Class | Test methods | Invocations when run | Disposition |
| --- | ---: | ---: | --- |
| `cditests.HasSessionScopeTest` | 3 | 7 (1 failed, 6 skipped) | `NOT_APPLICABLE`, group `session-scope` |
| `cditests.HasConversationScopeTest` | 3 | 7 (1 failed, 6 skipped) | `NOT_APPLICABLE`, group `conversation-scope` |

They are removed from the `rest-client/pom.xml` selection and from the class run, listed with their reason in `SUMMARY.md` and `result.json`, and get no pass credit, so the selection reconciles as 60 executed classes plus 2 recorded dispositions. Nothing else is excluded: the 12 invocations that `ReactiveStreamsPublisherTckTest` skips itself stay reported as skipped, with the reason `PublisherVerification` gives.

## Change policy

During baseline establishment, edit this repository only. Guiced implementation repairs are a later phase. Do not suppress failures, introduce reference implementations to obtain green results, or treat missing reports as success. Distinguish harness defects, API-version mismatches and confirmed runtime failures.

## DevSuite and license

```sh
git submodule update --init GuicedEE/microprofile-tck
```

DevSuite pins an exact commit; the submodule tracks master. This reactor is intentionally outside ordinary DevSuite packaging profiles so a compatibility failure does not prevent collecting other results.

Apache License 2.0; see [LICENSE](LICENSE). Official TCK artifacts retain their own licenses.
