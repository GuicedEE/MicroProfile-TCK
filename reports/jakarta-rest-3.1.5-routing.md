# Jakarta REST 3.1.5 server routing

The Core Profile 10.0.1 selector discovered **2,654 methods across 158 classes**. The run used the full 112-JAR named product module path on Linux x86-64, OpenJDK 25.0.5.1, Maven 4.0.0-rc-7. The same graph linked with `jlink` and passed the client and builders probe. [Method outcomes, input hashes and XML checksums](jakarta-rest-3.1.5-routing.json)

| Standalone run | Passed | Failed methods | Skipped | No method result |
| --- | ---: | ---: | ---: | ---: |
| [Client and builders](jakarta-rest-3.1.5-client-builders.md) | 1,475 | 1,047 | 132 | 0 |
| Server routing | 1,654 | 868 | 132 | 0 |

The rerun gained 179 passing methods and preserved all prior passes and upstream-disabled outcomes. The `CompletionStage` fixture reported one additional class-level teardown error because the deployment did not stop cleanly.

| Server area | Previous passes | Current passes | Selected |
| --- | ---: | ---: | ---: |
| Request matching | 7 | 25 | 39 |
| Response media type | 4 | 14 | 17 |
| Annotation precedence | 10 | 10 | 10 |
| Application class and annotation precedence | 10 | 12 | 12 |
| URI templates | 1 | 6 | 6 |
| GET and recursive locators | 2 | 9 | 9 |
| Matrix parameters | 0 | 11 | 26 |
| Path parameters in locators | 0 | 10 | 13 |
| Headers in subresources | 0 | 12 | 25 |
| Query parameters in subresources | 0 | 12 | 27 |

Guiced now uses the declared REST application and resource membership from the WAR, resolves URI templates and HTTP methods before media selection, and follows subresource locators with the remaining path. The focused routing selection passed 118 of 195 methods. Twelve native REST checks, four harness checks and five Core Profile application-context and JSON-B regression checks passed. Direct requests returned 200 from the public route and 401 from both protected routes without a user.

The 14 remaining request-matching cases reach the expected 404, 405, 406 or 415 decision. The archive's `ExceptionMapper<WebApplicationException>` is meant to translate those statuses into 200 responses carrying the original status. The provider issue tracks that integration. Other routing and request failures include encoded or typed parameters and resource parameter injection. [Routing issue](https://github.com/GuicedEE/RestServices/issues/2) · [Provider issue](https://github.com/GuicedEE/RestServices/issues/3)

```sh
python scripts/prepare_jpms.py --suite jakarta-rest --runtime-manifest "$manifest" --runtime-repository "$repository"
python scripts/run_tcks.py --suite jakarta-rest --run-id rest-routing-full --port-base 47700 \
  --jvm-args-file target/jpms-jakarta-rest/jvm.args
```

[REST source](https://github.com/GuicedEE/RestServices/commit/ba16665389c3cd3894275a66a759b1f875ddc8fb) · [TCK harness source](https://github.com/GuicedEE/MicroProfile-TCK/commit/92aae3ff6ed184290a71759c947ed1dd297f8d5f)
