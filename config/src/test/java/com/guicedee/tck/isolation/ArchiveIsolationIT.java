// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck.isolation;

import static org.testng.Assert.*;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ServiceLoader;
import java.util.function.IntSupplier;
import jakarta.inject.Inject;
import org.eclipse.microprofile.config.inject.ConfigProperty;
import org.jboss.arquillian.container.test.api.*;
import org.jboss.arquillian.test.api.ArquillianResource;
import org.jboss.arquillian.testng.Arquillian;
import org.jboss.shrinkwrap.api.ShrinkWrap;
import org.jboss.shrinkwrap.api.asset.StringAsset;
import org.jboss.shrinkwrap.api.spec.JavaArchive;
import org.jboss.shrinkwrap.api.spec.WebArchive;
import org.testng.annotations.Test;

/** Executed explicitly against the Config JPMS lane, outside the official TCK inventory. */
public class ArchiveIsolationIT extends Arquillian {
    @Deployment(name = "first", managed = false)
    public static JavaArchive first() {
        return contents("first.jar", ArchiveProviders.First.class, 1);
    }

    @Deployment(name = "second")
    public static WebArchive second() {
        return ShrinkWrap.create(WebArchive.class, "second.war")
                .addAsLibrary(contents("second.jar", ArchiveProviders.Second.class, 2));
    }

    private static JavaArchive contents(String name, Class<? extends IntSupplier> provider, int id) {
        return ShrinkWrap.create(JavaArchive.class, name).addClass(provider)
                .addAsServiceProvider(IntSupplier.class, provider)
                .addAsManifestResource(new StringAsset("deployment.id=" + id
                        + "\ndeployment.runner.pid=" + ProcessHandle.current().pid()), "microprofile-config.properties")
                .addAsManifestResource(new StringAsset(name), "isolation-fixture.txt");
    }

    @ArquillianResource private Deployer deployer;
    @Inject @ConfigProperty(name = "deployment.id") private int id;
    @Inject @ConfigProperty(name = "deployment.runner.pid") private long runnerPid;
    private static int calls;

    @Test(priority = 1) @RunAsClient @OperateOnDeployment("second")
    public void deployFirst() { deployer.deploy("first"); }

    @Test(priority = 2) @OperateOnDeployment("first")
    public void insideFirst() throws Exception { check(1, 0, "Second"); }

    @Test(priority = 3) @OperateOnDeployment("second")
    public void insideSecond() throws Exception { check(2, 0, "First"); }

    @Test(priority = 4) @RunAsClient @OperateOnDeployment("second")
    public void replaceFirst() throws IOException {
        var first = worker(1);
        var second = worker(2);
        assertNotEquals(first.pid(), second.pid());
        deployer.undeploy("first");
        assertStopped(first);
        assertEquals(worker(2), second);
        assertTrue(ProcessHandle.of(second.pid()).map(ProcessHandle::isAlive).orElse(false));
        deployer.deploy("first");
    }

    @Test(priority = 5) @OperateOnDeployment("first")
    public void insideReplacement() throws Exception { check(1, 0, "Second"); }

    @Test(priority = 6) @OperateOnDeployment("second")
    public void secondStayedLive() throws Exception { check(2, 1, "First"); }

    @Test(priority = 7) @RunAsClient @OperateOnDeployment("second")
    public void removeFirst() throws IOException {
        var replacement = worker(1);
        deployer.undeploy("first");
        assertStopped(replacement);
    }

    private record Worker(Path directory, long pid) {}

    private static String marker(long controllerPid, int id) {
        return "isolation-worker-" + controllerPid + "-" + id;
    }

    private static Worker worker(int id) throws IOException {
        String marker = marker(ProcessHandle.current().pid(), id);
        try (var directories = Files.list(Path.of("target", "deployments"))) {
            var matches = directories.filter(path -> Files.isRegularFile(path.resolve(marker))).toList();
            assertEquals(matches.size(), 1, "Expected one worker directory for deployment " + id);
            var directory = matches.getFirst();
            return new Worker(directory, Long.parseLong(Files.readString(directory.resolve(marker))));
        }
    }

    private static void assertStopped(Worker worker) {
        assertFalse(ProcessHandle.of(worker.pid()).map(ProcessHandle::isAlive).orElse(false),
                "Worker still running after undeploy: " + worker.pid());
        assertTrue(Files.notExists(worker.directory()), "Worker directory remains: " + worker.directory());
    }

    private void check(int expected, int previous, String sibling) throws Exception {
        assertEquals(System.getProperty("config_ordinal"), "120");
        assertEquals(System.getProperty("mp.tck.prop.dummy"), "dummy");
        assertEquals(System.getProperty("customer.hobby"), "Tennis");
        assertEquals(System.getenv("config_ordinal"), "45");
        assertEquals(System.getenv("my_int_property"), "45");
        assertEquals(System.getenv("MY_BOOLEAN_PROPERTY"), "true");
        assertEquals(System.getenv("my_string_property"), "haha");
        assertEquals(System.getenv("MY_STRING_PROPERTY"), "woohoo");
        assertEquals(System.getenv("MP_TCK_ENV_DUMMY"), "dummy");
        assertEquals(System.getenv("customer_name"), "Bob");
        assertEquals(id, expected);
        assertEquals(calls++, previous);
        var deployment = ArchiveIsolationIT.class.getModule();
        var loader = Thread.currentThread().getContextClassLoader();
        long workerPid = ProcessHandle.current().pid();
        System.out.printf("Archive fixture %d runner PID %d worker PID %d module %s loader %s@%x%n",
                expected, runnerPid, workerPid, deployment.getName(), loader.getClass().getName(),
                System.identityHashCode(loader));
        assertNotEquals(workerPid, runnerPid);
        assertTrue(deployment.isNamed());
        assertSame(loader, deployment.getClassLoader());
        try (var stream = loader.getResourceAsStream("META-INF/isolation-fixture.txt")) {
            assertNotNull(stream);
            assertEquals(new String(stream.readAllBytes(), StandardCharsets.UTF_8),
                    expected == 1 ? "first.jar" : "second.jar");
        }
        var services = ServiceLoader.load(IntSupplier.class).stream().toList();
        assertEquals(services.size(), 1);
        var provider = services.getFirst();
        assertSame(provider.type().getModule(), deployment);
        assertEquals(provider.get().getAsInt(), expected);
        assertThrows(ClassNotFoundException.class, () -> loader.loadClass("com.guicedee.tck.isolation.ArchiveProviders$" + sibling));
        assertThrows(ClassNotFoundException.class, () -> loader.loadClass("org.eclipse.microprofile.config.tck.ConverterTest"));
        assertFalse(loader.getResources("org/eclipse/microprofile/config/tck/ConverterTest.class").hasMoreElements());
        Files.writeString(Path.of(marker(runnerPid, expected)), Long.toString(workerPid));
    }
}
