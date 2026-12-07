# Standalone Jakarta REST 3.1.5 on JPMS

The upstream Core Profile 10.0.1 REST suite selected 2,654 methods across 158 classes. The worker ran Guiced REST on the full 101-JAR Linux x86-64 assembly with OpenJDK 25.0.5.1 and Maven 4.0.0-rc-7. [Reproduction commands](../jakarta-rest/README.md) · [Per-method results and XML checksums](jakarta-rest-3.1.5-jpms.json)

| Run | Passed | Failed | Skipped | No method result |
| --- | ---: | ---: | ---: | ---: |
| Initial suite run | 531 | 1,984 | 131 | 8 |
| Full rerun with WAR paths, media matching and variant builder | 643 | 1,872 | 131 | 8 |

The initial run ended at the fork timeout. The full rerun finished and produced two additional class-level failure records. A missing Jakarta REST `ClientBuilder` provider prevented seven `SeBootstrapIT` methods and one `ClientExceptionsIT` method from running. The 131 skips were upstream `@Disabled` cases.

The full rerun passed the REST signature check, ten annotation-precedence cases, and six variant-builder cases. There were 114 new passes. Two baseline 404 assertions failed after correct WAR mounting reached the server routes. They concern application resource selection and `StreamingOutput` exception handling. The run also found missing client support, unsupported `UriBuilder` and `Link.Builder` operations, and unresolved server routing, filter and provider cases.

A follow-up corrected handling of the `qs` server preference in route matching. The focused rerun rechecked the 73 methods in the two affected request/response media test classes and the signature, annotation-precedence and variant-builder classes. It reported 28 passes and 45 failures. `qualityOfSourceOnDifferentMediaTypesTest` passed and the other focused outcomes matched the full rerun. The table retains the full run's original counts.

Twelve native REST checks and five Core Profile application-context and JSON-B resolver regressions passed during verification. [REST runtime from the full run](https://github.com/GuicedEE/RestServices/commit/a870e7e8bb67cfc6f8670cc5bbb55fc9df9fdc83) · [Media preference follow-up](https://github.com/GuicedEE/RestServices/commit/d9627ad1437da9b8065fc0630b214fbcdc9106c2)
