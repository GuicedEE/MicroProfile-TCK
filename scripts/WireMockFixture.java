// SPDX-License-Identifier: Apache-2.0
import com.github.tomakehurst.wiremock.standalone.WireMockServerRunner;

/** Starts the standalone WireMock server the REST Client TCK expects; WireMock 3 has no static main on its runner. */
public class WireMockFixture {
    public static void main(String[] args) {
        new WireMockServerRunner().run(args);
    }
}
