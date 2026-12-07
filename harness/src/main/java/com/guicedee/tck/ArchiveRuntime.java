package com.guicedee.tck;

import java.io.DataOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.ObjectInputStream;
import java.net.URISyntaxException;
import java.nio.file.Files;
import java.nio.file.Path;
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
        classpath.addAll(deployment.extraResources);

        String moduleName = deployment.name();
        boolean deploymentLayer = Boolean.getBoolean("tck.deployment.layered");
        String modulePath = System.getProperty("jdk.module.path");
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
        var runtime = new ArchiveRuntime(process, dir, port, contextPath);
        try {
            var result = runtime.reply(45);
            if (result.getStatus() != TestResult.Status.PASSED)
                throw new IOException("Deployment startup failed. See " + dir.resolve("runtime.log"), result.getThrowable());
            return runtime;
        } catch (Throwable failure) {
            try { runtime.close(); } catch (Exception cleanup) { failure.addSuppressed(cleanup); }
            throw failure;
        }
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
            process.destroyForcibly();
            return TestResult.failed(failure);
        }
    }

    private TestResult reply(int timeout) throws Exception {
        long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(timeout);
        Path file = directory.resolve("result");
        while (!Files.exists(file)) {
            if ((!process.isAlive() || System.nanoTime() >= deadline) && !Files.exists(file))
                throw new IOException("Deployment exited or timed out. See " + directory.resolve("runtime.log"));
            Thread.sleep(10);
        }
        try (var input = new ObjectInputStream(Files.newInputStream(file))) {
            return (TestResult) input.readObject();
        } finally {
            Files.delete(file);
        }
    }

    public synchronized void close() throws Exception {
        try {
            commands.close(); // EOF also shuts down a deployment whose controller exits.
            if (!process.waitFor(35, TimeUnit.SECONDS) || process.exitValue() != 0)
                throw new IOException("Deployment did not stop cleanly. See " + directory.resolve("runtime.log"));
        } finally {
            if (process.isAlive()) {
                process.destroyForcibly();
                process.waitFor(5, TimeUnit.SECONDS);
            }
        }
    }
}
