# Optional CDI boundary, issue 49

Metatron ran the focused checks on 13 December 2026 using JDK 25, the
Maven 4.0.0-rc-7 wrapper and locally cached guiced.net 2.7.0-SNAPSHOT artifacts.
These results are diagnostics. They do not qualify a clean candidate or certify
a complete distribution.

| Check | Result |
| --- | --- |
| Full reactor test-compile after scripts/prepare_core.py | Success |
| scripts/validate.py | 26 wrappers with inventory and selections preserved |
| Python unittest discovery in scripts | 22 passed |
| Maven harness tests | 5 passed, including isolated loading without CDI |
| CDI Lite PortingContractTest | 5 passed |
| Config ArchiveIsolationIT, plain graph | 7 passed |
| Health CDIProducedProceduresTest, explicit bridge | 3 passed |
| CDI language model diagnostic | 1 passed |
| Jakarta Inject diagnostic, generated JPMS graph | 61 passed |

The README startup commands exercised the named application on the complete
inject, config, health and REST graphs without the bridge or CDI API, and on
the CDI Lite, Config, Health and REST add-on graphs with a real Guiced provider. The application awaited
post-startup before shutdown. Maven Config test classpath resolution with
-Dtck.withCdi=false and true respectively omitted and included guiced.net:cdi.

An independent Freehand review identified missing checks for service binding,
active enrichment, graph consumption and direct injector startup. The focused
checks cover those boundaries. The GitHub-hosted baseline requests --with-cdi
for the full matrix. Its suite results must be assessed separately, including
failed and skipped tests. No release or certification conclusion follows.
