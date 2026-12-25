# jwt

Official artifact: `org.eclipse.microprofile.jwt:microprofile-jwt-auth-tck:2.2:tests`.
Guiced runtime: `com.guicedee:jwt`. Engine: testng.

This is the diagnostic lane on the JWT 2.2 API line. The platform lane for MicroProfile 7.1 is [jwt-2.1](../jwt-2.1/README.md).

Selection: All inventoried concrete test classes, including nested and inherited tests.

Run through the JPMS lane, because the classpath lane cannot start the Guiced context:

```sh
python scripts/prepare_jpms.py --suite jwt --with-cdi
python scripts/run_tcks.py --suite jwt --with-cdi --isolate-suite jwt --jvm-args-file target/jpms-jwt-with-cdi/jvm.args
```

The selection also holds the two `ee-security` methods that need container role mapping, so they are reported as failures.
`RsaAndEcSignatureAlgorithmTest` needs a file that its own archive does not carry. The official deployment
(`RsaAndEcSignatureAlgorithmTest.war`) adds `META-INF/microprofile-config-rsa-ec.properties`, whose
`mp.jwt.verify.publickey.location=/rs256es256.jwk` names a file that the test never adds to the archive. The file exists only
at the root of the 2.2 tests JAR (SHA-256 `3aee461a69e3d5cb8852bf17861dcabee1b97af835db6c229678d7544496770e`), the public RS256
and ES256 key set that an embedded container finds on the classpath it shares with that JAR. The Guiced deployment module holds only
the archive content, so `prepare_jpms.py` sets `-Dtck.deployment.test.resources=rs256es256.jwk` and the harness copies that
public fixture unchanged from the controller classpath into the module. Without it the two methods fail with 401.
The upstream artifact is not altered, the Guiced product needs no WAR support, and the gap is not reported upstream.
Note for the eventual TCK submission: these two methods depend on the harness supplying that file.
The two public key location classes call their own server from a resource method. Guiced REST dispatches by return type by
default, so blocking resource methods run on Vert.x workers and the lane sets no `guicedee.rest.blocking` option. Keep
`--isolate-suite` so that a hung class ends at the class deadline.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.
