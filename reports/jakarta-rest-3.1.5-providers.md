# Jakarta REST 3.1.5 provider and response run (Core Profile 10 selection)

Run `rest-final5`, local run, not CI. Windows 11 Pro 10.0.26300, Java(TM) SE Runtime Environment 25+37-LTS, Maven 4.0.0-rc-7 wrapper, Python 3.15.2.

Selection: Core Profile 10.0.1 rest-tck-suite (ee.jakarta.tck.coreprofile.rs.CoreProfileRestTCKSuite) over Jakarta REST TCK 3.1.5. Totals: 2654 methods, 2502 passed, 20 failed, 132 skipped. The 132 skipped methods are `@Disabled` in the upstream TCK sources.

Sources: rest `9f187af59a975086251f38a844c38540b24793d6` (the Jakarta REST provider subsystem, built from a `git archive` of that commit; 162 of its 163 unit tests ran and passed in that export; the opt-in timing test is skipped unless requested), rest jar sha256 `eec1ab820d653b3aa7514cd0bc957556ba9bfc55e3858c3573fab8f6f0180eda`. MicroProfile-TCK `55431f2` plus two local scratch patches that are not pushed (Windows tmpdir argument, retained runtime logs). Raw surefire hash and every failing method with its disposition are in `jakarta-rest-3.1.5-providers.json`.

Previous run `rest-final3` (rest `86b2905`) passed 2342 of 2654 with 180 failures, and `rest-base-2` (before the first round of work) passed 1784. This run passes 160 more methods than `rest-final3`, and no method that passed in either earlier run fails now.

## Dispositions of the 20 failed methods

| Gap | Methods | Reason |
|---|---|---|
| sebootstrap-excluded | 7 | SeBootstrap is unsupported by design. Guiced REST is started by the Guiced Vert.x web server and registers no SeBootstrap provider. Recorded as an applicability exclusion in matrix.json |
| multipart-raw-entity | 7 | Fails only on the multipart/form-data iteration: the Guiced web server body handler consumes multipart bodies as uploads, so no raw entity reaches the entity providers. Jakarta REST defines no multipart parsing |
| test-client | 3 | Client-side filter tests in the test JVM that read a Locale header from an aborted Response built by the Guiced RuntimeDelegate. Not investigated further; the Locale object stored in the header map is the suspected cause and is not verified; Client-side status exceptions in the test JVM; the deployment carries no server resource |
| test-client-writer | 1 | The RESTEasy client in the test JVM has no JSON-B writer for the application POJO; the server side is not involved |
| no-client-in-server | 1 | The Application subclass calls ClientBuilder.newClient() inside the server JVM, which has no Jakarta REST client implementation |
| signature | 1 | Jakarta REST signature test: the runtime lacks API classes the signature check requires |

`sebootstrap-excluded` is recorded in `matrix.json` as an applicability disposition (`UNSUPPORTED_BY_DESIGN`) for `ee.jakarta.tck.ws.rs.sebootstrap.SeBootstrapIT`. The official suite selection still runs the class, so the seven methods are reported here as failures rather than counted as passes.

`multipart-raw-entity` is a product gap. `application/x-www-form-urlencoded` bodies are rebuilt from the form attributes, but multipart bodies are consumed by the web server body handler and never reach the entity providers.

The three `test-client` entries and `test-client-writer` run in the test JVM against the RESTEasy client. They were triaged, not fixed, and the Locale header cause is a suspicion that was not verified.
