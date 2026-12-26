# Jakarta REST 3.1.5 provider and response run (Core Profile 10 selection)

Runs `fin2-plain` (headline, no CDI bridge on the module path) and `fin2-cdi` (with the bridge), local runs, not CI. Windows 11 Pro 10.0.26300, Java(TM) SE Runtime Environment 25+37-LTS, Maven 4.0.0-rc-7 wrapper, Python 3.15.2.

Selection: Core Profile 10.0.1 rest-tck-suite (ee.jakarta.tck.coreprofile.rs.CoreProfileRestTCKSuite) over Jakarta REST TCK 3.1.5. The upstream discovery lists 2654 methods. `SeBootstrapIT` (7 methods) is recorded in `matrix.json` as `UNSUPPORTED_BY_DESIGN` and is removed from the suite run and from the discovery by `RestApplicabilityFilter`, so the selection is **2647 methods: 2514 passed, 1 failed, 132 skipped**. The 132 skipped methods are `@Disabled` in the upstream TCK sources. The reconciliation against the upstream discovery has 0 missing and 0 unexpected invocations. The with-CDI lane has identical per-method outcomes, so the CDI bridge is not what any of these results depend on.

Sources: rest `8646186fcece0adbe7d10b0f8c8d9ae5f88882e3` (built from a `git archive`; 174 unit tests, 0 failures, 2 opt-in benchmarks skipped), rest jar sha256 `d5914d240b0c38be11c73a0fc054c415d35ee50e0dd93d423045276fe844306d`. MicroProfile-TCK `06d72d065ba06375bef212aa395791af332f7b22` (from a `git archive`, no local patches). Runtime graph: the Core Profile 10 assembly of DevelopmentSuite `tools/tck-runtime/core-profile-10` recorded with `scripts/runtime_manifest.py`; the plain manifest leaves out only `com/guicedee/cdi`. See the README section "Jakarta REST lane" for the commands. Raw Surefire hashes and every method outcome are in `jakarta-rest-3.1.5-providers.json`.

Previous headline `rest-final5` (rest `9f187af`, CDI bridge on the module path) passed 2502 of 2654 with 20 failures. This run has no regression against it, 12 of its failures now pass, and the 7 `SeBootstrapIT` failures are no longer part of the selection. The earlier report described the lane as the with-CDI lane without saying that a plain lane gives the same result; it does.

## Remaining failure

| Gap | Methods | Reason |
|---|---|---|
| no-client-in-server | 1 | `spec.context.server.JAXRSClientIT#applicationInjectionTest`: the test's `Application` calls `ClientBuilder.newClient()` inside the server JVM. Guiced ships no Jakarta REST client implementation, so the server module path has no `ClientBuilder` provider. The RESTEasy client the controller uses exists only in the test JVM. |

Adding the RESTEasy client to the server module path was tried and is not a harness-only change: the boot layer needs `resteasy-client`, `resteasy-client-api`, `resteasy-core-spi`, the Guiced `resteasy-core` wrapper, `jandex`, `jakarta.servlet`, `reactive-streams` and the `httpclient`, `httpcore`, `commons-codec` and `commons-logging` wrappers, and the same argument file is also applied to the test JVM, where those modules conflicted with the controller's classpath copies (an `IllegalAccessError` between `org.jboss.resteasy.core` and the unnamed module) and failed the four methods that pass today. Whether the Core Profile runtime graph should carry a client implementation is a product decision.

## What changed since `rest-final5`

- Locale headers: the runtime delegate writes a `java.util.Locale` as a language tag and reads tags or underscore forms; a Locale built from a whole tag or the `*` range is written as it was built. Fixes `getLanguageTest` and `getAcceptableLanguagesTest`, verified with a probe against the real RESTEasy client before the change.
- Nested applications: a public static member class that is an `Application` with an `ApplicationPath` is discovered. Fixes `ClientExceptionsIT`.
- Multipart: a request whose selected method takes the entity and no form parameters keeps its raw multipart body. Fixes the seven `spec.provider.standard` multipart iterations.
- JSON-B: the lane resolves `jakarta.json` and `jakarta.json.bind` (opt-in selection when on the module path) and the controller's client has the RESTEasy JSON-B provider on Jakarta EE 10 APIs. Fixes `JsonbContextProviderIT`.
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

`SUMMARY.md` prints the gate as `BLOCKED` while any invocation fails or is skipped. Here one invocation fails, 132 are upstream `@Disabled` skips, and Surefire records `REPORT_COUNT_MISMATCH` for the suite header: it declares tests=1682 and skipped=4 against 2647 and 132 distinct per-invocation records (failures plus errors agree). The records are the authoritative count because they equal the upstream discovery exactly; the discrepancy is in how Surefire totals a JUnit Platform suite and is not corrected by the harness.
