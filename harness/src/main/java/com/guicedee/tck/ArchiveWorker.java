package com.guicedee.tck;

import com.guicedee.client.IGuiceContext;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;
import org.jboss.arquillian.container.test.spi.util.TestRunners;
import org.jboss.arquillian.test.spi.TestResult;

/** Entrypoint in the deployment JVM. Its system loader cannot see the controller's fixtures. */
public final class ArchiveWorker {
    static boolean active;

    public static void main(String[] args) throws Exception {
        Path directory = Path.of(args[0]);
        String moduleName = args[1];
        IGuiceContext.registerModule(moduleName);
        var context = IGuiceContext.instance();
        try {
            try {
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
                    result = TestRunners.getTestRunner().execute(Class.forName(type), method);
                    if (result == null) throw new IllegalStateException("No Arquillian result for " + type + "." + method);
                } catch (Throwable failure) {
                    result = TestResult.failed(failure);
                }
                publish(directory, result);
            }
        } finally {
            active = false;
            context.destroy();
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
