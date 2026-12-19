// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck.langmodel;

import jakarta.enterprise.inject.build.compatible.spi.BuildCompatibleExtension;
import org.jboss.arquillian.container.test.api.Deployment;
import org.jboss.arquillian.testng.Arquillian;
import org.jboss.cdi.lang.model.tck.LangModelVerifier;
import org.jboss.shrinkwrap.api.ShrinkWrap;
import org.jboss.shrinkwrap.api.spec.WebArchive;
import org.jboss.shrinkwrap.api.asset.StringAsset;
import org.testng.Assert;
import org.testng.annotations.Test;

public final class LanguageModelVerificationTest extends Arquillian {
    @Deployment
    public static WebArchive deployment() {
        return ShrinkWrap.create(WebArchive.class, "language-model.war")
                .addClasses(LanguageModelVerificationTest.class, LangModelExtension.class)
                .addPackages(true, LangModelVerifier.class.getPackage())
                .addAsServiceProvider(BuildCompatibleExtension.class, LangModelExtension.class)
                .addAsWebInfResource(
                        new StringAsset(
                                "<beans xmlns=\"https://jakarta.ee/xml/ns/jakartaee\" bean-discovery-mode=\"annotated\" version=\"4.0\"/>"),
                        "beans.xml");
    }

    @Test
    public void officialLanguageModelVerifierWasInvoked() throws ReflectiveOperationException {
        // The Local protocol runs the test outside the module that owns the extension.
        var extension = Class.forName(LangModelExtension.class.getName(), false,
                Thread.currentThread().getContextClassLoader());
        Assert.assertEquals(
                (int) extension.getMethod("invocationCount").invoke(null),
                1,
                "The runtime must invoke the official verifier through its build-compatible extension lifecycle");
    }
}
