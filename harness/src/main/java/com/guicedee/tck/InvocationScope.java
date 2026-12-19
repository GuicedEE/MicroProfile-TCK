// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import com.guicedee.client.IGuiceContext;
import com.guicedee.client.scopes.CallScopeProperties;
import com.guicedee.client.scopes.CallScopeSource;
import com.guicedee.client.scopes.CallScoper;
import io.vertx.core.Vertx;
import io.vertx.core.internal.ContextInternal;
import org.jboss.arquillian.core.api.annotation.Observes;
import org.jboss.arquillian.core.spi.EventContext;
import org.jboss.arquillian.test.spi.event.suite.Before;
import org.jboss.arquillian.test.spi.event.suite.After;

/** Keeps the runner's thread and deployment class loader while giving each invocation its own call. */
public final class InvocationScope implements AutoCloseable {
    private final ContextInternal context;
    private final ContextInternal previous;
    private final CallScoper scope;
    private final ClassLoader loader;

    // Arquillian constructs the Local protocol observer separately from open invocation scopes.
    public static final class Local {
        private final ThreadLocal<InvocationScope> invocation = new ThreadLocal<>();

        public void before(@Observes(precedence = 1000) EventContext<Before> event) {
            if (GuicedEEContainer.deployed) invocation.set(new InvocationScope());
            try {
                event.proceed();
            } catch (Throwable failure) {
                closeInvocation();
                throw failure;
            }
        }

        public void after(@Observes(precedence = 1000) EventContext<After> event) {
            try { event.proceed(); }
            finally { closeInvocation(); }
        }

        private void closeInvocation() {
            var scope = invocation.get();
            invocation.remove();
            if (scope != null) scope.close();
        }
    }

    InvocationScope() {
        scope = IGuiceContext.get(CallScoper.class);
        loader = Thread.currentThread().getContextClassLoader();
        context = ((ContextInternal) IGuiceContext.get(Vertx.class).getOrCreateContext()).duplicate();
        previous = context.beginDispatch();
        try {
            Thread.currentThread().setContextClassLoader(loader);
            scope.enter();
            IGuiceContext.get(CallScopeProperties.class).setSource(CallScopeSource.Test);
        } catch (Throwable failure) {
            close();
            throw failure;
        }
    }

    @Override public void close() {
        try {
            if (scope.isStartedScope()) scope.exit();
        } finally {
            context.endDispatch(previous);
            Thread.currentThread().setContextClassLoader(loader);
        }
    }
}
