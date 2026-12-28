# Jakarta REST 3.1.5 provider and response run (Core Profile 10 selection)

Runs `c-plain` (headline, no CDI bridge on the module path) and `c-cdi` (with the bridge), local runs, not CI. Windows 11 Pro 10.0.26300, Java(TM) SE Runtime Environment 25+37-LTS, Maven 4.0.0-rc-7 wrapper, Python 3.15.2.

Selection: Core Profile 10.0.1 rest-tck-suite (ee.jakarta.tck.coreprofile.rs.CoreProfileRestTCKSuite) over Jakarta REST TCK 3.1.5. The upstream discovery lists 2654 methods. `SeBootstrapIT` (7 methods) is recorded in `matrix.json` as `UNSUPPORTED_BY_DESIGN` and is removed from the suite run and from the discovery by `RestApplicabilityFilter`, so the selection is **2647 methods: 2515 passed, 0 failed, 132 skipped**. The 132 skipped methods are `@Disabled` in the upstream TCK sources. The reconciliation against the upstream discovery has 0 missing and 0 unexpected invocations. The with-CDI lane has identical per-method outcomes, so the CDI bridge is not what any of these results depend on.

Sources: rest `390f2cd3d75a282a55b3042288c817563af8df65` (built from a `git archive`; 179 unit tests, 0 failures, 3 opt-in timing tests skipped), rest jar sha256 `02c896cfb1414488e1521306c510b82dabd4d4a91b860e0289698bf3a41f2ae9`. MicroProfile-TCK `cdd7260f761faa937568ad739016bf2cccf0bca3` (from a `git archive`, no local patches). Runtime graph: the Core Profile 10 assembly of DevelopmentSuite `tools/tck-runtime/core-profile-10` at `002cbed940ca1457f687afa2608335a0d1875c10` with the uncommitted `guiced.version` 2.9.0-SNAPSHOT, recorded with `scripts/runtime_manifest.py`; the plain manifest leaves out only `com/guicedee/cdi`. See the README section "Jakarta REST lane" for the commands. Raw Surefire hashes are in `jakarta-rest-3.1.5-providers.json`.

Previous result `fin3b-plain` (rest `30bac69`, graph without a Jakarta REST client): 2514 passed, 1 failed, 132 skipped of 2647. A control lane (`ctl-plain`: this rest jar and harness, the graph without the client) repeated it. The two plain lanes differ in one method, `spec.context.server.JAXRSClientIT#applicationInjectionTest`, which passes with the client in the graph and fails without it. No other method changed outcome, so the client does not alter the behaviour the other 2646 methods test, among them the client-side API tests that run in the controller JVM.

## Runtime graph and the controller

A deployment may build a client with `ClientBuilder` (the failing method's `Application` does inside the server). The Core Profile graph now resolves the RESTEasy client `6.2.20.Final` with the Guiced `resteasy-core` and `httpclient` wrappers (which replace RESTEasy Core and the Apache HTTP client) and their dependencies, 11 more jars. The Guiced REST runtime keeps supplying the `RuntimeDelegate`; the client is found as a service provider on the module path. The module path validates as a whole, and the DevelopmentSuite probe starts with all of it present.

The earlier attempt to put the client on the shared module path broke the test JVM. The exact cause: the same argument file feeds the Arquillian controller JVM and the deployment JVMs. The controller carries its own RESTEasy client on its test classpath, and the product's `org.jboss.resteasy.core` module resolved in its boot layer by service binding (jakarta.ws.rs `uses ClientBuilder`) put those packages in two places, the named module and the unnamed classpath, so classpath classes failed with `IllegalAccessError` against `org.jboss.resteasy.core`. The lane now leaves the 11 client jars off the controller's `--module-path`, checks that no RESTEasy client, core or spi module resolves there, and passes the complete path to the deployments as `-Dtck.deployment.module.path`, which `ArchiveRuntime` uses for the deployment JVM.

Adding the client exposed a product defect in rest: `@Context Application` was fetched from Guice again on every request, so the instance had none of its own `@Context` fields injected. Rest now hands out the instance the deployment started with (rest `390f2cd`, with a test that checks all seven context types on the application fields). That is what the method needed once `ClientBuilder` worked.

## What changed since `rest-final5`

- Locale headers: the runtime delegate writes a `java.util.Locale` as a language tag and reads tags or underscore forms; a Locale built from a whole tag or the `*` range is written as it was built. Fixes `getLanguageTest` and `getAcceptableLanguagesTest`, verified with a probe against the real RESTEasy client before the change.
- Nested applications: a public static member class that is an `Application` with an `ApplicationPath` is discovered. Fixes `ClientExceptionsIT`.
- Multipart: a request whose selected method takes the entity and no form parameters keeps its raw multipart body. Fixes the seven `spec.provider.standard` multipart iterations.
- JSON-B: the lane resolves `jakarta.json` and `jakarta.json.bind` (opt-in selection when on the module path) and the controller's client has the RESTEasy JSON-B provider on Jakarta EE 10 APIs. Fixes `JsonbContextProviderIT`.
- Application injection: `@Context Application` is the instance the deployment started with, so its own `@Context` fields are injected. With the Jakarta REST client in the graph this fixes `applicationInjectionTest`.
- Provider caches: the reader and writer candidate lists are keyed by type and media type and share one entry for every media type no provider names, with a hard cap of 2048 lists, so a client cannot grow them with random `Content-Type` or `Accept` values (in-process lookup: known types 15 to 25 ns per call, media types no provider names about 50 ns).
- Multipart entity: a raw multipart body for a method that takes the entity is held in memory within `guicedee.rest.multipart.entity.limit` (10 MiB by default, `413` above it).
- Signature test: the TCK client resets `java.io.tmpdir` to its `cts.tmp` property, default `/tmp`, at the start of each test class. On Windows that directory does not exist. The lane now sets `cts.tmp` to the run's own directory. Fixes `JAXRSSigTestIT#signatureTest`.

## Performance (rest `9f187af` before, working tree equal to `461a130` after; same machine, one run each of the opt-in `HotPathTimingTest` and `ExtractionMicroBenchmark`)

| Measure | Before | After |
|---|---|---|
| sequential plain, median us/request | 218.9 | 220.5 |
| sequential `Uni` | 173.9 | 178.9 |
| sequential with a response filter | 223.1 | 218.8 |
| concurrent (64 clients) plain, req/s | 25860 | 25956 |
| concurrent convert | 26165 | 26541 |
| concurrent bean | 27360 | 25285 |
| concurrent sub-resource locator | 19211 | 30917 |
| extraction, plain parameters, ns/call | 842 | 49 |
| extraction, converted parameter | 11653 | 53 |
| extraction, bean parameter | 10571 | 101 |

Only the sub-resource locator (ranges do not overlap: after worst 28989 against before best 19467) and the in-process extraction numbers (an order of magnitude or more) are outside the noise. The sequential and the other concurrent routes are within the spread of repeated runs and no change is claimed for them. A first version of the multipart shield registered an extra route for every request and measured about 4 percent slower on the sequential plain and filtered routes; registering it with a `multipart/form-data` consumes predicate removed that.

## Gate and count mismatch

`SUMMARY.md` prints the gate as `BLOCKED` while any invocation is skipped or the report has issues. Here no invocation fails, 132 are upstream `@Disabled` skips, and Surefire records `REPORT_COUNT_MISMATCH` for the suite header: it declares tests=1682 and skipped=4 against 2647 and 132 distinct per-invocation records (failures plus errors agree at 0). The records are the authoritative count because they equal the upstream discovery exactly; the discrepancy is in how Surefire totals a JUnit Platform suite and is not corrected by the harness.

## Scope and submission notes

- `SeBootstrapIT` (7 methods) is `UNSUPPORTED_BY_DESIGN` by the maintainer's scope decision of 28 Dec 2026: Guiced REST runs on Vert.x, started by the Guiced web server from the application lifecycle, so `SeBootstrap` (starting an `Application` from plain Java SE) is intentionally not provided. The 7 methods get no pass credit and are listed as a submission note. Whether Quarkus REST supports `SeBootstrap` is unconfirmed (searched, nothing found); that is a known gap to note for the TCK submission, not something to build. Nothing else is excluded by applicability.
- The upstream Core selector tags out 142 further methods of the 3.1.5 artifact, which are not part of the selected profile and were not run: 96 `xml_binding`, 39 `servlet` and 7 `security`. Servlets, WARs and CDI are not part of the base product.
- The per-method statuses of the lane are in `jakarta-rest-3.1.5-ledger.tsv` and the per-class counts in `perClass` of the JSON report.
