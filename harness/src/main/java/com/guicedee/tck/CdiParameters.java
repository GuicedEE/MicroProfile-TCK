// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import java.lang.reflect.Method;
import java.lang.reflect.Type;
import java.lang.annotation.Annotation;
import java.util.HashSet;
import java.util.Set;
import jakarta.enterprise.inject.Default;
import jakarta.enterprise.inject.spi.*;

/** Loaded only by deployments that explicitly request CDI parameter enrichment. */
final class CdiParameters {
    private CdiParameters() {}

    static Object[] resolve(Method method) {
        return resolveCdiParameters(method, CDI.current().getBeanManager());
    }

    static Object[] resolveCdiParameters(Method method, BeanContainer manager) {
        var values = new Object[method.getParameterCount()];
        for (int i = 0; i < values.length; i++) {
            Type type = method.getGenericParameterTypes()[i];
            Set<Annotation> qualifiers = new HashSet<>();
            for (var annotation : method.getParameterAnnotations()[i]) {
                if (manager.isQualifier(annotation.annotationType())) qualifiers.add(annotation);
            }
            if (qualifiers.isEmpty()) qualifiers.add(Default.Literal.INSTANCE);
            var beans = manager.getBeans(type, qualifiers.toArray(Annotation[]::new));
            var bean = manager.resolve(beans);
            if (bean == null)
                throw new jakarta.enterprise.inject.UnsatisfiedResolutionException(
                        "No CDI bean for test parameter " + type);
            values[i] = manager.getReference(bean, type, manager.createCreationalContext(bean));
        }
        return values;
    }
}
