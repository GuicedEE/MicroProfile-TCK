# cdi-lang-model

Official artifact: `jakarta.enterprise:cdi-tck-lang-model:4.0.13`.
Guiced runtime: `guiced.net:cdi:2.7.0-SNAPSHOT`. Engine: testng.

Selection: `com.guicedee.tck.langmodel.LanguageModelVerificationTest`.

Run through `python scripts/run_tcks.py --suite cdi-lang-model` after the root setup steps.
See the [baseline](../reports/baseline-2026-10-23/README.md) and [work register](../reports/WORK_REGISTER.md).
Blocked, skipped and unobserved tests do not count as passes.

Run the same verifier through the JPMS archive worker with the resolved CDI runtime graph.

```sh
python scripts/prepare_jpms.py --suite cdi-lang-model
python scripts/run_tcks.py --suite cdi-lang-model --run-id cdi-lang-model-jpms --jvm-args-file target/jpms-cdi-lang-model/jvm.args
```
