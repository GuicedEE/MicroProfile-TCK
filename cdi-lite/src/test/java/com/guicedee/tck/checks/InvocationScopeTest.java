// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck.checks;

import com.guicedee.client.IGuiceContext;
import com.guicedee.client.scopes.CallScopeProperties;
import com.guicedee.client.scopes.CallScopeSource;
import jakarta.inject.Inject;
import org.jboss.arquillian.container.test.api.Deployment;
import org.jboss.arquillian.testng.Arquillian;
import org.jboss.shrinkwrap.api.ShrinkWrap;
import org.jboss.shrinkwrap.api.spec.JavaArchive;
import org.testng.annotations.Test;

import static org.testng.Assert.*;

/** Runs through both protocols. Field enrichment and the test method must see one fresh call. */
public class InvocationScopeTest extends Arquillian {
    private static CallScopeProperties first;
    @Inject private CallScopeProperties injected;

    @Deployment public static JavaArchive archive() {
        return ShrinkWrap.create(JavaArchive.class).addClass(InvocationScopeTest.class);
    }

    @Test public void rememberCall() {
        assertSame(injected, IGuiceContext.get(CallScopeProperties.class));
        assertEquals(injected.getSource(), CallScopeSource.Test);
        first = injected;
    }

    @Test(dependsOnMethods = "rememberCall") public void followingCallIsFresh() {
        assertNotNull(first);
        assertNotSame(first, injected);
        assertSame(injected, IGuiceContext.get(CallScopeProperties.class));
    }
}
