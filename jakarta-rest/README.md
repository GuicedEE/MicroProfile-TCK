# jakarta-rest

Official artifact: `jakarta.ws.rs:jakarta-restful-ws-tck:3.1.5`.
Guiced runtime: `com.guicedee:rest` at the version of the runtime graph (`2.9.0-SNAPSHOT` at the recorded revisions). Engine: junit5.

The Core Profile lane executes the upstream `rest-tck-suite:10.0.1` selector against REST TCK 3.1.5. The selector excludes the upstream `xml_binding`, `servlet`, and `security` tags. Each WAR starts a Guiced worker at its archive context path. Signature testing uses the shipped API JARs from the same runtime manifest.

After the root setup steps, prepare the full runtime manifest with the candidate REST JAR and run the standalone component suite.

```sh
python scripts/prepare_jpms.py --suite jakarta-rest --runtime-manifest "$manifest" --runtime-repository "$repository"
python scripts/run_tcks.py --suite jakarta-rest --run-id rest-core-profile --port-base 46500 \
  --jvm-args-file target/jpms-jakarta-rest/jvm.args
```

The run records JUnit’s selected methods, the resolved artifact hashes, and Surefire XML. Deployment failures can prevent selected methods from reporting a result.
See the [full JPMS rerun and focused follow-up](../reports/jakarta-rest-3.1.5-jpms.md).
The [client and builders rerun](../reports/jakarta-rest-3.1.5-client-builders.md) covers the expanded runtime and the linked-image probe.
The [server routing rerun](../reports/jakarta-rest-3.1.5-routing.md) covers application selection, URI templates, HTTP and media matching, and subresource locators.
The [application exception mapping rerun](../reports/jakarta-rest-3.1.5-exception-mapping.md) covers all 39 request-matching cases and the registered provider path.
The [custom status and response filters rerun](../reports/jakarta-rest-3.1.5-response-filters.md) covers the exception-mapper provider class and the response filter chain.
The [response-context rerun](../reports/jakarta-rest-3.1.5-uri-context.md) covers `@Context UriInfo` injection and the filter-visible response metadata.
The [matched URI rerun](../reports/jakarta-rest-3.1.5-matched-uri.md) covers the matched path and resource lists and all active `UriInfo` cases.

Run `python scripts/run_tcks.py --suite jakarta-rest` for the wider inventory diagnostic.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.

## Scope of the selection and submission notes

The selection is the upstream Core Profile REST selection: 2647 methods, of which 2514 pass, 1 fails and 132 are upstream `@Disabled` skips, identically on the plain and the with-CDI lane. Two groups of the published artifact are not in it, and neither gets pass credit:

- **`SeBootstrapIT`, 7 methods, `UNSUPPORTED_BY_DESIGN`.** Maintainer scope decision of 28 Dec 2026: Guiced REST runs on Vert.x, started by the Guiced web server from the application lifecycle, so `SeBootstrap` (starting an `Application` from plain Java SE) is intentionally not provided and no code changes for it. The class stays excluded from the run and from the discovery by `RestApplicabilityFilter`, and the 7 methods are listed as a submission note, not counted as passes. Whether Quarkus REST supports `SeBootstrap` is unconfirmed (searched, nothing found), so that is recorded as a known gap to note for the TCK submission, not something to build.
- **142 methods the Core selector tags out, which are not part of the selected profile:** 96 `xml_binding`, 39 `servlet` and 7 `security`. Servlets, WARs and CDI are not part of the base product (CDI is an optional add-on bridge, and the plain lane without it is the headline). They are not run in this lane and no result is claimed for them.

### Open gap: `ClientBuilder` has no provider

The one failing method, `spec.context.server.JAXRSClientIT#applicationInjectionTest`, builds a client with `ClientBuilder` inside its `Application` and fails with `Provider for jakarta.ws.rs.client.ClientBuilder cannot be found`: the Guiced Core Profile runtime graph carries no Jakarta REST client implementation. The maintainer removed the RESTEasy client from the graph (28 Dec 2026), because the Guiced products use Vert.x and the Guiced `rest-client`, and RESTEasy may only be an opt-in extra tied to the CDI add-on. This is a required case of the selected profile, recorded as an open gap, **not** an exclusion and not `NOT_APPLICABLE`. The open decision is whether Guiced ships its own Vert.x-based, CDI-free `ClientBuilder` or the method is accepted as a gap for the submission. With the RESTEasy client in the graph the same lane gave 2515 passed, 0 failed, 132 skipped; that result is superseded and kept only as history in [the provider report](../reports/jakarta-rest-3.1.5-providers.md).
