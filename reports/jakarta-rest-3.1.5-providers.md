# Jakarta REST 3.1.5 provider and response run (Core Profile 10 selection)

Run `rest-final3`, local run, not CI. Windows 11 Pro 10.0.26300, Java(TM) SE Runtime Environment 25+37-LTS, Maven 4.0.0-rc-7 wrapper, Python 3.15.2.

Selection: Core Profile 10.0.1 rest-tck-suite (ee.jakarta.tck.coreprofile.rs.CoreProfileRestTCKSuite) over Jakarta REST TCK 3.1.5. Totals: 2654 methods, 2342 passed, 180 failed, 132 skipped.

Sources: rest `86b2905` (commits `6c175d7`, `3dbc159`, `0bdbf36`, `86b2905`), MicroProfile-TCK `55431f2` with two local scratch patches that are not pushed (Windows tmpdir argument, retained runtime logs). The rest jar was built from a `git archive` of the rest commit and its 146 unit tests passed in that export. Raw surefire hashes and every failing method with its disposition are in `jakarta-rest-3.1.5-providers.json`.

Before this work the same local setup passed 1784 of 2654 (`rest-base-2`). The run now passes 2342, with no method that passed before failing now.

## Dispositions of the 180 failed methods

| Gap | Methods | Reason |
|---|---|---|
| interceptors | 44 | ReaderInterceptor and WriterInterceptor chains are not implemented |
| entity-providers | 39 | Application-provided JSON-B context for a writer; Custom client/server reader and writer for Date; Entity written by a custom MessageBodyWriter; Generic and class-typed entity providers are not implemented; Generic and null entity providers are not implemented; MessageBodyReader/MessageBodyWriter selection and the standard entity providers (Source, XML, form maps) are not implemented; MessageBodyReader/MessageBodyWriter selection for typed entities is not implemented; MessageBodyWriter-driven media types and default error entities are not implemented; RuntimeType-constrained readers need the reader registry |
| sse | 28 | Server-sent events (Sse, SseEventSink, SseBroadcaster, SseEventSource) are not implemented |
| request-filters | 27 | ContainerRequestFilter and request context are not implemented; ContainerRequestFilter, pre-matching, DynamicFeature and interceptor/filter ordering are not implemented (only ContainerResponseFilter exists) |
| provider-registry | 16 | Providers @Context (getMessageBodyReader/Writer, getExceptionMapper, getContextResolver, isRegistered) needs a MessageBodyReader/Writer registry |
| sebootstrap | 7 | SeBootstrap is intentionally unsupported; Guiced REST is started by the Vert.x web server |
| context-injection | 6 | @Context injection of Providers, Configuration, Sse and ResourceContext is not implemented; Constructor parameters annotated @Context (Providers, Configuration, ResourceContext) are not injected |
| param-converter | 4 | ParamConverterProvider is not implemented; ParamConverterProvider priority is not implemented |
| client-api | 3 | Client-side API behaviour in the test JVM |
| feature-configuration | 2 | Feature registration is not implemented |
| response-context | 1 | ContainerResponseContext.setEntity with a MessageBodyWriter needs the writer registry |
| annotation-inheritance | 1 | Resource and HTTP method annotations declared on a superclass or interface are not inherited |
| signature | 1 | Jakarta REST signature test: the runtime lacks API classes the signature check requires |
| application-path | 1 | Percent-encoded characters in @ApplicationPath are not matched |

The 132 skipped methods are `@Disabled` in the upstream TCK sources.

The aborted attempt `rest-final2` failed on bind errors (ports reused from an earlier run) and was rerun on a different port block.

The wider published-artifact selection was not re-run here.
