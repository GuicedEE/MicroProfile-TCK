# Jakarta REST 3.1.5 matched URI and resource lists

The `UriInfo` class passed **19 of 19 active methods** in both the focused and standalone reruns, up from 15. Guiced tracks actual resource instances and matched paths relative to the application as routing progresses through subresource locators. The lists are read-only, with the latest match first. The matched URI paths retain matrix parameters and support encoded and decoded views. [Jakarta REST UriInfo API](https://jakarta.ee/specifications/restful-ws/3.1/apidocs/jakarta.ws.rs/jakarta/ws/rs/core/UriInfo.html)

| Standalone run | Passed | Failed methods | Skipped | No method result |
| --- | ---: | ---: | ---: | ---: |
| [Response-context injection](jakarta-rest-3.1.5-uri-context.md) | 1,811 | 711 | 132 | 0 |
| Matched URI and resource lists | 1,815 | 707 | 132 | 0 |

The official selector discovered 2,654 methods across 158 classes. The rerun gained 4 passes. Every previous pass held. The `CompletionStage` fixture also reported a class-level teardown error. [Per-method results and artifact hashes](jakarta-rest-3.1.5-matched-uri.json)

The focused selection reported 119 passes and 4 upstream-disabled methods. It included the `UriInfo`, response-context, request-matching and exception-mapper classes. Seventeen native REST checks and five Core Profile application-context and JSON-B checks passed. The new HTTP regression verified lists from both a locator and its target. It checked resource identity, application-relative paths, matrix parameters, encoded octets, and read-only lists.

The run used the 112-JAR named product graph on Linux x86-64, OpenJDK 25.0.5.1, Maven 4.0.0-rc-7. Only the REST JAR changed. The same graph linked with `jlink` and passed the client and builders probe.

```sh
python scripts/prepare_jpms.py --suite jakarta-rest --runtime-manifest "$manifest" --runtime-repository "$repository"
python scripts/run_tcks.py --suite jakarta-rest --run-id rest-matched-uri-full --port-base 49100 \
  --jvm-args-file target/jpms-jakarta-rest/jvm.args
```

[REST source](https://github.com/GuicedEE/RestServices/commit/0275035d7793faf8f89c8d35bdd1b93a649ca2cd) · [Test harness source](https://github.com/GuicedEE/MicroProfile-TCK/commit/4882e853449964cd1f00e5b011fda7667865408f)
