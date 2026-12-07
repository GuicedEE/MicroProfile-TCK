# Jakarta REST 3.1.5 client and builders

The upstream Core Profile REST selector discovered 2,654 methods across 158 classes. The full rerun used 112 named product JARs on Linux x86-64 with OpenJDK 25.0.5.1 and Maven 4.0.0-rc-7. The same graph linked successfully with `jlink` and the image ran a client, URI and link builder probe. [Reproduction commands](../jakarta-rest/README.md) · [Method outcomes and artifact hashes](jakarta-rest-3.1.5-client-builders.json)

| Full run | Passed | Failed methods | Upstream-disabled skips | No method result |
| --- | ---: | ---: | ---: | ---: |
| Previous standalone rerun | 643 | 1,872 | 131 | 8 |
| REST client and builders | 1,475 | 1,047 | 132 | 0 |

The rerun preserved all 643 prior passes and added 832. The table counts Surefire testcase elements matched to JUnit discovery. Surefire's suite-level XML totals undercounted the testcase records. It also reported one class-level teardown error in the `CompletionStage` fixture.

The focused run passed all 164 active checks for `ClientBuilder`, URI and link handling, and the REST API signature. One URI-builder test was disabled upstream. In the full run, the separate 32-case `Link.Builder` class also passed. The missing ClientBuilder provider error and unsupported URI and link builder errors were absent from the rerun.

Guiced uses RESTEasy 6.2.20.Final for these client and builder contracts. The RESTEasy Core package keeps its upstream JPMS name, and Guiced owns the `RuntimeDelegate` service. The HTTP transport also retains its upstream module names. Seven focused native REST tests passed. The five Core Profile REST regression tests passed, including the four application JSON-B resolver cases.

Full acceptance still depends on the server-side request, provider and response failures, the `CompletionStage` teardown, and other Jakarta REST API gaps including `SeBootstrap`. [REST source](https://github.com/GuicedEE/RestServices/commit/1e7b82903515fedb8fd47888608396c697c62111) · [Packaged modules](https://github.com/GuicedEE/Services/commit/25bea0fc00bca549a30d6667f2be96198633634e)
