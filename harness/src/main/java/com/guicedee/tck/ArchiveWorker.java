// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import com.guicedee.client.IGuiceContext;
import java.io.*;
import java.lang.module.ModuleFinder;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;
import org.jboss.arquillian.container.test.spi.util.TestRunners;
import org.jboss.arquillian.test.spi.TestResult;

/** Entrypoint in the deployment JVM. Its system loader cannot see the controller's fixtures. */
public final class ArchiveWorker {
    static boolean active;

    public static void main(String[] args) {
        int status = 0;
        try {
            run(args);
        } catch (Throwable failure) {
            failure.printStackTrace();
            status = 1;
        }
        conclude(status);
    }

    /**
     * Ends the worker once its context is destroyed. A deployment may leave non-daemon threads of its own behind, a
     * test fixture's executor for one, and in a container they would not keep the server alive. Left alone they hold the
     * JVM until a garbage collection happens to find the executor unreachable, which an idle JVM may never run.
     * The exit is the ordinary one, so shutdown hooks still run and a deployment that hangs while it is destroyed or in
     * a hook still reaches the controller's shutdown timeout as a failure.
     */
    static void conclude(int status) {
        var leaked = leakedThreads();
        if (!leaked.isEmpty())
            System.err.println("Deployment left non-daemon threads running at shutdown: " + String.join(", ", leaked));
        System.exit(status);
    }

    /** The live non-daemon threads of the application, which would keep a JVM running if the worker only returned. */
    static List<String> leakedThreads() {
        var self = Thread.currentThread();
        return Thread.getAllStackTraces().keySet().stream()
                .filter(thread -> thread != self && thread.isAlive() && !thread.isDaemon())
                .filter(thread -> thread.getThreadGroup() != null && !"system".equals(thread.getThreadGroup().getName()))
                .map(Thread::getName).sorted().toList();
    }

    private static void run(String[] args) throws Exception {
        Path directory = Path.of(args[0]);
        String moduleName = args[1];
        boolean layered = args.length > 2;
        Module deployment;
        IGuiceContext context = null;
        try {
            try {
                var boot = ModuleLayer.boot();
                if (layered) {
                    var finder = ModuleFinder.of(Path.of(args[2]));
                    var configuration = boot.configuration().resolve(finder, ModuleFinder.of(), Set.of(moduleName));
                    var layer = boot.defineModulesWithOneLoader(configuration, ArchiveWorker.class.getClassLoader());
                    deployment = layer.findModule(moduleName).orElseThrow();
                } else {
                    deployment = boot.findModule(moduleName).orElseThrow();
                }
                ClassLoader loader = deployment.getClassLoader();
                if (Boolean.getBoolean("tck.deployment.leading.slash")) loader = new SlashTolerantLoader(loader);
                Thread.currentThread().setContextClassLoader(loader);
                context = IGuiceContext.instance();
                if (layered) {
                    IGuiceContext.registerModule(deployment);
                } else {
                    IGuiceContext.registerModule(moduleName);
                }
                context.getConfig().setServiceLoadWithClassPath(true).setClasspathScanning(true)
                        .setAnnotationScanning(true).setMethodInfo(true).setFieldInfo(true);
                context.inject();
                context.getLoadingFinished().toCompletionStage().toCompletableFuture().get(30, TimeUnit.SECONDS);
                var scanned = context.getScanResult().getModuleReferences().stream()
                        .map(reference -> reference.descriptor().name()).collect(Collectors.toSet());
                if (!scanned.equals(Set.of(moduleName)))
                    throw new IllegalStateException("Unexpected deployment scan modules " + scanned);
            } catch (Throwable failure) {
                publish(directory, TestResult.failed(failure));
                return;
            }
            active = true;
            publish(directory, TestResult.passed());
            var commands = new DataInputStream(System.in);
            while (true) {
                String type;
                try { type = commands.readUTF(); } catch (EOFException stopped) { return; }
                String method = commands.readUTF();
                TestResult result;
                try (var request = new InvocationScope()) {
                    Class<?> testClass = Class.forName(deployment, type);
                    if (testClass == null)
                        throw new ClassNotFoundException(type + " is absent from deployment module " + moduleName);
                    result = TestRunners.getTestRunner().execute(testClass, method);
                    if (result == null) throw new IllegalStateException("No Arquillian result for " + type + "." + method);
                } catch (Throwable failure) {
                    result = TestResult.failed(failure);
                }
                publish(directory, result);
            }
        } finally {
            active = false;
            if (context != null) context.destroy();
        }
    }

    private static void publish(Path dir, TestResult result) throws IOException {
        Path pending = dir.resolve("result.tmp");
        try (var output = new ObjectOutputStream(Files.newOutputStream(pending))) {
            output.writeObject(result);
        }
        Files.move(pending, dir.resolve("result"), StandardCopyOption.ATOMIC_MOVE);
    }
}
