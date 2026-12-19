// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import com.google.inject.AbstractModule;
import com.google.inject.Guice;
import com.google.inject.name.Names;
import com.guicedee.client.IGuiceContext;
import jakarta.inject.Inject;
import junit.framework.Test;
import junit.framework.TestCase;
import junit.framework.TestSuite;
import org.atinject.tck.Tck;
import org.atinject.tck.auto.*;
import org.atinject.tck.auto.accessories.SpareTire;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public final class InjectionVerificationTest extends TestSuite {
    public static Test suite() throws IOException {
        IGuiceContext.modules.add(new AbstractModule() {
            protected void configure() {
                bind(Car.class).to(Convertible.class);
                bind(Seat.class).annotatedWith(Drivers.class).to(DriversSeat.class);
                bind(Engine.class).to(V8Engine.class);
                bind(Tire.class).annotatedWith(Names.named("spare")).to(SpareTire.class);
                requestStaticInjection(Convertible.class, SpareTire.class);
            }
        });
        if (Tck.class.getModule().isNamed()) {
            IGuiceContext.registerModule(Tck.class);
        } else {
            IGuiceContext.registerModule(com.guicedee.cdi.GuiceCDIModule.class);
        }
        var context = IGuiceContext.instance();
        context.getConfig()
                .setServiceLoadWithClassPath(true)
                .setClasspathScanning(true)
                .setAnnotationScanning(true);
        context.inject();
        var suite = Tck.testsFor(IGuiceContext.get(Car.class), true, true);
        for (Class<?> type : List.of(Tck.class, Inject.class, Guice.class, context.getClass())) {
            System.out.printf("Jakarta Inject input: %s in %s from %s%n", type.getName(), type.getModule(),
                    type.getProtectionDomain().getCodeSource().getLocation());
        }
        String selection = System.getProperty("tck.inject.selection");
        if (selection != null) {
            var methods = new ArrayList<String>();
            collectMethods(suite, methods);
            Files.write(Path.of(selection), methods);
        }
        return suite;
    }

    private static void collectMethods(Test test, List<String> methods) {
        if (test instanceof TestSuite suite) {
            for (int i = 0; i < suite.testCount(); i++) {
                collectMethods(suite.testAt(i), methods);
            }
        } else if (test instanceof TestCase testCase) {
            methods.add(testCase.getClass().getName() + "#" + testCase.getName());
        } else {
            throw new IllegalStateException("Unexpected test from Jakarta Inject factory: " + test);
        }
    }
}
