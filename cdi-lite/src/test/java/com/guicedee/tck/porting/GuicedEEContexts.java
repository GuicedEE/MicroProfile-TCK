// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck.porting;

import jakarta.enterprise.context.Dependent;
import com.guicedee.cdi.CdiRequestContext;
import com.guicedee.client.IGuiceContext;
import jakarta.enterprise.context.spi.Context;
import jakarta.enterprise.inject.spi.CDI;
import org.jboss.cdi.tck.spi.Contexts;

/** Context lookup delegates to the actual CDI provider; lifecycle gaps fail explicitly. */
public final class GuicedEEContexts implements Contexts<Context> {
    @Override
    public Context getRequestContext() {
        return IGuiceContext.get(CdiRequestContext.class);
    }

    @Override
    public Context getDependentContext() {
        return CDI.current().getBeanManager().getContext(Dependent.class);
    }

    @Override
    public void setActive(Context context) {
        if (context instanceof CdiRequestContext request) request.setActive(true);
        else throw unsupported("setActive");
    }

    @Override
    public void setInactive(Context context) {
        if (context instanceof CdiRequestContext request) request.setActive(false);
        else throw unsupported("setInactive");
    }

    @Override
    public void destroyContext(Context context) {
        if (context instanceof CdiRequestContext request) request.destroyInstances();
        else throw unsupported("destroyContext");
    }

    private static UnsupportedOperationException unsupported(String operation) {
        return new UnsupportedOperationException(
                "HARNESS-CDI-CONTEXT: no verified Guiced lifecycle hook for " + operation);
    }
}
