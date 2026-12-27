// @vitest-environment jsdom
import { it, expect, vi, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function setup(password: string) {
  vi.stubGlobal("scrollTo", () => {});
  vi.stubGlobal("WebSocket", undefined);
  render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}>
        <App />
      </QueryClientProvider>
    </MemoryRouter>,
  );
  fireEvent.change(screen.getByLabelText("Username"), {
    target: { value: "admin" },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: password },
  });
  fireEvent.click(screen.getByText("Sign in"));
}
it("rejects short passwords without a request", async () => {
  const call = vi.fn();
  vi.stubGlobal("fetch", call);
  setup("short");
  expect((await screen.findByRole("alert")).textContent).toContain("12");
  expect(call).not.toHaveBeenCalled();
});
it("shows login failure", async () => {
  vi.stubGlobal("fetch", async () =>
    Response.json({ detail: "Invalid login" }, { status: 401 }),
  );
  setup("fixture passphrase");
  expect((await screen.findByRole("alert")).textContent).toContain(
    "Invalid login",
  );
});
it("loads, navigates and filters case records", async () => {
  vi.stubGlobal("fetch", async (url: string) =>
    Response.json(
      url.endsWith("login")
        ? { token: "fixture" }
        : url.endsWith("home")
          ? {
              me: "1",
              people: [{ id: "1", name: "admin", role: "Administrator" }],
              cases: [
                {
                  id: "a",
                  reference: "AB",
                  scope: { title: "Fixture", status: "Open" },
                },
              ],
            }
          : { threads: [], events: [], messages: [], findings: [] },
    ),
  );
  setup("fixture passphrase");
  fireEvent.click(await screen.findByText("Cases"));
  expect(await screen.findByText("Open", { selector: "button" })).toBeTruthy();
  fireEvent.change(screen.getByPlaceholderText("Search records"), {
    target: { value: "missing" },
  });
  expect(screen.getByText("No matching records.")).toBeTruthy();
});
