// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import com.guicedee.client.IGuiceContext;
import com.google.inject.Injector;
import java.lang.reflect.Method;
import org.jboss.arquillian.test.spi.TestEnricher;

public final class GuicedEETestEnricher implements TestEnricher {
    private static boolean deploymentActive() {
        return ArchiveWorker.active || GuicedEEContainer.deployed;
    }

    public void enrich(Object testCase) {
        if (deploymentActive()) IGuiceContext.get(Injector.class).injectMembers(testCase);
    }

    public Object[] resolve(Method method) {
        var values = new Object[method.getParameterCount()];
        if (!deploymentActive() || !Boolean.getBoolean("tck.cdi.parameters") || values.length == 0)
            return values;
        return CdiParameters.resolve(method);
    }
}
