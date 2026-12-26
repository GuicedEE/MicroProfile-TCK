// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck.rest;

import org.junit.platform.engine.FilterResult;
import org.junit.platform.engine.TestDescriptor;
import org.junit.platform.engine.support.descriptor.MethodSource;
import org.junit.platform.launcher.PostDiscoveryFilter;

import java.util.Arrays;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Leaves out the classes that matrix.json records as not applicable to Guiced REST, named by the
 * {@code tck.rest.excluded} system property (class names separated by colons, which survive cmd.exe argument splitting). The same filter applies to the suite run
 * and to the selection discovery, so the two always cover the same invocations.
 */
public final class RestApplicabilityFilter implements PostDiscoveryFilter {
    private final Set<String> excluded = Arrays.stream(System.getProperty("tck.rest.excluded", "").split(":"))
            .map(String::trim).filter(name -> !name.isEmpty()).collect(Collectors.toUnmodifiableSet());

    @Override
    public FilterResult apply(TestDescriptor descriptor) {
        if (!excluded.isEmpty() && descriptor.getSource().orElse(null) instanceof MethodSource method
                && excluded.contains(method.getClassName())) {
            return FilterResult.excluded("not applicable to Guiced REST (see matrix.json applicability)");
        }
        return FilterResult.included(null);
    }
}
