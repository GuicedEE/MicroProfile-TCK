# TCK work register

The initial baseline records diagnostic findings. Later sections track implementation changes and the corresponding verification runs.

The [machine-readable findings](baseline-2026-10-23/findings.json) retain exception signatures and affected tests. These grouped investigations do not presume every failure is a Guiced defect.

| ID | Area | Evidence / boundary | Later investigation |
| --- | --- | --- | --- |
| HARNESS-001 | Deployment isolation | Config and Health JPMS runs use one runtime per archive. The acceptance test covers named overlapping deployments and redeployment. | Remaining embedded lanes still share the client classpath. |
| HARNESS-002 | CDI Lite porting, PARTIAL | The official configuration discovers the Beans, Contexts and EL adapters. Guiced CDI identifies its client proxies and manages the request context through CallScope. Serialization uses Java object streams. | Request and application targets support explicit destruction. Application context lifecycle event delivery remains open. See the [application context results](#cdi-lite-alterable-application-context). |
| HARNESS-003 | Web deployment | Root HTTP context; full archive context paths, web.xml and Servlet semantics are not implemented. | Validate fixture hosting against actual Guiced routing; distinguish unsupported contracts from adapter defects. |
| HARNESS-004 | Execution mode, CDI LANE IMPLEMENTED | An optional CDI lane resolves unchanged Guiced runtime modules with their actual JPMS service declarations while leaving Arquillian on the test classpath. The runtime starts beyond the classpath scope-registration error. | Extend validated module configurations to other runtime components; this does not resolve deployment archive isolation. |
| HARNESS-005 | Fork timeout enforcement, MITIGATED | The original REST Client publisher fork exceeded 240 seconds; hosted execution also reached its suite deadline. Class mode now uses one externally bounded Maven process per inventoried class and continues after a timeout. See the [execution follow-up](execution-followup-2026-10-23/README.md). | SSE fixture hosting and assertions remain OPEN. A timeout is an incomplete class, never a pass. This scheduling mitigation does not provide archive isolation. |
| HARNESS-006 | CDI suite scheduling, IMPLEMENTED | The official XML otherwise shares a terminal runtime across classes. The pinned TestNG engine discovers 718 methods across 294 classes; generated class XML preserves groups/listeners, and a second discovery checks exact method-set equality. | Preserve these checks as the official suite evolves. Multi-deployment semantics within one class remain HARNESS-001. |
| HARNESS-007 | CDI method parameters, IMPLEMENTED | The adapter previously supplied null method parameters. CDI parameter resolution now uses only BeanContainer APIs: qualifier recognition, typed bean lookup, resolution and contextual references. Unsupported API errors propagate. | BeanContainer functionality is a later runtime investigation, not a harness substitute. An early probe using CDI Full createAnnotatedType was superseded and is not a Lite finding. |
| RUNTIME-001 | CDI/Guice startup, CLASSPATH-SPECIFIC | MissingScopeAnnotation for jakarta.inject.Singleton and jakarta.enterprise.context.ApplicationScoped reproduces in the classpath lane. The unchanged runtime's JPMS declarations get past this failure. | Treat this as an execution/packaging distinction, not evidence that named-module scope registration is broken. No registration changed here. |
| RUNTIME-002 | Reactive Streams Operators | Upstream factory cannot obtain a ReactiveStreamsEngine from ServiceLoader. | Establish intended support; this engine contract differs from ordinary Reactive Streams interfaces. |
| RUNTIME-003 | JSON-B | Tests report missing org.eclipse.yasson.JsonBindingProvider; no replacement provider added. | Determine intended JSON-B support; Jackson representation support alone does not establish it. |
| RUNTIME-004 | Other assertions/providers | JWT, LRA, Jakarta REST, JSON-P and other suites produce individual failures; deployment failures skip dependent tests. | Triage after isolation/bootstrap boundaries; preserve original results. |
| MATRIX-001 | Annotations baseline | Core Profile 10 signature reports jakarta.annotation.ManagedBean removed against Guiced Annotations 3.0. | Decide the intended platform baseline before repairs; this is an explicit version mismatch. |
| COVERAGE-001 | Unexecuted cases | summary.json lists unobserved candidates; factories, CDI Lite groups, upstream-disabled tests and discovery errors affect execution. | Reconcile each unobserved case; separate official selections from local failures. No failure waivers. |

## Later repair-phase criteria

1. Preserve the baseline and upstream hashes.
2. Resolve harness isolation and porting gaps without replacing runtime implementations.
3. Compare per-test results on reruns.
4. Only then make separately reviewed changes in Guiced implementation repositories.
5. Compatibility requires official execution requirements and complete passing results, not a diagnostic subset.

## 5 December 2026 · Config and Health on JPMS

Linux x86-64, JDK 25.0.5.1, Maven 4.0.0-rc-7. The run used harness revision `103376c` with the deployment scan and reporting changes, locally built Guiced 2.7 snapshot JARs, and the complete existing Config and Health selections. Arquillian retained its parent-first class loader. The harness checked the runtime's scanned classpath locations against each exported deployment. Multi-deployment isolation remains open.

| Official TCK | Passed | Failed | Skipped | Result |
| --- | ---: | ---: | ---: | --- |
| Config 3.1.2 | 92 | 21 | 297 | Surefire total of 410 invocations, including setup failures. Eight XML reports include extra skipped records, giving 553 skips when counting individual XML elements. |
| Health 4.0.2 | 25 | 3 | 0 | All three failures belong to `CDIProducedProceduresTest`. Class-based checks, schema validation and response deserialization passed over HTTP. |

Both original Config injection classes passed scope discovery with `@Dependent` bound through Guice's scope SPI. Property injection remains the blocker. Start with `ConverterTest` (a missing custom-converter-backed binding) and `CdiOptionalInjectionTest` (optional field and method-parameter bindings). The programmatic property-expression tests passed 20/20 and `ConfigProviderTest` passed 9/9, including serialization of the injected configuration.

For Health, the remaining fixture defines checks with qualified CDI producer methods. The current discovery path finds concrete implementations of `HealthCheck`. Resolving the produced beans and their qualifiers through CDI is the next implementation step.

Run each suite against a repository containing the candidate builds of `inject`, `cdi`, `config-core`, `config`, `health-core` and `health`, then install the updated harness. The suite instructions generate the JPMS argument file and the artifact hash manifest. [Config run instructions](../config/README.md) · [Health run instructions](../health/README.md)

### Producer discovery and Config injection rerun

Both JPMS runs used the same harness revision and official selections as the preceding run. Comparing Surefire's passing class and method names with the TCK inventory produced an exact match in both suites.

| TCK | Inventoried classes | Passed methods | Failures / errors | Skipped | Local run ID |
| --- | ---: | ---: | ---: | ---: | --- |
| Config 3.1.2 | 34 | 378 | 0 | 0 | `config-final-injection` |
| Health 4.0.2 | 20 | 28 | 0 | 0 | `health-final-producers` |

Health discovers qualified CDI producer fields and methods through Guiced discovery. Guice resolves the declaring bean and the producer parameters. All three HTTP assertions in `CDIProducedProceduresTest` passed. The Health module's own integration suite also exercised a private producer field and a producer method with an injected parameter.

Config uses the Guice qualifier SPI for injection-site names and SmallRye for conversion and prefixed bean mapping. The negative deployment tests observed the expected CDI deployment exceptions. Reproducing these runs also requires the candidate `client` and `guiced.net.services:guice` artifacts alongside the modules listed above.

These local diagnostic runs used the embedded parent-first Arquillian harness on JDK 25. The deployment-isolation limitation recorded in HARNESS-001 still applies.

### Arquillian multi-deployment isolation

The Config and Health JPMS lanes use Arquillian's archive packager, remote test runner and deployment-specific protocol metadata. Each archive has a private working directory, JVM, classpath and HTTP endpoint. Undeployment closes the command pipe and waits for Guiced pre-destroy to finish. The controller also closes live runtimes on container stop.

The separate `ArchiveIsolationIT` acceptance run passed seven checks in one Arquillian test class. It deployed a JAR alongside a WAR, verified each archive's injected configuration and service provider, checked that sibling and client-only classes and resources were inaccessible, and replaced the JAR while the WAR retained its state. The final runs matched the official method inventories exactly.

| Local run ID | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| `archive-isolation-config` | 378 | 0 | 0 |
| `archive-isolation-health` | 28 | 0 | 0 |

These runs establish process isolation for simultaneous deployments. Same-JVM Guiced injector restart requires its own lifecycle test.

### Same-JVM injector restart

The lifecycle probe exercised two startup and shutdown cycles on the same Guiced context. Each cycle created a distinct injector and Guice-managed singleton. The second startup waited for its own asynchronous hook. Repeated shutdown calls and JVM exit produced exactly two pre-destroy calls across the two cycles. The Health integration test verified a fresh Vert.x instance and fresh check registries and invoked a discovered liveness check after restart.

The isolated JPMS reruns matched every inventoried test method. Both lanes loaded the newly built Inject and Client JARs, and Health also loaded the updated Health JAR.

| Local run ID | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| `lifecycle-restart-config` | 378 | 0 | 0 |
| `lifecycle-restart-health` | 28 | 0 | 0 |

The full Inject module suite reported four errors in `DefaultScanExclusionsTest`. All four also reproduced on the pre-change Inject revision because its JPMS descriptor omits the module-exclusion service provider. The 14 shutdown and framework lifecycle tests passed.

### Scan exclusions and Jakarta Inject

Restoring the JPMS service declaration for `GuiceDefaultModuleExclusions` fixed all four exclusion errors. The full Inject suite passed all 50 tests, including all five `DefaultScanExclusionsTest` cases and the same-JVM restart test.

The Jakarta Inject 2.0.1 factory initially failed during setup on four provider keys for seats and tires. Guiced CDI now supplies the Jakarta provider adapter through a Guice SPI. The core-only regression test verifies native provider injection and the missing Jakarta binding when only the Jakarta API is present. The Jakarta Inject JPMS lane grants Guice a read edge to the classpath containing the official test fixture. The factory enables its optional static and private-member tests.

All three diagnostic runs resolved the same Guice, CDI and Inject binaries.

| Local run ID | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| `provider-adapter-jakarta-inject` | 61 | 0 | 0 |
| `provider-adapter-config` | 378 | 0 | 0 |
| `provider-adapter-health` | 28 | 0 | 0 |

### Named module inclusions

Guiced discovery accepts resolved module names from application registration, the module-inclusion SPI and `GUICEDEE_SCAN_INCLUDE_MODULES`. A named JVM entry module supplies the default for a launch with no registrations. The worker checks the module name in its actual scan results. The embedded protocol resolves the deployment in a child layer.

| Local run ID | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| `named-modules-jakarta-inject` | 61 | 0 | 0 |
| `named-modules-config` | 378 | 0 | 0 |
| `named-modules-health` | 28 | 0 | 0 |

The separate archive-isolation test passed all seven cases across two live deployments and a redeployment. The embedded protocol also passed all four cases of `CDIPlainInjectionTest`. Module test totals were Client 160, Inject 43, CDI 18, Config 10 and Health 14, with zero failures or skips. The Inject suite replaces the former exclusion and classpath-source tests with checks for named-module selection, SPI contributions, unnamed anchors and unresolved names.

### CDI Lite managed-bean lookup

The first repeated failure in the named-module baseline was an unsupported `BeanContainer.getBeans(Type, qualifiers)` call. It also prevented Arquillian from supplying CDI test parameters. Guiced CDI now builds managed-bean metadata from Guiced's module scan and `IGuiceDiscovery` registrations. Lookup uses bean types and qualifiers, resolution considers enabled alternatives, and contextual references use the selected implementation's Guice binding.

The pinned TestNG engine selected the same 718 methods across 294 classes in each run. The table counts selected method identifiers, with a failed invocation taking precedence over skips and passes. Surefire also records Arquillian setup failures and skips separately.

| Local run | Passed | Failed | Skipped | No method result |
| --- | ---: | ---: | ---: | ---: |
| `named-modules-cdi-lite` | 11 | 492 | 206 | 9 |
| `cdi-lite-bean-lookup` | 162 | 417 | 139 | 0 |

The final JPMS run executed tests in the same module as their deployed beans and isolated each parallel Surefire launcher's temporary directory. All 294 classes produced reports. The raw Surefire totals were 162 passed, 556 failed and 278 skipped, including setup records. Both harness changes contribute to the difference between the runs.

`BeanByTypeTest` went from 0/6 to 6/6 and `BeanContainerTest` from 1/9 to 9/9. An independent SPI-only test verifies that qualified lookup returns the selected implementation and excludes an unregistered class. All 19 CDI module tests passed. The Config, Health and Jakarta Inject regressions passed 378/378, 28/28 and 61/61.

`BeanContainerInjectionTest` still reports missing Guice bindings for `Instance<Object>` and `BeanContainer`. The five methods in `ConstructorInterceptionTest` stop at unresolved `Instance<T>` parameters before their constructor interception assertions. These are open results.

### CDI Lite BeanContainer and Instance injection

Guiced CDI binds `BeanContainer` and `BeanManager` to the same adapter. Its Guiced module registers typed `Instance<T>` providers for discovered injection sites. The module uses the existing module scan or `IGuiceDiscovery` registrations. Injected instances, `BeanContainer.createInstance()`, and `CDI.current().select(...)` use the same type and qualifier resolution. Explicit Guice providers remain available for uses such as qualified MicroProfile Config mappings.

The archive worker now enables Java assertions in the JVM that executes the deployed test. Earlier runs omitted that flag. The `instance-lookup-cdi-lite` run uses the pinned official selection and records setup outcomes separately from selected methods.

| Official selection | Passed | Failed |
| --- | ---: | ---: |
| Bean container injection, lookup and by-type lookup | 16 | 0 |
| Dynamic lookup | 13 | 0 |
| Built-in Instance metadata and injection | 3 | 0 |
| Raw Instance deployment rejection | 6 | 0 |
| Dynamic lookup handles and destruction | 2 | 8 |
| Constructor interception across seven classes | 1 | 15 |

All five methods in `ConstructorInterceptionTest` obtain their `Instance<T>`, construct the target, and reach the action-sequence assertion. Each observes only the target constructor. The expected sequences include one or two interceptor callbacks. The passing return-value test checks the bean's resulting name and can pass without a callback. The two parameter-replacement cases also require a CDI producer for the constructor dependency `BravoParameter`.

The CDI module's SPI-only regression covers an inherited generic field, a constructor parameter with no matching bean, a qualified initializer with multiple matching beans, and lazy handle creation. Remaining lifecycle failures exercise dependent destruction and request/application context operations. Guice injection sites still accept a single binding annotation. Programmatic CDI selection accepts multiple qualifiers.

The actual ActivityMaster WalletModule resolved `IWalletService`, `IWalletService<?>` and `IWalletService<WalletService>` to `WalletService` through both Guice and CDI on JPMS. A CDI contextual reference for `Instance<IWalletService<?>>` also resolved the service. A module regression test follows the Mail private-module pattern and verifies singleton identity across all three exposed keys. The CDI adapter only bypasses explicit Guice key lookup while a Java type variable remains unresolved. Guice accepts a wildcard key such as `IWalletService<?>`.

All 294 CDI Lite classes produced reports for all 718 selected methods. The selected-method totals were 158 passed, 427 failed and 133 skipped. Surefire also counted Arquillian setup and teardown invocations, giving raw totals of 158 passed, 560 failed and 266 skipped. Compared with the earlier run, 31 methods moved to passing and 35 previously passing methods failed with the updated runtime and worker assertions.

Final verification passed all 21 CDI module tests, 378 Config TCK tests, 28 Health TCK tests and 61 Jakarta Inject TCK tests.

### CDI Lite constructor interception

Guice now exposes `TypeEncounter.bindConstructorInterceptor` for an exact constructor using the existing AOP Alliance interface. Guiced CDI discovers priority-enabled constructor interceptors through the module scan or `IGuiceDiscovery` and applies them to discovered managed beans. The chain receives injected arguments, calls the existing construction proxy, and completes before member injection. CDI callers receive unchecked application exceptions from managed-bean construction.

The JPMS run `around-construct-cdi-lite` passed 13 of 16 selected constructor-interception methods across seven classes, with three failures and zero skips. The previous build passed 1 of 16 with the same archive-worker assertion settings.

| Official class or package | Passed | Failed |
| --- | ---: | ---: |
| ConstructorInterceptionTest | 5 | 0 |
| AroundConstructTest with constructor bindings | 2 | 1 |
| AroundConstructTest with type bindings | 2 | 1 |
| AroundConstructLifeCycleTest | 2 | 0 |
| AroundConstructInterceptorReturnValueTest | 1 | 0 |
| SingleInterceptorInstanceTest | 0 | 1 |
| AroundConstructOrderTest | 1 | 0 |

Both parameter-replacement cases fail before callback invocation because Guice cannot supply the constructor argument from the deployment's CDI `BravoParameterProducer`. Independent Guice and SPI-only CDI module tests exercise argument replacement with an explicitly bound argument. The remaining lifecycle case expects the same interceptor instance to handle construction and a later business-method call. The current automatic registration covers constructor callbacks. Business-method registration remains explicit.

The Guice module passed 15 tests and the CDI module passed 22. The ActivityMaster WalletModule probe again resolved the raw, wildcard and self-typed Guice and CDI keys. Its `Instance<IWalletService<?>>` lookup returned `WalletService`.

Regression runs passed all 43 Guiced Inject module tests, 378 Config TCK tests, 28 Health TCK tests and 61 Jakarta Inject TCK tests. The core constructor test also passed with Guice bytecode generation disabled.

All 294 classes produced reports for the same 718 selected CDI Lite methods. The final selected-method totals were **172 passed, 413 failed and 133 skipped**. Fourteen methods moved from failed to passed compared with `instance-lookup-cdi-lite`, and every previous pass stayed green. Raw Surefire totals including Arquillian configuration invocations were 172 passed, 546 failed and 266 skipped.

### CDI Lite producer and method interception

All 16 selected methods in the seven official `aroundConstruct` classes passed on JPMS. In both `AroundConstructTest.testReplacingParameters` deployments, the CDI module discovers `BravoParameterProducer` in the selected archive. Guice resolves its producer method before invoking the constructor interceptor, which can then replace the supplied parameter. In `SingleInterceptorInstanceTest`, the same interceptor handles construction and the subsequent business-method call through Guice AOP.

The SPI-only CDI regression uses a qualified `List<String>` producer with an injected parameter, two dependent targets, and a business call on another thread. It checks that each target starts with its own interceptor state and retains it across calls. A scoped producer also reuses the provider supplied by a registered Guice scope.

The final JPMS run `producer-aop-final-cdi-lite` reported all 718 selected methods across 294 classes. **215 passed, 372 failed and 131 skipped.** All 172 passes from `around-construct-cdi-lite` stayed green. Forty-one failures and two skips moved to passing. Raw Surefire totals, which also count Arquillian configuration invocations, were 215 passed, 503 failed and 262 skipped.

The Guice core, Guiced CDI and Guiced Inject module suites passed 15, 23 and 43 tests respectively. The JPMS regression runs passed 378 Config, 28 Health and 61 Jakarta Inject tests with zero skips. Remaining interceptor failures include target-class callbacks. In `AroundInvokeInterceptorTest.testBusinessMethodIntercepted`, the external interceptor chain ran and the expected `SuperFoo` callback was absent.

### CDI Lite target-class method interception

The Guiced CDI listener registers target-class `@AroundInvoke` methods through Guice AOP. The official `AroundInvokeInterceptorTest.testBusinessMethodIntercepted` now observes the five external callbacks, then `SuperFoo`, `MiddleFoo` and `Foo`, in that order. The three access tests cover protected, package-private and private target callbacks. `AroundInvokeOrderTest` also verifies ordering by checking the return value at each step as the chain unwinds.

The SPI-only module tests exercise callback receiver identity, shared context data, and argument replacement. They also check that an unannotated override suppresses an inherited callback, while private callbacks of the same name on different classes both run.

All eight selected methods in the five `aroundInvoke` classes passed in `target-callback-final-cdi-lite`. Six failed in the previous run. The exception fixture checks that a second `proceed()` after a caught failure re-enters the next interceptor. The mixed lifecycle and constructor interception groups retained their previous passes.

| Official test class | Passed |
| --- | ---: |
| AroundInvokeInterceptorTest (SuperFoo hierarchy) | 1 |
| AroundInvokeAccessInterceptorTest | 3 |
| AroundInvokeOrderTest | 1 |
| ExceptionTest (aroundInvoke) | 2 |
| SingleInterceptorInstanceTest (construction and business method) | 1 |

Across the same 718 selected CDI Lite methods and 294 classes, **221 passed, 366 failed and 131 skipped**. All 215 previous passes stayed green. The raw Surefire totals including Arquillian configuration invocations were 221 passed, 497 failed and 262 skipped. The CDI module passed all 24 tests. The final JPMS regression runs passed all 378 Config tests and all 28 Health tests.

### CDI Lite lifecycle callback interceptors

Guiced CDI keeps the injection-point mapping for ordinary `@PostConstruct` methods. Its type listener takes responsibility for the managed bean's zero-argument initializers at the end of member injection. A matching class-level lifecycle interceptor can then call `InvocationContext.proceed()` around those initializers, short-circuit them, or catch their exceptions. Constructor, business and lifecycle interception use the same per-target interceptor instances.

Explicit CDI destruction removes the target's callback from its injector. Guiced discovers one `IGuicePreDestroy` implementation through JPMS or the classpath service file and caches it in the usual service list. The hook looks up the existing injector at shutdown and drains its remaining callbacks. A forked regression covers explicit destruction, repeated shutdown, and a second injection lifecycle in the same JVM.

The `lifecycle-final-cdi-lite` JPMS run passed 17 of 19 selected methods across the six lifecycle classes, up from 2 of 19. The two remaining failures are `LifecycleCallbackInterceptorTest.testPostConstructInterceptor` and `testPreDestroyInterceptor`. Both reach the request-scoped `Cow` fixture and fail during lookup because the injector has no `@RequestScoped` binding. The archive worker also needs a request lifetime for that binding.

| Official class | Passed | Failed |
| --- | ---: | ---: |
| InterceptorLifeCycleTest | 2 | 0 |
| LifecycleCallbackInterceptorTest | 7 | 2 |
| LifecycleInterceptorDefinitionTest | 2 | 0 |
| LifecycleCallbackInterceptorExceptionTest | 3 | 0 |
| PostConstructOrderTest | 1 | 0 |
| OverridenLifecycleCallbackInterceptorTest | 2 | 0 |

Across all 294 classes and 718 selected CDI Lite methods, the final run recorded **245 passed, 342 failed and 131 skipped**. All 221 previous passes stayed green, and 24 previously failing methods passed. Raw Surefire totals including Arquillian configuration invocations were 245 passed, 473 failed and 262 skipped. Regression runs passed all 378 Config, 28 Health, 61 Jakarta Inject, 26 CDI module, 43 Guiced Inject module and 15 Guice core tests.

### CDI Lite request and dependent contexts

`BindScopeProvision` maps `@RequestScoped` to the existing Guiced call. Guice and CDI share the request binding key, including a qualified producer key. Nested entries join the call. The outermost exit invokes CDI destruction through `IOnCallScopeExit`. The CDI module regression also exercises explicit destruction followed by a new lookup within the same call and verifies that an old handle cannot destroy its replacement.

Both `LifecycleCallbackInterceptorTest.testPostConstructInterceptor` and `testPreDestroyInterceptor` passed with the request-scoped `Cow`. The six lifecycle classes now pass all 19 selected methods. Four previously failing request tests also passed. They cover inactive access, lookup without a creational context, destruction with the original creational context and lookup after destruction.

The next batch exposed the existing `@Dependent` / Guice `NO_SCOPE` binding through the CDI context API. `DependentContextTest` advanced from 3 to 10 passes across 24 selected methods. The additional passes cover scope identity, activity, fresh creation, lookup without creation and a dependent producer owner. Remaining failures include ownership and destruction of injected dependents.

`AlterableContextTest.testRequestScopedComponent` reaches its post-destruction assertion. The callback runs, but the test retains a reference and expects it to dispatch to the replacement instance. Guiced currently returns the concrete request instance. A separate combined lookup test reaches the missing application-context API. The existing application singleton binding still supplies ordinary Guice lookups.

The harness regression uses field injection and two Arquillian methods to check per-method identity on both the local protocol and the JPMS archive protocol. Its counts are separate from the official selection.

The JPMS run `request-final-cdi-lite` reported all 718 selected methods across 294 classes. **272 passed, 315 failed and 131 skipped**. All 245 previous passes stayed green and 27 previously failing methods passed. Raw Surefire totals including Arquillian configuration invocations were 272 passed, 446 failed and 262 skipped.

| Regression suite | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| MicroProfile Config | 378 | 0 | 0 |
| MicroProfile Health | 28 | 0 | 0 |
| Jakarta Inject | 61 | 0 | 0 |
| Guiced CDI module | 26 | 0 | 0 |

### CDI Lite request client proxies

`AlterableContextTest.testRequestScopedComponent` now passes all three destroy-and-recreate cycles through one held reference. Guice AOP generates the class proxy. Each forwarded call uses the real target in the current CallScope so method interceptors and lifecycle callbacks run on that target. `Context.get(bean)` still exposes the actual contextual instance. The other two methods in the class exercise the application context, where the CDI adapter still lacks an alterable context for its Guice singleton binding.

Both methods in `ClientProxyTest` passed with the porting adapter delegating to runtime proxy recognition. All five methods in `UnproxyableManagedBeanTest` passed. They cover a final class, a private constructor, and package-private, protected and public final methods. The CDI module regression exercises a qualified interface producer, concrete class injection, inactive calls, explicit destruction and reuse of one reference across calls.

The `proxy-verified-cdi-lite` JPMS run reported all 718 selected methods across 294 classes. **281 passed, 306 failed and 131 skipped**. Nine previously failing methods passed, including the request case of `DestroyingNormalScopedInstanceTest`. All 272 previous passes stayed green. Raw Surefire totals including Arquillian configuration invocations were 281 passed, 437 failed and 262 skipped.

The same build passed all 378 Config, 28 Health, 61 Jakarta Inject, 26 CDI module and five porting contract tests. With Guice bytecode generation disabled, a separate JPMS probe verified that concrete proxy creation reports an unproxyable type and interface proxy invocation still checks for an active request.

### CDI Lite alterable application context

The injector owns one application context. A held client proxy resolves its target through a Guice singleton provider. Destroying that target retires the provider and runs its destruction callback. The next call through the reference creates the next target. Programmatic lookup without a creational context can inspect the existing target without causing creation.

| Official test class | Previous passes | Current passes | Selected |
| --- | ---: | ---: | ---: |
| AlterableContextTest | 1 | 3 | 3 |
| GetFromContextualTest | 0 | 1 | 1 |
| DestroyingNormalScopedInstanceTest | 2 | 4 | 4 |
| InstanceHandleTest | 2 | 4 | 4 |

All 13 methods in `DynamicLookupTest` pass. Lookup and iteration through an interface preserve the concrete bean type when its implementation is proxyable. The CDI module regression covers concurrent first use, qualified producer and alias lookups, explicit destruction, injector shutdown and restart. A worker thread can initialize a replacement target before it has made any other Guice call.

The `app-verified-cdi-lite` JPMS run reported **291 passed, 296 failed and 131 skipped** across the same 718 selected methods in 294 classes. All 281 previous passes held. Alongside the seven additional passes in the table, three circular constructor injection tests passed with lazy application references. Raw Surefire totals including Arquillian configuration invocations were 291 passed, 427 failed and 262 skipped.

Dynamic lookup now passes 31 of 32 methods. The remaining failure, `DestroyingDependentInstanceTest.testDestroyingDependentInstances`, observed zero of ten expected dependent destructions. The application context and its shutdown order were also exercised by the CDI module suite (27 passed), Config (378 passed), Health (28 passed) and Jakarta Inject (61 passed).

### CDI Lite dependent ownership

All 32 selected dynamic lookup methods passed, including both methods in `DestroyingDependentInstanceTest`. The ten parents and ten injected children each received one destruction callback. Their request-scoped dependency stayed live. The CDI module regression also destroys one dynamically acquired child early, destroys the owner through a handle, and shuts down the injector twice. Each dependent callback runs once. A failed constructor also releases the child it had already received.

`DependentContextTest` advanced from 10 to 18 passes across 24 methods. The new passes cover direct and nested dependents, creational-context release, interceptor dependencies, and cleanup of dependent producer owners. Guiced discovers producer fields through the same class index as producer methods. The six remaining failures in this class are split between observer invocation and disposer invocation, three methods each. In adjacent classes the single observer-injected lookup test and both `@TransientReference` tests still fail.

The `own-verified-cdi-lite` JPMS run reported **314 passed, 273 failed and 131 skipped** on the unchanged selection of 718 methods in 294 classes. All 291 previous passes held and 23 previously failing methods passed. Raw Surefire totals including Arquillian configuration invocations were 314 passed, 404 failed and 262 skipped. The regression runs passed all 27 CDI module, 378 Config, 28 Health and 61 Jakarta Inject tests.

### CDI Lite observer and disposer invocation

`DependentContextTest` passed 24 of 24 selected methods, up from 18. Its six previous failures checked context activity, fresh dependent receivers and arguments on consecutive invocations, and destruction after observer and disposer completion. `BuiltinInstanceDependentObjectTest` also passed. It obtains a dependent bean from the observer’s injected `Instance<T>` and verifies destruction after notification.

The focused rerun passed all six `DisposesMethodCalledOnceTest` methods, the disposed-parameter position test, both `ObserverNotificationTest` methods, all 32 dynamic lookup methods, all nine lifecycle interceptor methods and all three alterable-context methods. The CDI module regression checks cleanup after an observer throws and distinct product lifetimes when two dependent lookups return the same object. One handle is destroyed explicitly and Guiced shutdown disposes the other. The two adjacent `@TransientReference` tests still fail. This run exercises synchronous events from `BeanContainer.getEvent()`. Asynchronous delivery, event metadata injection and transaction synchronization remain separate TCK work.

The `callback-release-cdi-lite` JPMS run reported **393 passed, 208 failed and 117 skipped** across the same 718 selected methods in 294 classes. All 314 previous passes held. Of the 79 additional passes, 65 previously failed and 14 previously skipped. Raw Surefire totals including Arquillian configuration invocations were 393 passed, 325 failed and 234 skipped. Config passed 378 of 378, Health 28 of 28, Jakarta Inject 61 of 61 and the CDI module 27 of 27.

### CDI Lite transient references

Both methods in `DependentTransientReferenceDestroyedTest` now pass. The constructor and initializer test observes two early destructions and then two ordinary dependent destructions on owner release. The producer test exercises the same distinction on two parameters of the same type.

Guiced CDI reuses the lifecycle registry’s invocation capture for each marked argument. Guice’s neutral type-encounter hook brackets the actual constructor or initializer invocation. CDI producer methods use their existing argument keys. The CDI module tests check the timing before the next initializer and before post-construction, a throwing private initializer, and an application reference and singleton alias that remain live.

The regressions also cover a transient constructor argument on an enabled interceptor, failure while resolving a later constructor argument, and two dependent producer calls returning the same Java object. The disposer runs once for each call at the end of its own lifetime.

The focused run passed all 80 methods, including all 27 dependent-context methods and all 32 dynamic lookup methods. The full `transient-verified-cdi-lite` run reported **395 passed, 206 failed and 117 skipped** across the same 718 selected methods in 294 classes. Comparing individual methods with `callback-release-cdi-lite` confirmed that the two transient-reference tests were the only changes. Raw Surefire totals including Arquillian configuration invocations were 395 passed, 323 failed and 234 skipped.

The module suites passed all 16 Guice Core, 43 Guiced Inject and 27 Guiced CDI tests. The JPMS regression runs passed all 378 Config, 28 Health and 61 Jakarta Inject tests.

### CDI Lite interceptor binding resolution

`InterceptorBindingResolutionTest` passed all three methods and `InterceptorBindingTypeWithMemberTest` passed all three. The first class compares `BeanManager.resolveInterceptors()` with callbacks on a business method, constructor and bean lifecycle. The second checks binding member equality and `@Nonbinding`. Guiced detects conflicting non-repeatable binding values supplied by two stereotypes or two composed bindings during deployment. Both invalid-archive tests pass.

The focused JPMS run passed all 104 selected methods. These comprise the 65 methods under `org.jboss.cdi.tck.interceptors.tests`, all 27 dependent-context methods, all 11 methods in `InterceptorDefinitionTest`, and `StereotypeWithMultipleInterceptorBindingsTest`. The last test checks that a class-level binding overrides the value supplied by a stereotype while the stereotype’s other binding still applies. The CDI module passed all 28 tests, including an SPI-only regression that creates and invokes a resolved interceptor with the caller’s invocation context, verifies repeated bindings in its metadata and rejects invalid lookup arguments.
