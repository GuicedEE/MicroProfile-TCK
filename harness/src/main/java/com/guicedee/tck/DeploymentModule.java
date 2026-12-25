// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import java.io.IOException;
import java.lang.module.ModuleFinder;
import java.nio.file.*;
import java.util.*;
import java.util.jar.*;

/** Packages one Arquillian deployment as an automatic module, preserving WAR classpath order. */
final class DeploymentModule {
    final Path jar;
    final List<Path> extraResources = new ArrayList<>();
    private final Set<String> entries = new HashSet<>();
    private final Map<String, List<String>> services = new LinkedHashMap<>();

    private DeploymentModule(Path directory) {
        jar = directory.resolve("guiced.tck.deployment.jar");
    }

    String name() {
        return ModuleFinder.of(jar).findAll().iterator().next().descriptor().name();
    }

    static DeploymentModule create(Path directory, Path root, boolean war) throws IOException {
        var deployment = new DeploymentModule(Files.createTempDirectory(directory, "module-"));
        var sources = new ArrayList<Path>();
        if (war) {
            sources.add(Files.createDirectories(root.resolve("WEB-INF/classes")));
            sources.addAll(ArchiveRuntime.libraries(root.resolve("WEB-INF/lib")));
        } else {
            sources.add(root);
        }
        Path manifestFile = root.resolve("META-INF/MANIFEST.MF");
        Manifest manifest = new Manifest();
        if (!war && Files.isRegularFile(manifestFile)) {
            try (var stream = Files.newInputStream(manifestFile)) { manifest.read(stream); }
        }
        manifest.getMainAttributes().putIfAbsent(Attributes.Name.MANIFEST_VERSION, "1.0");
        try (var output = new JarOutputStream(Files.newOutputStream(deployment.jar), manifest)) {
            // A WAR descriptor applies to WEB-INF/classes. Carry it into the flattened application module.
            Path descriptor = root.resolve("WEB-INF/beans.xml");
            if (war && Files.isRegularFile(descriptor)) {
                String name = "META-INF/beans.xml";
                deployment.entries.add(name);
                output.putNextEntry(new JarEntry(name));
                Files.copy(descriptor, output);
                output.closeEntry();
            }
            // Suites whose deployments keep files in the root META-INF of a WAR, such as the MicroProfile OpenAPI
            // static document and its configuration, name them here. The files become resources of the module.
            if (war) {
                for (String resource : System.getProperty("tck.deployment.war.root.resources", "").split(",")) {
                    String name = resource.trim();
                    Path file = name.isEmpty() ? null : root.resolve(name).normalize();
                    if (file != null && file.startsWith(root) && Files.isRegularFile(file) && deployment.entries.add(name)) {
                        output.putNextEntry(new JarEntry(name));
                        Files.copy(file, output);
                        output.closeEntry();
                    }
                }
            }
            // Some official deployments name a classpath resource that their own archive does not add, because embedded
            // containers share one flat classpath with the TCK tests JAR (the JWT 2.2 RsaAndEcSignatureAlgorithmTest names
            // /rs256es256.jwk). The suite lists such resources here. Each is copied unchanged from the controller's
            // classpath, which holds the official TCK artifact, into the deployment module. A missing one is skipped.
            for (String resource : System.getProperty("tck.deployment.test.resources", "").split(",")) {
                String name = resource.trim();
                if (name.isEmpty() || name.startsWith("/") || name.contains("..") || !deployment.entries.add(name)) continue;
                try (var stream = DeploymentModule.class.getClassLoader().getResourceAsStream(name)) {
                    if (stream == null) { deployment.entries.remove(name); continue; }
                    output.putNextEntry(new JarEntry(name));
                    stream.transferTo(output);
                    output.closeEntry();
                }
            }
            // The root of a WAR is a resource root of its deployment, which is where MicroProfile deployments keep
            // their configuration. It is carried into the module only for suites that ask for it.
            Path rootConfig = root.resolve("META-INF/microprofile-config.properties");
            if (war && Boolean.getBoolean("tck.deployment.war.root.config") && Files.isRegularFile(rootConfig)
                    && deployment.entries.add("META-INF/microprofile-config.properties")) {
                output.putNextEntry(new JarEntry("META-INF/microprofile-config.properties"));
                Files.copy(rootConfig, output);
                output.closeEntry();
            }
            for (int i = 0; i < sources.size(); i++) {
                Path source = sources.get(i);
                Path overflow = directory.resolve("resources-" + i);
                if (Files.isDirectory(source)) {
                    deployment.copy(source, output, overflow, war);
                } else {
                    try (var zip = FileSystems.newFileSystem(source)) {
                        deployment.copy(zip.getPath("/"), output, overflow, war);
                    }
                }
                if (Files.exists(overflow)) deployment.extraResources.add(overflow);
            }
            for (var service : deployment.services.entrySet()) {
                output.putNextEntry(new JarEntry(service.getKey()));
                output.write(String.join("\n", service.getValue()).getBytes(java.nio.charset.StandardCharsets.UTF_8));
                output.closeEntry();
            }
        }
        return deployment;
    }

    private void copy(Path root, JarOutputStream output, Path overflow, boolean war) throws IOException {
        try (var paths = Files.walk(root)) {
            for (Path file : paths.filter(Files::isRegularFile).sorted().toList()) {
                String name = root.relativize(file).toString().replace('\\', '/');
                if (name.startsWith(DeploymentProtocol.LIBRARIES + "/") || name.equals("META-INF/MANIFEST.MF")) continue;
                // WEB-INF/classes and WEB-INF/lib share one application namespace.
                if (war && file.getFileName().toString().equals("module-info.class")) continue;
                if (name.startsWith("META-INF/services/")) {
                    services.computeIfAbsent(name, ignored -> new ArrayList<>()).addAll(Files.readAllLines(file));
                } else if (entries.add(name)) {
                    output.putNextEntry(new JarEntry(name));
                    Files.copy(file, output);
                    output.closeEntry();
                } else if (!name.endsWith(".class")) {
                    // ClassLoader.getResources must still enumerate each deployment resource.
                    Path target = overflow.resolve(name);
                    Files.createDirectories(target.getParent());
                    Files.copy(file, target);
                }
            }
        }
    }
}
