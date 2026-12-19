// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import com.guicedee.client.IGuiceContext;
import java.lang.module.ModuleFinder;
import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.IdentityHashMap;
import java.util.Set;
import java.util.concurrent.TimeUnit;
import org.jboss.arquillian.container.spi.client.container.*;
import org.jboss.arquillian.container.spi.client.protocol.ProtocolDescription;
import org.jboss.arquillian.container.spi.client.protocol.metadata.*;
import org.jboss.shrinkwrap.api.Archive;
import org.jboss.shrinkwrap.api.exporter.ExplodedExporter;
import org.jboss.shrinkwrap.descriptor.api.Descriptor;

/** Diagnostic embedded adapter. It does not substitute CDI, REST or other implementations. */
public final class GuicedEEContainer implements DeployableContainer<GuicedEEConfiguration> {
    private GuicedEEConfiguration configuration;
    private ClassLoader originalLoader;
    private URLClassLoader deploymentResources;
    private Module deploymentModule;
    private boolean bootAttempted;
    private boolean used;
    private final Map<Archive<?>, ArchiveRuntime> runtimes = new IdentityHashMap<>();
    static volatile boolean deployed;

    public Class<GuicedEEConfiguration> getConfigurationClass() {
        return GuicedEEConfiguration.class;
    }

    public void setup(GuicedEEConfiguration configuration) {
        this.configuration = configuration;
    }

    public void start() {}

    public synchronized void stop() throws LifecycleException {
        LifecycleException cleanup = null;
        for (var runtime : runtimes.values()) {
            try { runtime.close(); } catch (Exception e) {
                if (cleanup == null) cleanup = new LifecycleException("Deployment shutdown failed", e);
                else cleanup.addSuppressed(e);
            }
        }
        runtimes.clear();
        if (cleanup != null) throw cleanup;
        if (bootAttempted) {
            try {
                IGuiceContext.instance().destroy();
            } catch (RuntimeException failure) {
                throw new LifecycleException("Guiced shutdown failed", failure);
            } finally {
                bootAttempted = false;
            }
        }
        if (deploymentModule != null) {
            IGuiceContext.scanModules.remove(deploymentModule);
            IGuiceContext.registerModuleForScanning.remove(deploymentModule.getName());
            deploymentModule = null;
        }
    }

    public ProtocolDescription getDefaultProtocol() {
        return System.getProperty("tck.deployment.modules") == null
                ? new ProtocolDescription("Local") : DeploymentProtocol.DESCRIPTION;
    }

    public synchronized ProtocolMetaData deploy(Archive<?> archive) throws DeploymentException {
        if (System.getProperty("tck.deployment.modules") != null) {
            if (!archive.getName().endsWith(".war") && !archive.getName().endsWith(".jar"))
                throw new DeploymentException("Unsupported archive " + archive.getName());
            if (runtimes.containsKey(archive)) throw new DeploymentException("Archive is already deployed");
            try {
                int port = configuration.getPort();
                if (runtimes.values().stream().anyMatch(active -> active.port == configuration.getPort())) {
                    try (var socket = new ServerSocket(0, 1, InetAddress.getByName(configuration.getHost()))) {
                        port = socket.getLocalPort();
                    }
                }
                var runtime = ArchiveRuntime.start(archive, configuration.getHost(), port);
                runtimes.put(archive, runtime);
                return new ProtocolMetaData().addContext(runtime).addContext(new HTTPContext(configuration.getHost(), port)
                        .add(new Servlet("Guiced", runtime.contextPath)));
            } catch (Exception failure) {
                throw new DeploymentException("Guiced deployment failed for " + archive.getName(), failure);
            }
        }
        if (used)
            throw new DeploymentException(
                    "HARNESS-ISOLATION: use the archive protocol for multiple deployments in this lane");
        used = true;
        if (!archive.getName().endsWith(".war") && !archive.getName().endsWith(".jar"))
            throw new DeploymentException("HARNESS-ARCHIVE: unsupported archive type " + archive.getName());
        try {
            Path base = Path.of("target", "deployments").toAbsolutePath();
            Files.createDirectories(base);
            Path directory = Files.createTempDirectory(base, "deployment-");
            Path exported = archive.as(ExplodedExporter.class)
                    .exportExploded(directory.toFile())
                    .toPath();
            var deployment = DeploymentModule.create(directory, exported, archive.getName().endsWith(".war"));
            originalLoader = Thread.currentThread().getContextClassLoader();
            List<URL> urls = new ArrayList<>();
            for (Path resource : deployment.extraResources) urls.add(resource.toUri().toURL());
            deploymentResources = new URLClassLoader(urls.toArray(URL[]::new), originalLoader);
            String moduleName = deployment.name();
            var resolved = ModuleLayer.boot().configuration().resolve(ModuleFinder.of(deployment.jar),
                    ModuleFinder.of(), Set.of(moduleName));
            var layer = ModuleLayer.boot().defineModulesWithOneLoader(resolved, deploymentResources);
            deploymentModule = layer.findModule(moduleName).orElseThrow();
            Thread.currentThread().setContextClassLoader(deploymentModule.getClassLoader());
            IGuiceContext.registerModule(deploymentModule);
            System.setProperty("HTTP_HOST", configuration.getHost());
            System.setProperty("HTTP_PORT", Integer.toString(configuration.getPort()));
            System.setProperty("HTTPS_ENABLED", "false");
            var context = IGuiceContext.instance();
            context.getConfig()
                    .setServiceLoadWithClassPath(true)
                    .setClasspathScanning(true)
                    .setAnnotationScanning(true)
                    .setMethodInfo(true)
                    .setFieldInfo(true);
            bootAttempted = true;
            context.inject();
            context.getLoadingFinished()
                    .toCompletionStage()
                    .toCompletableFuture()
                    .get(30, TimeUnit.SECONDS);
            deployed = true;
            return new ProtocolMetaData()
                    .addContext(new HTTPContext(configuration.getHost(), configuration.getPort())
                            .add(new Servlet("Guiced", "/")));
        } catch (Exception failure) {
            throw new DeploymentException("Guiced deployment failed for " + archive.getName(), failure);
        }
    }

    public synchronized void undeploy(Archive<?> archive) throws DeploymentException {
        if (System.getProperty("tck.deployment.modules") != null) {
            var runtime = runtimes.remove(archive);
            if (runtime != null) {
                try { runtime.close(); } catch (Exception e) { throw new DeploymentException("Guiced undeployment failed", e); }
            }
            return;
        }
        deployed = false;
        try {
            stop();
        } catch (LifecycleException failure) {
            throw new DeploymentException("Guiced undeployment failed", failure);
        } finally {
            if (originalLoader != null) Thread.currentThread().setContextClassLoader(originalLoader);
            if (deploymentResources != null)
                try {
                    deploymentResources.close();
                } catch (IOException ignored) {
                }
        }
    }

    public void deploy(Descriptor descriptor) throws DeploymentException {
        throw new DeploymentException("HARNESS-DESCRIPTOR: standalone descriptor deployment is unsupported");
    }

    public void undeploy(Descriptor descriptor) {}
}
