// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import org.jboss.arquillian.container.test.spi.RemoteLoadableExtension;
import org.jboss.arquillian.test.spi.TestEnricher;

/** Installs Guice member and parameter injection into the deployment's Arquillian runner. */
public final class ArchiveRemoteExtension implements RemoteLoadableExtension {
    public void register(ExtensionBuilder builder) {
        builder.service(TestEnricher.class, GuicedEETestEnricher.class);
    }
}
