// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import java.net.URL;
import java.net.URLClassLoader;
import java.util.ArrayList;
import org.jboss.arquillian.test.spi.TestEnricher;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class PlainEnrichmentTest {
    void sample(String argument) {}

    @Test
    void sharedEnrichmentDoesNotLinkCdi() throws Exception {
        var requested = new ArrayList<String>();
        URL classes = GuicedEETestEnricher.class.getProtectionDomain().getCodeSource().getLocation();
        try (var loader = new URLClassLoader(new URL[]{classes}, TestEnricher.class.getClassLoader()) {
            @Override
            protected Class<?> loadClass(String name, boolean resolve) throws ClassNotFoundException {
                if (name.startsWith("jakarta.enterprise.") || name.startsWith("com.guicedee.cdi.")
                        || name.endsWith(".CdiParameters")) {
                    requested.add(name);
                    throw new ClassNotFoundException(name);
                }
                if (!name.startsWith("com.guicedee.tck.")) return super.loadClass(name, resolve);
                Class<?> type = findLoadedClass(name);
                if (type == null) type = findClass(name);
                if (resolve) resolveClass(type);
                return type;
            }
        }) {
            var type = loader.loadClass("com.guicedee.tck.GuicedEETestEnricher");
            assertSame(loader, type.getClassLoader());
            type.getDeclaredMethods();
            var enricher = (TestEnricher) type.getConstructor().newInstance();
            enricher.enrich(this);
            var sample = getClass().getDeclaredMethod("sample", String.class);
            assertArrayEquals(new Object[]{null}, enricher.resolve(sample));
            var deployed = loader.loadClass("com.guicedee.tck.GuicedEEContainer").getDeclaredField("deployed");
            deployed.setAccessible(true);
            deployed.setBoolean(null, true);
            assertArrayEquals(new Object[]{null}, enricher.resolve(sample));
            assertTrue(requested.isEmpty(), requested.toString());
        }
    }
}
