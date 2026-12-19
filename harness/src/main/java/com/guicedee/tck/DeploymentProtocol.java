// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import org.jboss.arquillian.container.spi.client.protocol.ProtocolDescription;
import org.jboss.arquillian.container.spi.client.protocol.metadata.ProtocolMetaData;
import org.jboss.arquillian.container.test.spi.ContainerMethodExecutor;
import org.jboss.arquillian.container.test.spi.client.deployment.DeploymentPackager;
import org.jboss.arquillian.container.test.spi.client.protocol.Protocol;
import org.jboss.arquillian.container.test.spi.client.protocol.ProtocolConfiguration;
import org.jboss.arquillian.container.test.spi.command.CommandCallback;
import org.jboss.shrinkwrap.api.asset.ArchiveAsset;
import org.jboss.shrinkwrap.api.exporter.ZipExporter;

/** Arquillian supplies the test engine and enriches the application with its test class. */
public final class DeploymentProtocol implements Protocol<DeploymentProtocol.Configuration> {
    static final String LIBRARIES = "META-INF/guiced-arquillian";
    static final ProtocolDescription DESCRIPTION = new ProtocolDescription("Guiced archive");

    public static final class Configuration implements ProtocolConfiguration {}

    public Class<Configuration> getProtocolConfigurationClass() { return Configuration.class; }
    public ProtocolDescription getDescription() { return DESCRIPTION; }

    public DeploymentPackager getPackager() {
        return (deployment, processors) -> {
            var app = deployment.getApplicationArchive();
            for (var processor : processors) processor.process(deployment, app);
            for (var library : deployment.getAuxiliaryArchives()) {
                app.add(new ArchiveAsset(library, ZipExporter.class), LIBRARIES + "/" + library.getName());
            }
            return app;
        };
    }

    public ContainerMethodExecutor getExecutor(Configuration config, ProtocolMetaData metadata, CommandCallback callback) {
        var runtime = metadata.getContext(ArchiveRuntime.class);
        return method -> runtime.execute(method.getInstance().getClass().getName(), method.getMethodName());
    }
}
