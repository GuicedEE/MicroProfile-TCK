# JWT 2.1 and 2.2 on the Guiced JPMS lane

Local runs `jwt8-21` and `jwt8-22`, 2026-12-25, Windows 11, Oracle JDK 25+37, Maven 4.0.0-rc-7 wrapper, Guiced 2.9.0-SNAPSHOT, with the
Guiced CDI bridge. The candidates are the pushed commits microprofile-jwt `67c09bb`, RestServices `9680987` and MicroProfile-TCK `128bb26`,
each exported with `git archive` into a scratch directory and built in a private Maven layer. [Machine-readable result](jwt-2.1-verified-jpms.json).

| Suite | Upstream | Status | Passed | Failed | Skipped | Classes run |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| jwt-2.1 (MicroProfile 7.1 target) | `microprofile-jwt-auth-tck:2.1:tests`, SHA-256 `fa4648a5...886d` | PASSED_DIAGNOSTIC, suite gate PASS | 200 | 0 | 0 | 45 |
| jwt (2.2 diagnostic, kept separate) | `microprofile-jwt-auth-tck:2.2:tests`, SHA-256 `3aee461a...6970e` | FAILED, suite gate BLOCKED | 208 | 2 | 0 | 47 |

`PASSED_DIAGNOSTIC` carries no certification credit. The keys and tokens are the disposable fixtures inside the official TCK JARs. Requests go
over real HTTP to a Guiced Vert.x server, and the JWT module answers 401 for a bad signature, an expired token or a wrong issuer, and 403
for a missing role. Run `jwt7` (earlier, before these rework commits) showed 200 passed for jwt-2.1 with four classes reporting no results,
and 206 passed with 4 failed for 2.2.

## Applicability dispositions (jwt-2.1)

Four inventoried classes select no methods under the official base suite. They are explicit `applicability` entries in
[matrix.json](../matrix.json). The runner does not execute them, prints them in the run summary and never counts them as passes. This follows
the approved target (base groups and exclusions kept, full-suite EE container integrations outside it) and does not change scope.

| Class | Methods | Disposition | Reason |
| --- | ---: | --- | --- |
| `EjbTest` | 3 | `NOT_APPLICABLE_OPTIONAL_CONTAINER` | Group `ejb-optional`. Not in the base suite. Optional EJB container integration. |
| `SubjectTest` | 1 | `NOT_APPLICABLE_OPTIONAL_CONTAINER` | Group `jacc-optional`. Not in the base suite. Optional JACC integration. |
| `ServletTest` | 2 | `NOT_APPLICABLE_OPTIONAL_CONTAINER` | Group `servlet-optional`. Not in the base suite. Optional Servlet container integration. |
| `TokenUtilsExtraTest` | 6 | `EXCLUDED_BY_OFFICIAL_SUITE` | The base suite lists the class but excludes its group `utils-extra`, which carries all 6 methods. |

## Incomplete or failing cases (jwt 2.2 diagnostic)

- `RolesAllowedTest.testNeedsGroup1Mapping` and `RolesAllowedSignEncryptTest.testNeedsGroup1Mapping` fail with 403 for 200. They belong to the
  `ee-security` group, which needs container role mapping. The diagnostic lane keeps its historical selection, so they stay reported failures.
- `RsaAndEcSignatureAlgorithmTest` (2 methods) now pass. The upstream archive does not add `/rs256es256.jwk`, the file its key location names.
  Embedded containers share one flat classpath with the tests JAR (Quarkus' Arquillian adapter bootstraps its test application with a flat class path), so the harness copies the public key set unchanged
  from the official 2.2 tests JAR into the deployment module (`tck.deployment.test.resources`). Upstream artifacts are not altered and the
  gap is not reported upstream. Note for the eventual TCK submission: the official WAR alone does not carry that file, and these two methods depend on the
  harness supplying it.
- `PublicKeyAs{PEM,JWK}LocationURLTest` call their own server from a resource method. The lane sets `guicedee.rest.blocking=worker`, an opt-in
  REST key. See the REST dispatch note in the issue evidence.

## Inputs that are not published

`com.guicedee.services:resteasy-core:2.9.0-SNAPSHOT` is not published. It was built from Services origin/master `d7070431` with only the version
bumped from 2.8.0. The other 2.9.0-SNAPSHOT jars on the tail are local builds in `~/.m2`. Every resolved `com.guicedee` jar has its SHA-256 in the JSON.

The `com.guicedee:jwt` module's own tests at `67c09bb` ran 46 tests with 0 failures (including the Docker Keycloak JWKS integration and rotation
tests), and `com.guicedee:rest` at `9680987` ran 116 with 0 failures.

Gaps: Windows local lane only, no Linux/WSL lane and no hosted CI. Raw logs and Surefire XML are not committed. Their SHA-256 values, through the
hash of each `result.json` (which lists every raw file's hash), are in the JSON.
