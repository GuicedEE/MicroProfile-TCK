# jwt-2.1

Official artifact: `org.eclipse.microprofile.jwt:microprofile-jwt-auth-tck:2.1:tests`
(SHA-256 `fa4648a58beeba1ea1d4d4eb28e7d9578e7fee23fc7654b399be72c10a28886d`).
Guiced runtime: `com.guicedee:jwt`. Engine: testng.

This is the platform lane for the MicroProfile 7.1 target, which requires JWT 2.1. The [jwt](../jwt/README.md) module keeps
the JWT 2.2 diagnostic result separately.

Selection: the classes and groups of the JAR's own `suites/tck-base-suite.xml`. The module lists the same 46 classes,
includes the groups `arquillian`, `utils`, `jwt`, `jaxrs`, `cdi`, `cdi-json`, `cdi-provider` and `config`, and excludes
`utils-extra`. The `ee-security` group, which needs container role mapping, is outside the base suite and the target. A
class filter such as `-Dtest=...` keeps the group selection, so each class can also run on its own.

The deployments keep their `mp.jwt.*` configuration in the WAR root `META-INF`, and the keys are the disposable keys that ship
inside the TCK JAR. The suite needs the JPMS lane with the Guiced CDI bridge, Config, REST, JWT and Jakarta JSON Processing:

```sh
python scripts/prepare_jpms.py --suite jwt --with-cdi
python scripts/run_tcks.py --suite jwt-2.1 --with-cdi --isolate-suite jwt-2.1 --jvm-args-file target/jpms-jwt-with-cdi/jvm.args
```

The lane starts the deployments with `-Dguicedee.rest.blocking=worker` (set by `prepare_jpms.py`). Two classes, the
public key location tests, call their own server over HTTP from a resource method. Guiced REST runs resource methods on
the Vert.x event loop by default, which cannot serve that nested request, so this mode moves blocking methods to workers.
`--isolate-suite` is still advised so that a hung class ends at the class deadline instead of the whole suite.

Four classes of the selection report no results by design: `EjbTest`, `SubjectTest` and `ServletTest` test container
integration that is not in the base suite, and every method of `TokenUtilsExtraTest` is in the excluded `utils-extra` group.
The inventory lists them as candidates, so the run records them as `BLOCKED_NO_RESULTS` and the suite gate stays blocked.

Blocked, skipped and unobserved tests do not count as passes.
