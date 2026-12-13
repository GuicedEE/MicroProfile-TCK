package smoke;

import com.guicedee.client.IGuiceContext;
import com.google.inject.Injector;

/** Launch against the complete generated module path, with no TCK classpath. */
public class BridgeSmoke {
    public static void main(String[] args) throws Exception {
        boolean expected = switch (args[0]) {
            case "plain" -> false;
            case "cdi" -> true;
            default -> throw new IllegalArgumentException("Expected plain or cdi");
        };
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
            }
            System.out.println("BridgeSmoke OK " + args[0]);
        } finally {
            context.destroy();
        }
    }
}
