# JWT 2.1 and 2.2 on the Guiced JPMS lane

Local run `jwt7`, 2026-12-25, Windows 11, Oracle JDK 25+37, Maven 4.0.0-rc-7 wrapper, Guiced 2.9.0-SNAPSHOT, with the Guiced CDI
bridge. [Machine-readable result](jwt-2.1-verified-jpms.json).

| Suite | Upstream | Status | Passed | Failed | Skipped |
| --- | --- | --- | ---: | ---: | ---: |
| jwt-2.1 (MicroProfile 7.1 target) | `microprofile-jwt-auth-tck:2.1:tests`, SHA-256 `fa4648a5...886d` | BLOCKED_NO_RESULTS | 200 | 0 | 0 |
| jwt (2.2 diagnostic, kept separate) | `microprofile-jwt-auth-tck:2.2:tests` | FAILED | 206 | 4 | 0 |

The keys and tokens are the disposable fixtures inside the official TCK JAR. Requests go over real HTTP to a Guiced Vert.x
server, and the JWT module answers 401 for a bad signature, an expired token or a wrong issuer, and 403 for a missing role.

Incomplete cases and their dispositions:

- `jwt-2.1`: `EjbTest`, `SubjectTest` and `ServletTest` are outside the official base suite, and every method of
  `TokenUtilsExtraTest` is in the excluded `utils-extra` group. They report no results, so the suite gate stays blocked.
- `jwt`: the two `testNeedsGroup1Mapping` methods belong to the `ee-security` group, which needs container role mapping.
- `jwt`: `RsaAndEcSignatureAlgorithmTest` (2 methods) fails with 401 because the upstream 2.2 WAR does not package
  `rs256es256.jwk`, the file its key location names. A candidate upstream fixture defect, not yet reported.

The `com.guicedee:jwt` module's own tests ran 46 tests with 0 failures, including the Docker Keycloak JWKS integration and rotation tests.

Gaps: this is a Windows lane and the Linux/WSL lane was not run. Per-class isolated results are `PASSED_DIAGNOSTIC`, which carries
no certification credit. Raw logs stay in `target/runs/jwt7`.
