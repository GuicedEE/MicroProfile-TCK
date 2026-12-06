package com.guicedee.tck.isolation;

import static org.testng.Assert.*;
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
                .addAsManifestResource(new StringAsset("deployment.id=" + id), "microprofile-config.properties");
    }

    @ArquillianResource private Deployer deployer;
    @Inject @ConfigProperty(name = "deployment.id") private int id;
    private static int calls;

    @Test(priority = 1) @RunAsClient @OperateOnDeployment("second")
    public void deployFirst() { deployer.deploy("first"); }

    @Test(priority = 2) @OperateOnDeployment("first")
    public void insideFirst() throws Exception { check(1, 0, "Second"); }

    @Test(priority = 3) @OperateOnDeployment("second")
    public void insideSecond() throws Exception { check(2, 0, "First"); }

    @Test(priority = 4) @RunAsClient @OperateOnDeployment("second")
    public void replaceFirst() {
        deployer.undeploy("first");
        deployer.deploy("first");
    }

    @Test(priority = 5) @OperateOnDeployment("first")
    public void insideReplacement() throws Exception { check(1, 0, "Second"); }

    @Test(priority = 6) @OperateOnDeployment("second")
    public void secondStayedLive() throws Exception { check(2, 1, "First"); }

    @Test(priority = 7) @RunAsClient @OperateOnDeployment("second")
    public void removeFirst() { deployer.undeploy("first"); }

    private void check(int expected, int previous, String sibling) throws Exception {
        assertEquals(id, expected);
        assertEquals(calls++, previous);
        var services = ServiceLoader.load(IntSupplier.class).stream().toList();
        assertEquals(services.size(), 1);
        assertEquals(services.getFirst().get().getAsInt(), expected);
        var loader = Thread.currentThread().getContextClassLoader();
        assertThrows(ClassNotFoundException.class, () -> loader.loadClass("com.guicedee.tck.isolation.ArchiveProviders$" + sibling));
        assertThrows(ClassNotFoundException.class, () -> loader.loadClass("org.eclipse.microprofile.config.tck.ConverterTest"));
        assertFalse(loader.getResources("org/eclipse/microprofile/config/tck/ConverterTest.class").hasMoreElements());
    }
}
