import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { I18nProvider } from "../i18n/provider";

const empty = {
  container_template: {
    id: "CT-1", length_cm: "1200", width_cm: "240",
    height_cm: "260", max_payload_kg: "20000",
  },
  cargo_items: [],
  totals: {
    cargo_type_count: 0, piece_count: 0,
    total_weight_kg: "0", total_volume_cm3: "0",
  },
};
const stored = {
  id: "plan-1", name: "Example", revision: 1,
  created_at: "2026-01-01T00:00:00+00:00",
  updated_at: "2026-01-01T00:00:00+00:00",
  composition: empty,
};

function json(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status, headers: { "Content-Type": "application/json" },
  });
}

function renderPlanner() {
  render(<I18nProvider><App /></I18nProvider>);
}

describe("persisted plan library (SPEC 009) — RED", () => {
  it("opens a real library with loading and empty states", async () => {
    const user = userEvent.setup();
    let finish!: (response: Response) => void;
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(
      () => new Promise<Response>((resolve) => { finish = resolve; }),
    );
    renderPlanner();
    await user.click(screen.getByRole("button", { name: "Open plan library" }));
    const panel = screen.getByRole("region", { name: "Plan library" });
    expect(within(panel).getByRole("status")).toHaveTextContent("Loading plans…");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/plans", expect.objectContaining({ method: "GET" }),
    );
    finish(json([]));
    expect(await within(panel).findByText("No saved plans yet.")).toBeInTheDocument();
  });

  it("creates from the current draft, then saves with its latest revision", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (url, init) => {
      if (url === "/api/v1/plans" && init?.method === "GET") return json([]);
      if (url === "/api/v1/plans" && init?.method === "POST") return json(stored, 201);
      if (url === "/api/v1/plans/plan-1" && init?.method === "PUT") {
        return json({ ...stored, revision: 2 });
      }
      throw new Error(`unexpected fetch: ${url}`);
    });
    renderPlanner();
    await user.type(screen.getByLabelText("Item ID"), "CURRENT");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.click(screen.getByRole("button", { name: "Open plan library" }));
    await user.type(screen.getByRole("textbox", { name: "Plan name" }), "Example");
    await user.click(screen.getByRole("button", { name: "Create plan" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/plans",
      expect.objectContaining({
        method: "POST",
        body: expect.stringContaining('"id":"CURRENT"'),
      }),
    ));
    expect(await screen.findByText("Example · v1")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Save plan" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/plans/plan-1",
      expect.objectContaining({
        method: "PUT",
        body: expect.stringContaining('"expected_revision":1'),
      }),
    ));
  });

  it("warns before opening another plan and preserves an unsaved draft on cancel", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (url) =>
      url === "/api/v1/plans" ? json([stored]) : json(stored));
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
    renderPlanner();
    await user.type(screen.getByLabelText("Item ID"), "CURRENT");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.click(screen.getByRole("button", { name: "Open plan library" }));
    expect(await screen.findByText("Example · v1")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Open Example" }));
    expect(confirm).toHaveBeenCalled();
    expect(screen.getByText("CURRENT")).toBeInTheDocument();
    expect(screen.getByLabelText("Container ID")).toHaveValue("CT-1");
  });

  it("reports a conflict without discarding local edits", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (url, init) => {
      if (url === "/api/v1/plans" && init?.method === "GET") return json([]);
      if (url === "/api/v1/plans" && init?.method === "POST") return json(stored, 201);
      return json({ error: "plan_conflict", details: [] }, 409);
    });
    renderPlanner();
    await user.click(screen.getByRole("button", { name: "Open plan library" }));
    await user.type(screen.getByRole("textbox", { name: "Plan name" }), "Example");
    await user.click(screen.getByRole("button", { name: "Create plan" }));
    expect(await screen.findByText("Example · v1")).toBeInTheDocument();
    await user.type(screen.getByLabelText("Item ID"), "CURRENT");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.click(screen.getByRole("button", { name: "Save plan" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("conflict");
    expect(screen.getByText("CURRENT")).toBeInTheDocument();
  });
});
