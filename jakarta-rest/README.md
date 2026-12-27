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
