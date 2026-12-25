// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.jar.JarFile;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;

class DeploymentModuleTest {
    @Test
    void carriesNamedTestClasspathResourcesIntoTheDeploymentModule(@TempDir Path directory) throws Exception {
        System.setProperty("tck.deployment.test.resources", "tck-test-fixture.txt,absent.txt,../escape.txt");
        try {
            var war = Files.createDirectory(directory.resolve("war"));
            var module = DeploymentModule.create(directory, war, true);
            try (var jar = new JarFile(module.jar.toFile())) {
                var entry = jar.getJarEntry("tck-test-fixture.txt");
                assertNotNull(entry);
                try (var input = jar.getInputStream(entry)) {
                    org.junit.jupiter.api.Assertions.assertEquals("fixture", new String(input.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8).strip());
                }
                assertNull(jar.getJarEntry("absent.txt"));
                assertNull(jar.getJarEntry("../escape.txt"));
            }
        } finally {
            System.clearProperty("tck.deployment.test.resources");
        }
    }

    @Test
    void carriesTheWarBeanArchiveDescriptorIntoTheDeploymentModule(@TempDir Path directory) throws Exception {
        byte[] descriptor = "<beans bean-discovery-mode=\"none\"/>".getBytes(java.nio.charset.StandardCharsets.UTF_8);
        Path war = Files.createDirectory(directory.resolve("with-descriptor"));
        var webInf = Files.createDirectory(war.resolve("WEB-INF"));
        Files.write(webInf.resolve("beans.xml"), descriptor);
        var module = DeploymentModule.create(directory, war, true);

        try (var jar = new JarFile(module.jar.toFile())) {
            var entry = jar.getJarEntry("META-INF/beans.xml");
            assertNotNull(entry);
            try (var input = jar.getInputStream(entry)) {
                assertArrayEquals(descriptor, input.readAllBytes());
            }
        }

        Path withoutDescriptor = Files.createDirectory(directory.resolve("without-descriptor"));
        var extensionArchive = DeploymentModule.create(directory, withoutDescriptor, true);
        try (var jar = new JarFile(extensionArchive.jar.toFile())) {
            assertNull(jar.getJarEntry("META-INF/beans.xml"));
        }
    }
}
