# Arquillian deployment worker interface

Arquillian owns the test selection, the ShrinkWrap archive and the deployment lifecycle. `GuicedEEContainer` binds each archive to one live worker and returns that deployment's `ProtocolMetaData`. `DeploymentProtocol` uses the metadata to dispatch in-container tests. Arquillian client tests use the `HTTPContext` from the same deployment to reach the application.

## Shared contract

The process and HTTP workers share the following operations at the Arquillian boundary. `ProtocolMetaData` is the adapter boundary. The transport, process handle and on-disk files are worker implementation details.

| Operation | Input | Result and lifecycle |
| --- | --- | --- |
| Deploy | One Arquillian deployment and its packaged JAR or WAR, the selected Guiced runtime modules, explicit test support and configuration, and a controller-assigned bind address | A deployment-specific invocation target and an `HTTPContext` with scheme, host, port and application context path. Return the metadata after startup succeeds. A startup error fails the deployment and releases the partial runtime. |
| Invoke | Invocation target from that deployment's metadata, test class binary name and method name | One Arquillian `TestResult` with the test engine's status and failure cause. Resolve the class and enrich the test in the target deployment. Enter a Guiced call before enrichment and exit after the invocation, including on failure. A missing reply, transport error or deadline expiry is a failure. |
| Serve application requests | The target deployment's advertised HTTP endpoint and an application request | Route through that deployment's Guiced runtime. Keep the endpoint tied to the same deployment as the invocation target. Arquillian test invocation is a harness control operation, separate from the application's routes. |
| Undeploy | The deployed archive's identity | Retire its invocation target and release its listener and runtime. Wait for Guiced shutdown within the worker's deadline and report cleanup failures. Other deployments keep their state. A redeploy creates a fresh target and state. Container stop drains all remaining deployments. |

The HTTP worker must provide the same metadata, invoke against the addressed deployment and return the same result semantics. Its transport and routing are owned by [GuicedVertxWeb #2](https://github.com/GuicedEE/GuicedVertxWeb/issues/2). That work includes archive-specific context paths, required descriptor settings, TLS and cross-deployment request fixtures.

## JPMS process worker

`DeploymentProtocol` applies Arquillian archive processors and packages its auxiliary JARs under `META-INF/guiced-arquillian`. `ArchiveRuntime` exports the archive to a private working directory and starts one JVM. A JAR supplies its classes and resources directly. A WAR supplies `WEB-INF/classes` and `WEB-INF/lib` to one deployment module. `DeploymentModule` preserves service declarations and duplicate resource lookup. The JVM loads the deployment and Guiced on the module path. Its classpath contains the packaged Arquillian auxiliaries, the harness, explicit support and deployment resource directories. The controller's test classpath stays in the controller. The worker verifies that Guiced's scan includes exactly the deployed module.

The controller and worker exchange startup and invocation results in the deployment's private reply directory. Startup waits up to 45 seconds for the worker's result. Each invocation writes the class and method as two UTF values to the child's stdin and waits up to 180 seconds. The worker atomically publishes a serialized `TestResult`, which the controller consumes before sending another invocation to that worker. `ArchiveRemoteExtension` registers `GuicedEETestEnricher` in the child. It injects test members through Guice and, where enabled, resolves CDI parameters through the deployment's `BeanContainer`. `InvocationScope` wraps the Arquillian runner on a deployment Vert.x context.

The controller keys workers by archive instance. The first live archive uses the configured loopback port, and an overlapping archive receives a separate loopback port. The current worker advertises HTTP on `/` with TLS disabled. Undeploy closes stdin. EOF causes the worker to destroy its Guiced context and exit. The controller waits up to 35 seconds and forcibly stops a remaining process. Worker logs and deployment directories are retained under `target/deployments/` for diagnosis. A replacement archive starts a new JVM, so it does not depend on restarting a stopped Guiced context in the old worker.

## Local protocol and descriptors

With no `tck.deployment.modules` setting, Arquillian uses its in-process Local protocol. It loads one JAR or WAR in a child module layer and exposes root HTTP metadata. The parent loader remains visible and a second archive in the same adapter instance is rejected. Local invocation scope uses Arquillian's before and after events. Standalone `Descriptor` deployment is rejected. Archive resources are available through the deployment loader. Servlet descriptor behavior, including `web.xml` handling where required, belongs to the HTTP worker issue.

## Existing fixtures

[`ArchiveIsolationIT`](../config/src/test/java/com/guicedee/tck/isolation/ArchiveIsolationIT.java) starts an automatic WAR and a manually deployed JAR in one test class. It invokes tests inside both deployments, asserts that each sees its own injected configuration and service provider, checks that sibling classes and controller-only classes and resources are hidden, and replaces the JAR while the WAR retains its invocation counter.

The existing Health TCK `CDIProducedProceduresTest` uses Arquillian's advertised HTTP endpoint to verify the deployed application's liveness, readiness and startup checks. This exercises application HTTP on the existing JPMS process worker. The remaining HTTP worker behavior and teardown failure coverage are tracked in [GuicedVertxWeb #2](https://github.com/GuicedEE/GuicedVertxWeb/issues/2) and [TCK #10](https://github.com/GuicedEE/MicroProfile-TCK/issues/10).

### Verification on 7 December 2026

Run `tck6-worker-interface-20261207` tested harness revision [`c74e4e6`](https://github.com/GuicedEE/MicroProfile-TCK/commit/c74e4e67d3fb74d154a2c0a3cd4993de690e94a3) on Windows 11 x64 with Oracle JDK `25+37-LTS-3491`, Maven wrapper `4.0.0-rc-7` and Python `3.15.2`. Maven ran offline against the locally built Guiced `2.7.0-SNAPSHOT` artifacts. The full generated Config and Health module paths contained 59 and 64 artifacts respectively, and both passed `java --validate-modules`.

| Surefire report | Passed | Failed | Errors | Skipped | Raw XML SHA-256 |
| --- | ---: | ---: | ---: | ---: | --- |
| `CdiParameterEnrichmentTest` | 3 | 0 | 0 | 0 | `48d9ff1469b5b67afad2c9706d460241092c298a183887a9528e50f783e0d779` |
| `ArchiveIsolationIT` | 7 | 0 | 0 | 0 | `30de13b6f1f612a445cacc345d713d34d466a0449f1413b094d731bad17471e7` |
| `CDIProducedProceduresTest` | 3 | 0 | 0 | 0 | `8509efe91cb5d304c73252069207ce5ce850a949e4948951693363ab357ad956` |

Config logged clean Guiced shutdown in all three worker directories, one for each initial deployment and one for the replacement. Health logged the listener on port `41461` and clean shutdown. Its response payloads reported `DOWN` for readiness and `UP` for startup and liveness, with the expected CDI-produced check names.

Run from the repository root with the Guiced snapshots already installed. Surefire XML is under each module's `target/surefire-reports/`. Runtime logs are under each suite's `target/deployments/runtime-*/`. The preparation script records every resolved JAR and SHA-256 under `target/jpms-<suite>/manifest.json`.

```powershell
$env:MAVEN_ARGS = '-o'
.\mvnw.cmd -B -ntp -pl harness -am test
python scripts/prepare_jpms.py --suite config
python scripts/prepare_jpms.py --suite health
foreach ($suite in 'config', 'health') {
    $modulePath = (Get-Content "target/jpms-$suite/modulepath.txt" -Raw).Trim()
    java --validate-modules --module-path "$modulePath"
}
$configArgs = (Resolve-Path target/jpms-config/jvm.args).Path.Replace('\', '/')
$healthArgs = (Resolve-Path target/jpms-health/jvm.args).Path.Replace('\', '/')
.\mvnw.cmd -B -ntp -pl config -am test '-Dtest=ArchiveIsolationIT' `
    '-Dsurefire.failIfNoSpecifiedTests=false' '-Dtck.http.port=41460' "-Dtck.jvm.args=@$configArgs"
.\mvnw.cmd -B -ntp -pl health -am test '-Dtest=CDIProducedProceduresTest' `
    '-Dsurefire.failIfNoSpecifiedTests=false' '-Dtck.http.port=41461' "-Dtck.jvm.args=@$healthArgs"
```
