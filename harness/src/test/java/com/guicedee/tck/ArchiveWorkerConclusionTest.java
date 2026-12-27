// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import java.io.File;
import java.nio.file.Path;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * A deployment may leave a non-daemon thread behind, as the Jakarta REST TCK's CompletionStage fixture does with the
 * executor it creates per request. The worker must still end deterministically, without hiding a hung shutdown.
 */
class ArchiveWorkerConclusionTest {
    @Test
    void endsWithItsStatusAlthoughANonDaemonThreadIsLeftBehind(@TempDir Path directory) throws Exception {
        var run = probe(directory, "conclude", 8);
        assertTrue(run.exited, "The worker must exit although the deployment left a non-daemon thread");
        assertEquals(7, run.status);
        assertTrue(run.output.contains("leaked-executor-thread"), run.output);
    }

    @Test
    void aWorkerThatOnlyReturnsStaysAliveForTheLeakedThread(@TempDir Path directory) throws Exception {
        // The control: without the explicit exit the leaked thread holds the JVM, which is the defect being prevented.
        var run = probe(directory, "return", 3);
        assertFalse(run.exited, "A returning main must not end a JVM that has a live non-daemon thread");
    }

    @Test
    void aShutdownHookThatHangsIsNotMasked(@TempDir Path directory) throws Exception {
        // The worker exits the ordinary way, so a deployment that hangs in shutdown still hits the controller's timeout.
        var run = probe(directory, "hook", 3);
        assertFalse(run.exited, "A hung shutdown hook must still hold the process, to be reported by the controller");
    }

    @Test
    void reportsNonDaemonApplicationThreadsOnly() throws Exception {
        var daemon = new Thread(ArchiveWorkerConclusionTest::sleepForever, "daemon-helper");
        daemon.setDaemon(true);
        var leaked = new Thread(ArchiveWorkerConclusionTest::sleepForever, "leaked-executor-thread");
        leaked.setDaemon(false);
        daemon.start();
        leaked.start();
        try {
            var names = ArchiveWorker.leakedThreads();
            assertTrue(names.contains("leaked-executor-thread"), names.toString());
            assertFalse(names.contains("daemon-helper"), names.toString());
            assertFalse(names.contains(Thread.currentThread().getName()), names.toString());
        } finally {
            daemon.interrupt();
            leaked.interrupt();
            daemon.join();
            leaked.join();
        }
    }

    private static void sleepForever() {
        try {
            Thread.sleep(Long.MAX_VALUE);
        } catch (InterruptedException stopped) {
            // ends the thread
        }
    }

    private record Run(boolean exited, int status, String output) {
    }

    private static Run probe(Path directory, String mode, int seconds) throws Exception {
        Path log = directory.resolve(mode + ".log");
        var process = new ProcessBuilder(Path.of(System.getProperty("java.home"), "bin", "java").toString(),
                "-cp", System.getProperty("java.class.path") + File.pathSeparator + System.getProperty("jdk.module.path", ""),
                Probe.class.getName(), mode)
                .redirectErrorStream(true).redirectOutput(log.toFile()).start();
        try {
            boolean exited = process.waitFor(seconds, TimeUnit.SECONDS);
            return new Run(exited, exited ? process.exitValue() : -1, java.nio.file.Files.readString(log));
        } finally {
            process.destroyForcibly().waitFor();
        }
    }

    /** What the deployment JVM does once the context is destroyed, with a deployment's leaked thread in place. */
    public static final class Probe {
        public static void main(String[] args) {
            var leaked = new Thread(() -> {
                try {
                    Thread.sleep(Long.MAX_VALUE);
                } catch (InterruptedException stopped) {
                    // ends the thread
                }
            }, "leaked-executor-thread");
            leaked.setDaemon(false);
            leaked.start();
            switch (args[0]) {
                case "conclude" -> ArchiveWorker.conclude(7);
                case "hook" -> {
                    Runtime.getRuntime().addShutdownHook(new Thread(() -> {
                        try {
                            Thread.sleep(Long.MAX_VALUE);
                        } catch (InterruptedException stopped) {
                            // ends the hook
                        }
                    }));
                    ArchiveWorker.conclude(7);
                }
                default -> {
                    // main returns, as the worker did before
                }
            }
        }
    }
}
