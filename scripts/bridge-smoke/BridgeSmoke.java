// SPDX-License-Identifier: Apache-2.0
package smoke;

import com.guicedee.client.IGuiceContext;
import com.google.inject.Injector;
import java.lang.module.ResolvedModule;
import java.lang.reflect.InvocationTargetException;
import java.util.Comparator;

/** Launch against the complete generated module path, with no TCK classpath. */
public class BridgeSmoke {
    public static void main(String[] args) throws Exception {
        boolean expected = switch (args[0]) {
            case "plain" -> false;
            case "cdi" -> true;
            default -> throw new IllegalArgumentException("Expected plain or cdi");
        };
        System.out.println("RuntimeJava\t" + System.getProperty("java.runtime.version")
                + "\t" + System.getProperty("java.vendor"));
        System.out.println("RuntimeClasspath\t" + System.getProperty("java.class.path"));
        ModuleLayer.boot().configuration().modules().stream()
                .sorted(Comparator.comparing(ResolvedModule::name))
                .forEach(module -> System.out.println("RuntimeModule\t" + module.name() + "\t"
                        + module.reference().location().map(Object::toString).orElse("-")));
        var paths = java.util.Arrays.stream(System.getProperty("jdk.module.path").split(java.io.File.pathSeparator))
                .map(java.nio.file.Path::of).toArray(java.nio.file.Path[]::new);
        var modules = java.lang.module.ModuleFinder.of(paths);
        if (modules.find("com.guicedee.cdi").isPresent() != expected)
            throw new AssertionError("Wrong bridge presence on complete module path");
        boolean apiPresent = modules.find("jakarta.cdi").isPresent();
        if (expected && !apiPresent) throw new AssertionError("Missing CDI API");
        if (!expected && apiPresent) {
            if (!Boolean.getBoolean("smoke.allowApiOnly"))
                throw new AssertionError("Unexpected CDI API on clean plain module path");
            System.out.println("API_ONLY Jakarta CDI API is present in the published graph");
        }
        boolean bridge = ModuleLayer.boot().findModule("com.guicedee.cdi").isPresent();
        if (bridge != expected) throw new AssertionError("Unexpected bridge visibility");
        IGuiceContext.registerModule(BridgeSmoke.class);
        var context = IGuiceContext.getContext();
        try {
            context.inject();
            context.getLoadingFinished().toCompletionStage().toCompletableFuture().get(60, java.util.concurrent.TimeUnit.SECONDS);
            if (IGuiceContext.get(Injector.class) == null) throw new AssertionError("Missing injector");
            if (!bridge && ModuleLayer.boot().findModule("jakarta.cdi").isPresent()) {
                var api = Class.forName("jakarta.enterprise.inject.spi.CDI");
                try {
                    api.getMethod("current").invoke(null);
                    throw new AssertionError("CDI provider active without the add-on");
                } catch (java.lang.reflect.InvocationTargetException unavailable) {
                    if (!(unavailable.getCause() instanceof IllegalStateException)) throw unavailable;
                }
            }
            if (bridge) {
                var api = Class.forName("jakarta.enterprise.inject.spi.CDI");
                var provider = api.getMethod("current").invoke(null);
                if (!"com.guicedee.cdi".equals(provider.getClass().getModule().getName()))
                    throw new AssertionError("Unexpected CDI provider " + provider.getClass());
                origin("RuntimeApi", api.getName(), api);
                origin("RuntimeProvider", api.getName(), provider.getClass());
            }
            probe("io.vertx.core.http.HttpServer", null);
            probe("jakarta.ws.rs.ext.RuntimeDelegate", "getInstance");
            probe("org.eclipse.microprofile.config.spi.ConfigProviderResolver", "instance");
            probe("jakarta.json.spi.JsonProvider", "provider");
            probe("jakarta.json.bind.spi.JsonbProvider", "provider");
        } finally {
            context.destroy();
        }
        System.out.println("BridgeSmoke OK " + args[0]);
    }

    // Use each API's own provider lookup, which applies its normal service-loading rules.
    private static void probe(String name, String selector) {
        try {
            var api = Class.forName(name, false, BridgeSmoke.class.getClassLoader());
            origin("RuntimeApi", name, api);
            if (selector != null) {
                var provider = api.getMethod(selector).invoke(null);
                origin("RuntimeProvider", name, provider.getClass());
            }
        } catch (ClassNotFoundException absent) {
            System.out.println("RuntimeApiAbsent\t" + name);
        } catch (InvocationTargetException failure) {
            System.out.println("RuntimeProbeFailed\t" + name + "\t" + failure.getCause().getClass().getName());
        } catch (ReflectiveOperationException | LinkageError failure) {
            System.out.println("RuntimeProbeFailed\t" + name + "\t" + failure.getClass().getName());
        }
    }

    private static void origin(String kind, String api, Class<?> type) {
        var module = type.getModule();
        var source = type.getProtectionDomain().getCodeSource();
        System.out.println(kind + "\t" + api + "\t" + type.getName() + "\t"
                + (module.isNamed() ? module.getName() : "unnamed") + "\t"
                + (source == null ? "-" : source.getLocation()));
    }
}
