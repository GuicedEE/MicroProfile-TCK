package com.guicedee.tck;

import java.io.IOException;
import java.net.URL;
import java.util.Enumeration;

/**
 * Wraps the deployment class loader so that a resource name with a leading slash resolves as it does in an application
 * server. ClassLoader.getResource treats the slash as part of the name, but several official tests look resources up that
 * way through the context class loader, so a lookup that returned nothing would be taken as the resource being absent.
 */
final class SlashTolerantLoader extends ClassLoader {
    SlashTolerantLoader(ClassLoader parent) {
        super(parent);
    }

    private static String strip(String name) {
        return name.startsWith("/") ? name.substring(1) : name;
    }

    @Override
    public URL getResource(String name) {
        return super.getResource(strip(name));
    }

    @Override
    public Enumeration<URL> getResources(String name) throws IOException {
        return super.getResources(strip(name));
    }
}
