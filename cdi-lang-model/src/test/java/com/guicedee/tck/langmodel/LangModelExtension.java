// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck.langmodel;

import jakarta.enterprise.inject.build.compatible.spi.BuildCompatibleExtension;
import jakarta.enterprise.inject.build.compatible.spi.Enhancement;
import jakarta.enterprise.lang.model.declarations.ClassInfo;
import org.jboss.cdi.lang.model.tck.LangModelVerifier;

public final class LangModelExtension implements BuildCompatibleExtension {
    private static int invocations;

    static {
        // The in-process protocol defines a new module-layer loader.
        LangModelExtension.class.getClassLoader().setPackageAssertionStatus(LangModelVerifier.class.getPackageName(), true);
    }

    @Enhancement(types = LangModelVerifier.class)
    public void verify(ClassInfo model) {
        LangModelVerifier.verify(model);
        invocations++;
    }

    public static int invocationCount() {
        return invocations;
    }
}
