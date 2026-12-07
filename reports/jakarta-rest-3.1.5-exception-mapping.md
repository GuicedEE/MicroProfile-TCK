# Jakarta REST 3.1.5 application exception mapping

The request-matching class passed all **39 methods** in both its isolated rerun and the full suite, including the 14 that previously failed. Guiced dispatches routing errors to the owning application's `ExceptionMapper` and writes its returned status, headers and entity. The error path provides the original routing status to the mapper and includes the `Allow` header on a 405 response. [Jakarta REST exception mapping](https://jakarta.ee/specifications/restful-ws/3.1/jakarta-restful-ws-spec-3.1.html#exceptionmapper)

| Standalone run | Passed | Failed methods | Skipped | No method result |
| --- | ---: | ---: | ---: | ---: |
| [Server routing](jakarta-rest-3.1.5-routing.md) | 1,654 | 868 | 132 | 0 |
| Application exception mapping | 1,687 | 835 | 132 | 0 |

The official selector discovered 2,654 methods across 158 classes. The rerun gained 33 passes. Every previous pass held. The `CompletionStage` fixture also reported a class-level teardown error. [Per-method results and artifact hashes](jakarta-rest-3.1.5-exception-mapping.json)

The focused selection passed 56 of 63 methods. It included `requestmatching.JAXRSClientIT`, the exception-mapper provider class, and response media type. The fourteen native checks included two HTTP tests for application isolation, mapper type and priority, the 405 `Allow` header, asynchronous resource errors, embedded responses and mapper failure. All five Core Profile application-context and JSON-B regression checks passed.

In the separate exception-mapper provider class, `throwableTest`, `exceptionTest` and `clientErrorExceptionTest` fail before throwing their intended exception because Guiced's `Response.getStatusInfo()` returns null for the fixture's custom 499 status. `filterChainTest` receives the mapper's entity and still requires the response filter to run. [Provider issue](https://github.com/GuicedEE/RestServices/issues/3)

The run used the exact 112-JAR named product graph on Linux x86-64, OpenJDK 25.0.5.1, Maven 4.0.0-rc-7, with only the REST JAR changed. The graph linked with `jlink` and the linked runtime passed the Jakarta REST client and builders probe.

```sh
python scripts/prepare_jpms.py --suite jakarta-rest --runtime-manifest "$manifest" --runtime-repository "$repository"
python scripts/run_tcks.py --suite jakarta-rest --run-id rest-exception-full --port-base 48000 \
  --jvm-args-file target/jpms-jakarta-rest/jvm.args
```

[REST source](https://github.com/GuicedEE/RestServices/commit/6118ae415638b7f9b1aefaf4450959ed0fb145d1) · [Test harness source](https://github.com/GuicedEE/MicroProfile-TCK/commit/ebfc6358b5f0624467040644e657f25b27665efe)
