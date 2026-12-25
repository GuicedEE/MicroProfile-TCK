# jwt-2.1

Official artifact: `org.eclipse.microprofile.jwt:microprofile-jwt-auth-tck:2.1:tests`
(SHA-256 `fa4648a58beeba1ea1d4d4eb28e7d9578e7fee23fc7654b399be72c10a28886d`).
Guiced runtime: `com.guicedee:jwt`. Engine: testng.

This is the platform lane for the MicroProfile 7.1 target, which requires JWT 2.1. The [jwt](../jwt/README.md) module keeps
the JWT 2.2 diagnostic result separately.

Selection: the classes and groups of the JAR's own `suites/tck-base-suite.xml`, less the one class that the suite itself
excludes (see the applicability dispositions below). The module lists 45 classes, includes the groups `arquillian`, `utils`, `jwt`, `jaxrs`, `cdi`, `cdi-json`, `cdi-provider` and `config`, and excludes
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

Four inventoried classes select no methods under the official base selection. They are recorded as explicit applicability
dispositions in the `applicability` entries of [matrix.json](../matrix.json). The runner does not execute them, copies the
dispositions into the suite result and the run `SUMMARY.md`, and never counts them as passes. `validate.py` rejects an entry
that is incomplete or names an unknown class.

| Class | Methods | Disposition | Reason |
| --- | ---: | --- | --- |
| `EjbTest` | 3 | `NOT_APPLICABLE_OPTIONAL_CONTAINER` | Group `ejb-optional`. Not in the base suite. The full suite runs it only as optional EJB container integration. |
| `SubjectTest` | 1 | `NOT_APPLICABLE_OPTIONAL_CONTAINER` | Group `jacc-optional`. Not in the base suite. Optional JACC integration. |
| `ServletTest` | 2 | `NOT_APPLICABLE_OPTIONAL_CONTAINER` | Group `servlet-optional`. Not in the base suite. Optional Servlet container integration. |
| `TokenUtilsExtraTest` | 6 | `EXCLUDED_BY_OFFICIAL_SUITE` | The base suite lists the class but excludes its group `utils-extra`, which carries all 6 methods. |

These dispositions follow the approved target, which keeps the base groups and exclusions and places full-suite EE container
integrations outside it. They do not change that scope. Running the optional groups would need a different, maintainer-approved
target.

Blocked, skipped and unobserved tests do not count as passes.
