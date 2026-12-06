# cdi-lite

Official artifact: `jakarta.enterprise:cdi-tck-core-impl:4.0.13`.
Guiced runtime: `guiced.net:cdi:2.7.0-SNAPSHOT`. Engine: testng.

Selection: Core Profile 10.0.1 cdi-lite-tck-suite XML; excludes upstream cdi-full and se groups

Run through `python scripts/run_tcks.py --suite cdi-lite --isolate-suite cdi-lite` after the root setup steps.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.

The pinned TestNG engine discovers the official group-filtered methods, then verifies that per-class XML selects the identical method set. Each selected class runs in a separate externally bounded process. This preserves the official exclusions while avoiding terminal runtime reuse between classes.

`src/test/resources/META-INF/cdi-tck.properties` registers diagnostic Beans, Contexts and EL porting adapters and enables CDI Lite mode. The Beans adapter delegates proxy recognition to Guiced CDI. Unsupported context lifecycle hooks raise explicit errors. No replacement CDI implementation is provided.

Use the root README's JPMS command to exercise actual runtime module service declarations. [CDI follow-up evidence](../reports/cdi-followup-2026-10-23/README.md) distinguishes these results from the classpath baseline. PortingContractTest is a harness check outside the official suite's package selection; its passes are not included in TCK totals.

The prepared JPMS lane executes each test inside its archive module so a requested type and its discovered bean share the same Java class identity. The worker receives the porting adapters and the CDI parameter-enrichment setting. Each class invocation has its own Surefire launcher directory.

The archive worker enables Java assertions. The seven official `aroundConstruct` classes exercise direct class and constructor bindings, inheritance, priority order, argument replacement, exception propagation and interceptor lifecycle. Their raw TestNG reports live under `target/runs/<run-id>/cdi-lite/classes/`. All 16 selected methods passed with the discovered constructor-argument producer and target-specific Guice AOP callbacks. See the [producer and method interception results](../reports/WORK_REGISTER.md#cdi-lite-producer-and-method-interception).

The `aroundInvoke` contract and order tests exercise target callbacks declared on the bean and its superclasses, including non-public methods. The `SuperFoo` fixture checks the exact sequence across external and target callbacks. [Target-class method interception results](../reports/WORK_REGISTER.md#cdi-lite-target-class-method-interception)

The binding resolution tests compare programmatic interceptor lookup with constructor, business and lifecycle callbacks. Two invalid archives check conflicting values supplied by stereotypes and transitive bindings. [Interceptor binding results](../reports/WORK_REGISTER.md#cdi-lite-interceptor-binding-resolution)

The lifecycle callback group exercises post-construction after member injection, explicit destruction, callback exceptions, ordering and overrides. The Guiced shutdown and restart checks run in the CDI module suite. [Lifecycle callback results](../reports/WORK_REGISTER.md#cdi-lite-lifecycle-callback-interceptors)

Each Arquillian invocation has its own Guiced call. Request-context tests exercise inactive lookup, lookup without creation, and destruction with the original creational context. The dependent-context tests exercise the existing unscoped Guice binding through the CDI context API. [Request and dependent context results](../reports/WORK_REGISTER.md#cdi-lite-request-and-dependent-contexts)

The separate `com.guicedee.tck.checks.InvocationScopeTest` harness check verifies that Guice field enrichment and the test body share a call and the next test receives a fresh one. Run it with `-Dtest=InvocationScopeTest` in this Maven module.

The client-proxy tests check invocation and proxy recognition. The request-scoped case of `AlterableContextTest` checks repeated destruction through one held reference. [Client proxy results](../reports/WORK_REGISTER.md#cdi-lite-request-client-proxies)

The application-context cases in `AlterableContextTest` exercise repeated destruction and lazy recreation. `DestroyingNormalScopedInstanceTest` and `InstanceHandleTest` cover the same operation through programmatic lookup. [Application context results](../reports/WORK_REGISTER.md#cdi-lite-alterable-application-context)

The dynamic lookup tests check explicit destruction of ten dependent parents and their children. `DependentContextTest` also exercises creational-context release, interceptor dependencies and dependent producer owners. [Dependent ownership results](../reports/WORK_REGISTER.md#cdi-lite-dependent-ownership)

All 24 methods in `DependentContextTest` pass. The observer and disposer methods check fresh receivers, injected arguments and destruction at the end of each invocation. [Observer and disposer results](../reports/WORK_REGISTER.md#cdi-lite-observer-and-disposer-invocation)

Both methods in `DependentTransientReferenceDestroyedTest` verify early destruction of transient dependent parameters alongside the later destruction of ordinary dependents. [Transient reference results](../reports/WORK_REGISTER.md#cdi-lite-transient-references)
