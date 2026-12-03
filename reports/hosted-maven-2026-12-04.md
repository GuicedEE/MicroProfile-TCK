# Hosted Maven 4 and JDK 25 verification

The hosted Ubuntu 26.04 runner started with a Maven cache miss. At commit `3cff9ae16211a02f42da74b97eaafcb14ec91d7d`, Temurin 25.0.5.1 and the Maven 4.0.0-rc-7 wrapper validated all 28 reactor projects. The runner installed the four official Core Profile support artifacts, verified the inventory for 26 suites, and passed all 14 Python tests. [Toolchain issue #4](https://github.com/GuicedEE/MicroProfile-TCK/issues/4) · [Hosted job and raw logs](https://github.com/GuicedEE/MicroProfile-TCK/actions/runs/47220400215/job/144660814557) · [Inventory artifact](https://github.com/GuicedEE/MicroProfile-TCK/actions/runs/47220400215/artifacts/15780472324)

To reproduce on JDK 25 with an empty Maven repository and default repository settings, check out the tested commit and run these commands at the repository root.

```sh
java -version
./mvnw -v
./mvnw -B -ntp validate
python scripts/prepare_core.py
python scripts/inventory.py --output target/ci-inventory.json
python scripts/validate.py --inventory target/ci-inventory.json
python -m unittest discover -s scripts -p 'test_*.py'
./mvnw -B -ntp -pl harness -am install
```

Harness installation stopped during dependency resolution. Maven reported the following errors for repository `central` (`https://repo.maven.apache.org/maven2`). Local verification with Oracle JDK 25.0.5.1, the same wrapper, empty settings and a fresh Maven repository reproduced both errors. [Guiced candidate artifact issue](https://github.com/GuicedEE/DevelopmentSuite/issues/16)

| Compile dependency | Resolver error |
| --- | --- |
| `guiced.net:inject:jar:2.7.0-SNAPSHOT` | `prefixes: Path guiced/net/inject/2.7.0-SNAPSHOT/inject-2.7.0-SNAPSHOT.jar NOT allowed from central` |
| `guiced.net:cdi:jar:2.7.0-SNAPSHOT` | `prefixes: Path guiced/net/cdi/2.7.0-SNAPSHOT/cdi-2.7.0-SNAPSHOT.jar NOT allowed from central` |

The workflow ended with a build failure. It skipped both suite execution steps. TCK suites executed: 0.
