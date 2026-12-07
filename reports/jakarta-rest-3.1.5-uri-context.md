# Jakarta REST 3.1.5 response-context injection

The response-context class passed **54 of 54 active methods** in both the focused and standalone reruns. The previous run passed zero active methods. Guiced supplies `@Context UriInfo` to resource fields, resource method parameters and response-filter fields. Shared instances resolve the active request when they access an injected field. [Jakarta REST context and concurrency](https://jakarta.ee/specifications/restful-ws/3.1/jakarta-restful-ws-spec-3.1.html#concurrency)

| Standalone run | Passed | Failed methods | Skipped | No method result |
| --- | ---: | ---: | ---: | ---: |
| [Custom status and response filters](jakarta-rest-3.1.5-response-filters.md) | 1,701 | 821 | 132 | 0 |
| Response-context injection | 1,811 | 711 | 132 | 0 |

The official selector discovered 2,654 methods across 158 classes. The rerun gained 110 passes. Every previous pass held. The `CompletionStage` fixture also reported a class-level teardown error. [Per-method results and artifact hashes](jakarta-rest-3.1.5-uri-context.json)

The focused selection reported 100 passes, 0 failures and 3 skips. It included all 39 request-matching and seven exception-mapper cases. Sixteen native REST checks and five Core Profile application-context and JSON-B checks passed. The new HTTP regression exercised inherited private fields, method parameter injection and concurrent requests through the same resource and filter singletons.

The initial injection fix recovered 47 response-context cases. The follow-up preserved builder entity annotations, supplied the entity class when the response has no generic entity type, kept absent media type metadata visible to filters, and used the packaged HTTP header delegates for entity tags and cookies.

The separate `UriInfo` class improved from 0 to 15 passing methods. Its 4 remaining failures cover the matched URI and resource lists.

The run used the 112-JAR named product graph on Linux x86-64, OpenJDK 25.0.5.1, Maven 4.0.0-rc-7. Only the REST JAR changed. The same graph linked with `jlink` and passed the client and builders probe.

```sh
python scripts/prepare_jpms.py --suite jakarta-rest --runtime-manifest "$manifest" --runtime-repository "$repository"
python scripts/run_tcks.py --suite jakarta-rest --run-id rest-uri-context-full --port-base 48700 \
  --jvm-args-file target/jpms-jakarta-rest/jvm.args
```

[REST source](https://github.com/GuicedEE/RestServices/commit/db2a3e6138ad4770418d238e5a8f581652fc8942) · [Test harness source](https://github.com/GuicedEE/MicroProfile-TCK/commit/c24df213419a11ce778e3f588c7203d15eefca58)
