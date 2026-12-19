// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck.rest;

import org.junit.platform.engine.discovery.DiscoverySelectors;
import org.junit.platform.engine.support.descriptor.MethodSource;
import org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder;
import org.junit.platform.launcher.core.LauncherFactory;

/** Discovers the upstream Core Profile selection without invoking test methods. */
public final class RestSuiteSelection {
    public static void main(String[] args) {
        var request = LauncherDiscoveryRequestBuilder.request()
                .selectors(DiscoverySelectors.selectClass("ee.jakarta.tck.coreprofile.rs.CoreProfileRestTCKSuite"))
                .build();
        var plan = LauncherFactory.create().discover(request);
        plan.getRoots().stream()
                .flatMap(root -> plan.getDescendants(root).stream())
                .filter(test -> test.isTest())
                .map(test -> (MethodSource) test.getSource().orElseThrow())
                .map(method -> method.getClassName() + "#" + method.getMethodName())
                .sorted()
                .forEach(System.out::println);
    }
}
