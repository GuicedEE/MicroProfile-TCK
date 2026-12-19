// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import jakarta.json.spi.JsonProvider;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;

class JsonProviderIdentityTest {
    @Test
    void recordsProvider() {
        var type = JsonProvider.provider().getClass();
        System.out.println("JSON-P provider " + type.getName() + " from " +
                type.getProtectionDomain().getCodeSource().getLocation());
        assertEquals("org.eclipse.parsson.JsonProviderImpl", type.getName());
    }
}
