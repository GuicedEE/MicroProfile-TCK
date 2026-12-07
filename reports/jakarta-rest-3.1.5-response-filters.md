# Jakarta REST 3.1.5 custom status and response filters

All seven methods in the exception-mapper provider class passed. The run recovered `clientErrorExceptionTest`, `exceptionTest`, `throwableTest`, and `filterChainTest`. A custom 499 response now reports its client-error family. The owning application's response filters run before entity serialization, including on an exception mapper's response. [Jakarta REST exception mapping](https://jakarta.ee/specifications/restful-ws/3.1/jakarta-restful-ws-spec-3.1.html#exceptionmapper)

| Standalone run | Passed | Failed methods | Skipped | No method result |
| --- | ---: | ---: | ---: | ---: |
| [Application exception mapping](jakarta-rest-3.1.5-exception-mapping.md) | 1,687 | 835 | 132 | 0 |
| Custom status and response filters | 1,701 | 821 | 132 | 0 |

The official selector discovered 2,654 methods across 158 classes. The rerun gained 14 passes. Every previous pass held. The `CompletionStage` fixture also reported a class-level teardown error. [Per-method results and artifact hashes](jakarta-rest-3.1.5-response-filters.json)

The focused selection passed all 46 methods, including all 39 request-matching cases. Fifteen native REST checks and all five Core Profile application-context and JSON-B regression checks passed. The new HTTP regression exercised custom status metadata, application routing context, descending filter priority, and entity changes after exception mapping.

The separate response-context class recorded 0 passes. Its resource uses field injection of `@Context UriInfo`, and worker logs show that the field is null when the resource prepares the response. [Provider issue](https://github.com/GuicedEE/RestServices/issues/3)

The run used the 112-JAR named product graph on Linux x86-64, OpenJDK 25.0.5.1, Maven 4.0.0-rc-7. Only the REST JAR changed. The same graph linked with `jlink` and passed the client and builders probe.

```sh
python scripts/prepare_jpms.py --suite jakarta-rest --runtime-manifest "$manifest" --runtime-repository "$repository"
python scripts/run_tcks.py --suite jakarta-rest --run-id rest-response-filter-full --port-base 48400 \
  --jvm-args-file target/jpms-jakarta-rest/jvm.args
```

[REST source](https://github.com/GuicedEE/RestServices/commit/4d31b372aaba5d5533911310ed93efb1b5aa190a) · [Test harness source](https://github.com/GuicedEE/MicroProfile-TCK/commit/382b2052538e23ad1520da3669274a2c3eb8afbc)
