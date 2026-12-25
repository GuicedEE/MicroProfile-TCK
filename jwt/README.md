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
Two `RsaAndEcSignatureAlgorithmTest` methods fail too. Upstream packaging disposition: the official deployment
(`RsaAndEcSignatureAlgorithmTest.war`) adds `META-INF/microprofile-config-rsa-ec.properties`, whose
`mp.jwt.verify.publickey.location=/rs256es256.jwk` names a file that the test never adds to the archive. The file exists only
at the root of the tests JAR (2.2 tests JAR SHA-256 `3aee461a69e3d5cb8852bf17861dcabee1b97af835db6c229678d7544496770e`), so the
unmodified WAR cannot satisfy its own key location in the Guiced lane, where the deployment module holds only the archive
content, and Guiced answers 401. These two methods are a documented limitation of the
upstream artifact, not a pass, and the upstream artifact is left unaltered. They are not reported upstream.
The two public key location classes call their own server from a resource method. `prepare_jpms.py` therefore starts the
deployments with `-Dguicedee.rest.blocking=worker`, which moves blocking resource methods to Vert.x workers. Keep
`--isolate-suite` so that a hung class ends at the class deadline.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.
