// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import java.io.DataOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.ObjectInputStream;
import java.net.URISyntaxException;
import java.nio.file.FileVisitResult;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.SimpleFileVisitor;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.concurrent.TimeUnit;
import org.jboss.arquillian.test.spi.TestResult;
import org.jboss.shrinkwrap.api.Archive;
import org.jboss.shrinkwrap.api.exporter.ExplodedExporter;

/** The controller owns the child, its archive and its private reply directory. */
final class ArchiveRuntime implements AutoCloseable {
    private final Process process;
    final int port;
    final String contextPath;
    private final Path directory;
    private final DataOutputStream commands;
    private boolean closed;

    private ArchiveRuntime(Process process, Path directory, int port, String contextPath) {
        this.port = port;
        this.contextPath = contextPath;
        this.process = process;
        this.directory = directory;
        commands = new DataOutputStream(process.getOutputStream());
    }

    static ArchiveRuntime start(Archive<?> archive, String host, int port) throws Exception {
        Path base = Files.createDirectories(Path.of("target", "deployments").toAbsolutePath());
        Path dir = Files.createTempDirectory(base, "runtime-");
        ArchiveRuntime runtime = null;
        try {
            runtime = launch(archive, host, port, dir);
            var result = runtime.reply(45);
            if (result.getStatus() != TestResult.Status.PASSED)
                throw new IOException("Deployment startup failed for " + archive.getName(), result.getThrowable());
            return runtime;
        } catch (Exception | Error failure) {
            if (failure instanceof InterruptedException) Thread.currentThread().interrupt();
            try {
                if (runtime == null) deleteDirectory(dir);
                else runtime.close(true);
            } catch (Exception | Error cleanup) {
                failure.addSuppressed(cleanup);
            }
            throw failure;
        }
    }

    private static ArchiveRuntime launch(Archive<?> archive, String host, int port, Path dir) throws Exception {
        Path root = archive.as(ExplodedExporter.class).exportExploded(dir.toFile()).toPath();
        String archiveName = archive.getName();
        boolean war = archiveName.endsWith(".war");
        var deployment = DeploymentModule.create(dir, root, war);
        String contextPath = war && Boolean.getBoolean("tck.deployment.archive.context")
                ? "/" + archiveName.substring(0, archiveName.length() - ".war".length()) : "/";

        // Only application classes, Arquillian's packaged auxiliaries, and explicit test support.
        // In particular, do not forward java.class.path or the Surefire test classpath.
        var classpath = new LinkedHashSet<>(libraries(root.resolve(DeploymentProtocol.LIBRARIES)));
        classpath.add(location(ArchiveRuntime.class));
        classpath.add(location(TestResult.class));
        for (String support : System.getProperty("tck.deployment.support", "").split(",")) {
            if (!support.isBlank()) classpath.add(location(Class.forName(support.trim(), false, ArchiveRuntime.class.getClassLoader())));
        }
        // Libraries a suite's own fixtures need inside the deployment (WireMock and Jetty for the REST Client TCK),
        // named by the lane as jar paths because they are not part of the product runtime.
        for (String library : System.getProperty("tck.deployment.classpath", "").split(File.pathSeparator)) {
            if (!library.isBlank()) classpath.add(Path.of(library.trim()));
        }
        classpath.addAll(deployment.extraResources);

        String moduleName = deployment.name();
        boolean deploymentLayer = Boolean.getBoolean("tck.deployment.layered");
        // A lane may keep modules off the controller's own module path (its classpath carries them) and still give them to the deployment.
        String modulePath = System.getProperty("tck.deployment.module.path", System.getProperty("jdk.module.path"));
        String modules = System.getProperty("tck.deployment.modules");
        var command = new ArrayList<>(List.of(Path.of(System.getProperty("java.home"), "bin", "java").toString(),
                "-ea", "-XX:ActiveProcessorCount=" + Runtime.getRuntime().availableProcessors(),
                "--module-path", deploymentLayer ? modulePath : modulePath + File.pathSeparator + deployment.jar,
                "--add-modules", deploymentLayer ? modules : modules + "," + moduleName,
                "-DHTTP_HOST=" + host, "-DHTTP_PORT=" + port, "-DHTTPS_ENABLED=false"));
        if (!deploymentLayer) command.addAll(List.of("--add-reads", "com.google.guice=" + moduleName));
        if (!contextPath.equals("/")) {
            command.add("-DREST_CONTEXT_PATH=" + contextPath);
            ArchiveRestApplication.configure(root.resolve("WEB-INF/web.xml"), command);
        }
        for (String name : System.getProperty("tck.deployment.properties", "").split(",")) {
            if (!name.isBlank() && System.getProperty(name) != null) command.add("-D" + name + "=" + System.getProperty(name));
        }
        command.addAll(List.of("-cp", join(classpath), ArchiveWorker.class.getName(), dir.toString(), moduleName));
        if (deploymentLayer) command.add(deployment.jar.toString());
        var process = new ProcessBuilder(command).directory(dir.toFile()).redirectErrorStream(true)
                .redirectOutput(dir.resolve("runtime.log").toFile()).start();
        return new ArchiveRuntime(process, dir, port, contextPath);
    }

    private static Path location(Class<?> type) throws URISyntaxException {
        return Path.of(type.getProtectionDomain().getCodeSource().getLocation().toURI());
    }

    static List<Path> libraries(Path path) throws IOException {
        if (!Files.isDirectory(path)) return List.of();
        try (var entries = Files.list(path)) {
            return entries.filter(p -> p.getFileName().toString().endsWith(".jar")).sorted().toList();
        }
    }

    private static String join(Collection<Path> paths) {
        return String.join(File.pathSeparator, paths.stream().map(Path::toString).toList());
    }

    synchronized TestResult execute(String type, String method) {
        try {
            commands.writeUTF(type);
            commands.writeUTF(method);
            commands.flush();
            return reply(180);
        } catch (Exception failure) {
            if (failure instanceof InterruptedException) Thread.currentThread().interrupt();
            try {
                close(true);
            } catch (Exception cleanup) {
                failure.addSuppressed(cleanup);
            }
            return TestResult.failed(failure);
        }
    }

    private TestResult reply(int timeout) throws Exception {
        long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(timeout);
        Path file = directory.resolve("result");
        while (!Files.exists(file)) {
            boolean alive = process.isAlive();
            if ((!alive || System.nanoTime() >= deadline) && !Files.exists(file)) {
                if (!alive)
                    throw new IOException("Deployment exited with status " + process.exitValue() + " before replying");
                throw new IOException("Deployment did not reply within " + timeout + " seconds");
            }
            Thread.sleep(10);
        }
        try (var input = new ObjectInputStream(Files.newInputStream(file))) {
            return (TestResult) input.readObject();
        } finally {
            Files.delete(file);
        }
    }

    public synchronized void close() throws IOException {
        close(false);
    }

    private void close(boolean force) throws IOException {
        if (closed) return;
        Throwable failure = null;
        try {
            if (force && process.isAlive()) process.destroyForcibly();
            commands.close(); // EOF also shuts down a deployment whose controller exits.
            if (!force) {
                if (!process.waitFor(35, TimeUnit.SECONDS))
                    throw new IOException("Deployment did not stop within 35 seconds");
                if (process.exitValue() != 0)
                    throw new IOException("Deployment exited with status " + process.exitValue() + " during shutdown");
            }
        } catch (InterruptedException interrupted) {
            Thread.currentThread().interrupt();
            var shutdown = new IOException("Interrupted while waiting for deployment shutdown", interrupted);
            failure = shutdown;
            throw shutdown;
        } catch (IOException | RuntimeException | Error shutdown) {
            failure = shutdown;
            throw shutdown;
        } finally {
            try {
                reapAndDelete();
            } catch (IOException | RuntimeException | Error cleanup) {
                if (failure == null) throw cleanup;
                failure.addSuppressed(cleanup);
            }
        }
    }

    private void reapAndDelete() throws IOException {
        if (process.isAlive()) {
            process.destroyForcibly();
            // Finish reaping even when the controller thread was interrupted.
            process.onExit().completeOnTimeout(null, 5, TimeUnit.SECONDS).join();
            if (process.isAlive())
                throw new IOException("Deployment process " + process.pid() + " is still alive after forced shutdown");
        }
        keepLog();
        deleteDirectory(directory);
        closed = true;
    }

    /** Copies the deployment's console output to the directory a run names, so its evidence outlives the deployment. */
    private void keepLog() throws IOException {
        String logs = System.getProperty("tck.deployment.logs");
        Path log = directory.resolve("runtime.log");
        if (logs == null || logs.isBlank() || !Files.isRegularFile(log)) return;
        Path target = Path.of(logs);
        Files.createDirectories(target);
        Files.copy(log, target.resolve(directory.getFileName() + ".log"), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
    }

    private static void deleteDirectory(Path directory) throws IOException {
        if (Files.notExists(directory)) return;
        Files.walkFileTree(directory, new SimpleFileVisitor<Path>() {
            @Override
            public FileVisitResult visitFile(Path file, BasicFileAttributes attributes) throws IOException {
                Files.delete(file);
                return FileVisitResult.CONTINUE;
            }

            @Override
            public FileVisitResult postVisitDirectory(Path visited, IOException failure) throws IOException {
                if (failure != null) throw failure;
                Files.delete(visited);
                return FileVisitResult.CONTINUE;
            }
        });
    }
}
