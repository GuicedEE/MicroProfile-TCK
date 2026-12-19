// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck.isolation;

import java.util.function.IntSupplier;

public final class ArchiveProviders {
    public static final class First implements IntSupplier {
        public int getAsInt() { return 1; }
    }
    public static final class Second implements IntSupplier {
        public int getAsInt() { return 2; }
    }
}
