// SPDX-License-Identifier: Apache-2.0
package com.guicedee.tck;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import javax.xml.XMLConstants;
import javax.xml.parsers.DocumentBuilderFactory;
import org.w3c.dom.Element;
import org.w3c.dom.Node;

/** Bridges the application and servlet prefix of an upstream REST WAR into the worker. */
final class ArchiveRestApplication {
    private ArchiveRestApplication() {}

    static void configure(Path descriptor, List<String> command) throws Exception {
        if (!Files.isRegularFile(descriptor)) return;
        var factory = DocumentBuilderFactory.newInstance();
        factory.setNamespaceAware(true);
        factory.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "");
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
        factory.setExpandEntityReferences(false);
        Element webApplication;
        try (var input = Files.newInputStream(descriptor)) {
            webApplication = factory.newDocumentBuilder().parse(input).getDocumentElement();
        }

        var applications = new LinkedHashMap<String, String>();
        for (Element servlet : elements(webApplication, "servlet")) {
            for (Element parameter : elements(servlet, "init-param")) {
                if ("jakarta.ws.rs.Application".equals(text(parameter, "param-name"))) {
                    applications.put(text(servlet, "servlet-name"), text(parameter, "param-value"));
                }
            }
        }
        if (applications.isEmpty()) return;
        if (applications.size() != 1) throw new IOException("Expected one REST application in " + descriptor);

        var application = applications.firstEntry();
        for (Element mapping : elements(webApplication, "servlet-mapping")) {
            if (!application.getKey().equals(text(mapping, "servlet-name"))) continue;
            String pattern = text(mapping, "url-pattern");
            if (!pattern.startsWith("/") || !pattern.endsWith("/*")) {
                throw new IOException("Unsupported REST prefix mapping " + pattern + " in " + descriptor);
            }
            command.add("-DREST_APPLICATION_CLASS=" + application.getValue());
            command.add("-DREST_APPLICATION_PATH=" + pattern.substring(0, pattern.length() - 1));
            return;
        }
        throw new IOException("Missing REST application mapping in " + descriptor);
    }

    private static List<Element> elements(Element parent, String name) {
        var result = new java.util.ArrayList<Element>();
        for (Node child = parent.getFirstChild(); child != null; child = child.getNextSibling()) {
            if (child instanceof Element element && name.equals(element.getLocalName())) result.add(element);
        }
        return result;
    }

    private static String text(Element parent, String name) {
        return elements(parent, name).stream().findFirst().map(Node::getTextContent).orElse("").trim();
    }
}
