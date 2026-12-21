import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { messages } from "../i18n/messages";
import { I18nProvider } from "../i18n/provider";

const totals = {
  cargo_type_count: 1, piece_count: 2, total_weight_kg: "20", total_volume_cm3: "960000",
};
const container = {
  id: "CT-1", length_cm: "1200", width_cm: "240", height_cm: "260", max_payload_kg: "20000",
};
const item = (id: string, quantity = 2) => ({
  id, length_cm: "100", width_cm: "80", height_cm: "60",
  unit_weight_kg: "10", quantity,
  allowed_orientations: ["standard_0"],
  allow_items_above: false, allow_items_below: false, loading_order: 1,
  orientation_dimensions: [{ orientation: "standard_0", x_mm: 1000, y_mm: 800, z_mm: 600 }],
});
const placement = (id: string, index: number, x: number, containerIndex = 1) => ({
  piece: { cargo_item_id: id, piece_index: index },
  container_index: containerIndex,
  orientation: "standard_0",
  x_mm: x, y_mm: 0, z_mm: 0, supports: [],
  dimensions: { x_mm: 1000, y_mm: 800, z_mm: 600 },
});
const packedOne = {
  container_template: container, cargo_items: [item("A", 2)], totals,
  containers: [{
    index: 1, total_weight_kg: "20",
    placements: [placement("A", 1, 0), placement("A", 2, 1000)],
  }],
  outside: [], optimality: "not_proven",
  proof: { budget: 200000, explored: 0, completed: false },
};
const packedTwo = {
  ...packedOne,
  containers: [
    { index: 1, total_weight_kg: "10", placements: [placement("A", 1, 0)] },
    { index: 2, total_weight_kg: "10", placements: [placement("A", 2, 0, 2)] },
  ],
};
const packedOutside = {
  ...packedOne,
  cargo_items: [item("A", 1), item("B", 1)],
  totals: { ...totals, cargo_type_count: 2, piece_count: 2, total_weight_kg: "20", total_volume_cm3: "960000" },
  containers: [{ index: 1, total_weight_kg: "10", placements: [placement("A", 1, 0)] }],
  outside: [{ piece: { cargo_item_id: "B", piece_index: 1 }, code: "piece_outside_container" }],
};

function respond(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status, headers: { "Content-Type": "application/json" },
  });
}

function renderPlanner() {
  render(<I18nProvider><App /></I18nProvider>);
}

function panel() {
  return screen.getByRole("region", { name: "Packing" });
}

function workspace() {
  return screen.getByRole("region", { name: "Physical workspace" });
}

async function addCargo(id = "A", quantity = "2") {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText("Item ID"), id);
  await user.clear(screen.getByLabelText("Quantity"));
  await user.type(screen.getByLabelText("Quantity"), quantity);
  await user.click(screen.getByRole("button", { name: "Add item" }));
  return user;
}

function callsForPacking(fetchMock: { mock: { calls: Parameters<typeof fetch>[] } }) {
  return fetchMock.mock.calls.filter(([url]) =>
    url === "/api/v1/compositions/pack");
}

describe("packing workspace (SPEC 005) — RED", () => {
  it("sends the empty-safe draft to the dedicated API with an accessible loading state", async () => {
    let finish!: (value: Response) => void;
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementationOnce(
      () => new Promise<Response>((resolve) => { finish = resolve; }),
    ).mockResolvedValue(respond(packedOne));
    renderPlanner();
    const user = await addCargo();
    expect(within(panel()).getByText("No packing result yet.")).toBeInTheDocument();
    const run = within(panel()).getByRole("button", { name: "Run packing" });
    run.focus();
    await user.keyboard("{Enter}");
    expect(within(panel()).getByRole("status")).toHaveTextContent("Packing…");
    expect(within(panel()).getByRole("button", { name: "Packing…" })).toBeDisabled();
    await act(async () => { finish(respond(packedOne)); });
    expect(await within(panel()).findByText("Packing complete.")).toBeInTheDocument();
    expect(callsForPacking(fetchMock)).toHaveLength(1);
    const sent = JSON.parse(callsForPacking(fetchMock)[0][1]?.body as string);
    expect(sent.container_template).toMatchObject({ id: "CT-1" });
    expect(sent.cargo_items).toMatchObject([{ id: "A", quantity: 2 }]);
    expect(sent.placements).toBeUndefined();
  });

  it("fills the physical workspace draft and reports unproven optimality", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(packedOne));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    expect(await within(panel()).findByText("Packing complete.")).toBeInTheDocument();
    expect(within(panel()).getByText("Container 1: 2 pieces; Weight 20 kg")).toBeInTheDocument();
    expect(within(panel()).getByText("Optimality not proven.")).toBeInTheDocument();
    expect(within(panel()).queryByRole("combobox", { name: "Container" })).toBeNull();
    const list = within(panel()).getByRole("list", { name: "Container 1" });
    expect(within(list).getAllByRole("listitem")).toHaveLength(2);
    expect(within(list).getByText(/A #1/)).toHaveTextContent("0, 0, 0 mm");
    expect(within(list).getByText(/A #2/)).toHaveTextContent("1000, 0, 0 mm");
    expect(within(workspace()).getByRole("row", { name: /A #1/ })).toHaveTextContent("0, 0, 0 mm");
    expect(within(workspace()).getByRole("row", { name: /A #2/ })).toHaveTextContent("1000, 0, 0 mm");
    expect(within(panel()).getAllByRole("img", { name: "Plan view" })).toHaveLength(1);
    expect(within(panel()).getAllByRole("img", { name: "Elevation view" })).toHaveLength(1);
  });

  it("switches containers with a selector when the solver opens more than one", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(packedTwo));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await within(panel()).findByText("Packing complete.");
    const selector = within(panel()).getByRole("combobox", { name: "Container" });
    expect(within(selector).getAllByRole("option").map((option) => option.textContent))
      .toEqual(["Container 1", "Container 2"]);
    expect(within(panel()).getByText("Container 1: 1 pieces; Weight 10 kg")).toBeInTheDocument();
    await user.selectOptions(selector, "2");
    expect(within(panel()).getByText("Container 2: 1 pieces; Weight 10 kg")).toBeInTheDocument();
    const second = within(panel()).getByRole("list", { name: "Container 2" });
    expect(within(second).getByText(/A #2/)).toBeInTheDocument();
    expect(within(panel()).queryByRole("list", { name: "Container 1" })).toBeNull();
    // The draft keeps every packed piece, whatever the selected container.
    expect(within(workspace()).getByRole("row", { name: /A #1/ })).toHaveTextContent("0, 0, 0 mm");
    expect(within(workspace()).getByRole("row", { name: /A #2/ })).toHaveTextContent("0, 0, 0 mm");
  });

  it("lists outside pieces with a stable code without placing them", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(packedOutside));
    renderPlanner();
    const user = await addCargo("A", "1");
    await user.type(screen.getByLabelText("Item ID"), "B");
    await user.clear(screen.getByLabelText("Quantity"));
    await user.type(screen.getByLabelText("Quantity"), "1");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await within(panel()).findByText("Packing complete.");
    const outside = within(panel()).getByRole("list", { name: "Pieces outside containers" });
    expect(within(outside).getByText(/B #1/)).toHaveTextContent("Piece does not fit in any container.");
    expect(within(outside).getByText("piece_outside_container")).toBeInTheDocument();
    expect(within(workspace()).getByRole("row", { name: /A #1/ })).toHaveTextContent("0, 0, 0 mm");
    expect(within(workspace()).getByRole("row", { name: /B #1/ })).toHaveTextContent("Not placed");
  });

  it("distinguishes recoverable 422 details from a network error", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(respond({
        error: "domain_validation_failed",
        details: [{
          field: "cargo_items.0.length_cm", code: "must_be_whole_unit",
          reason: "must represent whole millimeters", value: "0.001",
        }],
      }, 422))
      .mockRejectedValueOnce(new Error("offline"));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    const alert = await within(panel()).findByRole("alert");
    expect(alert).toHaveTextContent("Could not run packing.");
    expect(alert).toHaveTextContent("cargo_items.0.length_cm");
    expect(alert).toHaveTextContent("must_be_whole_unit");
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    expect(await within(panel()).findByRole("alert")).toHaveTextContent("Could not run packing.");
    expect(within(panel()).queryByText("Packing complete.")).not.toBeInTheDocument();
  });

  it("localizes the panel in pt-BR without translating technical codes", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(respond(packedOutside))
      .mockResolvedValueOnce(respond(packedOutside));
    renderPlanner();
    const user = await addCargo("A", "1");
    await user.type(screen.getByLabelText("Item ID"), "B");
    await user.clear(screen.getByLabelText("Quantity"));
    await user.type(screen.getByLabelText("Quantity"), "1");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    const translated = screen.getByRole("region", { name: "Empacotamento" });
    expect(within(translated).getByRole("button", { name: "Executar empacotamento" })).toBeEnabled();
    await user.click(within(translated).getByRole("button", { name: "Executar empacotamento" }));
    expect(await within(translated).findByText("Empacotamento concluído.")).toBeInTheDocument();
    expect(within(translated).getByText("Optimalidade não provada.")).toBeInTheDocument();
    const outside = within(translated).getByRole("list", { name: "Peças fora dos containers" });
    expect(within(outside).getByText("A peça não cabe em nenhum container.")).toBeInTheDocument();
    expect(within(outside).getByText("piece_outside_container")).toBeInTheDocument();
    expect(Object.keys(messages.en).sort()).toEqual(Object.keys(messages["pt-BR"]).sort());
  });

  it("discards a stale result after the draft changes even if the old fetch resolves last", async () => {
    let finish!: (value: Response) => void;
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(
      () => new Promise<Response>((resolve) => { finish = resolve; }),
    );
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await user.click(screen.getByRole("button", { name: "Edit item A" }));
    await user.clear(screen.getByLabelText("Quantity"));
    await user.type(screen.getByLabelText("Quantity"), "3");
    await user.click(screen.getByRole("button", { name: "Save item" }));
    await act(async () => { finish(respond(packedOne)); });
    expect(within(panel()).queryByText("Packing complete.")).not.toBeInTheDocument();
    expect(within(panel()).getByText("No packing result yet.")).toBeInTheDocument();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    expect(callsForPacking(fetchMock)).toHaveLength(2);
    const sent = JSON.parse(callsForPacking(fetchMock)[1][1]?.body as string);
    expect(sent.cargo_items).toMatchObject([{ id: "A", quantity: 3 }]);
  });

  it("keeps keyboard-only packing controls reachable at a 375px viewport", async () => {
    const previousWidth = window.innerWidth;
    Object.defineProperty(window, "innerWidth", { configurable: true, value: 375 });
    try {
      vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(packedTwo));
      renderPlanner();
      const user = await addCargo();
      const run = within(panel()).getByRole("button", { name: "Run packing" });
      run.focus();
      await user.keyboard("{Enter}");
      expect(await within(panel()).findByText("Packing complete.")).toBeInTheDocument();
      const selector = within(panel()).getByRole("combobox", { name: "Container" });
      expect(selector).toBeVisible();
      selector.focus();
      await user.selectOptions(selector, "2");
      expect(within(panel()).getByText("Container 2: 1 pieces; Weight 10 kg")).toBeInTheDocument();
    } finally {
      Object.defineProperty(window, "innerWidth", { configurable: true, value: previousWidth });
    }
  });

  it("re-runs packing after editing the draft and replaces the previous placements", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(respond(packedOne))
      .mockResolvedValueOnce(respond({
        ...packedOne,
        containers: [{
          index: 1, total_weight_kg: "30",
          placements: [placement("A", 1, 0), placement("A", 2, 1000), placement("A", 3, 2000)],
        }],
        cargo_items: [item("A", 3)],
        totals: { ...totals, piece_count: 3, total_weight_kg: "30", total_volume_cm3: "1440000" },
      }));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await within(panel()).findByText("Packing complete.");
    expect(within(workspace()).queryByRole("row", { name: /A #3/ })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Edit item A" }));
    await user.clear(screen.getByLabelText("Quantity"));
    await user.type(screen.getByLabelText("Quantity"), "3");
    await user.click(screen.getByRole("button", { name: "Save item" }));
    await waitFor(() => expect(within(panel()).getByText("No packing result yet.")).toBeInTheDocument());
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    expect(await within(panel()).findByText("Packing complete.")).toBeInTheDocument();
    expect(within(workspace()).getByRole("row", { name: /A #3/ })).toHaveTextContent("2000, 0, 0 mm");
    expect(callsForPacking(fetchMock)).toHaveLength(2);
  });
});

describe("packing proof indicator (SPEC 006) — RED", () => {
  const proven = {
    ...packedOne,
    optimality: "proven",
    proof: { budget: 200000, explored: 7, completed: true },
  };
  const exhausted = {
    ...packedOne,
    proof: { budget: 200000, explored: 200000, completed: false },
  };
  const notAttempted = {
    ...packedOne,
    proof: { budget: 200000, explored: 0, completed: false },
  };

  it("announces a proven minimum from the API with its budget and no unproven claim", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(proven));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await within(panel()).findByText("Packing complete.");
    const status = within(panel()).getByText("Minimum container count proven.");
    expect(status.closest('[role="status"]')).not.toBeNull();
    expect(within(panel()).getByText("Proof search: 7 of 200000 configurations explored.")).toBeInTheDocument();
    expect(within(panel()).getByText("The exact search established the minimum.")).toBeInTheDocument();
    expect(within(panel()).queryByText("Optimality not proven.")).toBeNull();
    expect(within(panel()).queryByText(/minimum number of containers is never proven/)).toBeNull();
    expect(within(workspace()).getByRole("row", { name: /A #1/ })).toBeInTheDocument();
  });

  it("shows budget exhaustion without claiming a minimum and keeps the feasible solution", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(exhausted));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await within(panel()).findByText("Packing complete.");
    const status = within(panel()).getByText("Optimality not proven.");
    expect(status.closest('[role="status"]')).not.toBeNull();
    expect(within(panel()).getByText("Proof search: 200000 of 200000 configurations explored.")).toBeInTheDocument();
    expect(within(panel()).getByText("Exact search reached its budget; minimum not proven.")).toBeInTheDocument();
    expect(within(panel()).queryByText("Minimum container count proven.")).toBeNull();
    expect(within(panel()).getByRole("list", { name: "Container 1" })).toBeInTheDocument();
  });

  it("distinguishes proof not attempted from an exhausted search", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(notAttempted));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await within(panel()).findByText("Packing complete.");
    expect(within(panel()).getByText("Proof search: 0 of 200000 configurations explored.")).toBeInTheDocument();
    expect(within(panel()).getByText("Exact proof not attempted for this composition.")).toBeInTheDocument();
    expect(within(panel()).queryByText("Exact search reached its budget; minimum not proven.")).toBeNull();
  });

  it("localizes the proven status and technical counts without another API request", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(proven));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await within(panel()).findByText("Minimum container count proven.");
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    const translated = screen.getByRole("region", { name: "Empacotamento" });
    expect(within(translated).getByText("Número mínimo de containers comprovado.")).toBeInTheDocument();
    expect(within(translated).getByText("Busca da prova: 7 de 200000 configurações exploradas.")).toBeInTheDocument();
    expect(within(translated).getByText("A busca exata comprovou o mínimo.")).toBeInTheDocument();
    expect(callsForPacking(fetchMock)).toHaveLength(1);
    expect(Object.keys(messages.en).sort()).toEqual(Object.keys(messages["pt-BR"]).sort());
  });

  it("localizes the exhausted status in pt-BR at a 375px viewport using the keyboard", async () => {
    const previousWidth = window.innerWidth;
    Object.defineProperty(window, "innerWidth", { configurable: true, value: 375 });
    try {
      vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(exhausted));
      renderPlanner();
      const user = await addCargo();
      await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
      const translated = screen.getByRole("region", { name: "Empacotamento" });
      const run = within(translated).getByRole("button", { name: "Executar empacotamento" });
      run.focus();
      await user.keyboard("{Enter}");
      const status = await within(translated).findByText("Optimalidade não provada.");
      expect(status.closest('[role="status"]')).not.toBeNull();
      expect(within(translated).getByText("Busca da prova: 200000 de 200000 configurações exploradas.")).toBeVisible();
      expect(within(translated).getByText("A busca exata atingiu o limite; mínimo não comprovado.")).toBeVisible();
    } finally {
      Object.defineProperty(window, "innerWidth", { configurable: true, value: previousWidth });
    }
  });

  it("removes an obsolete proof after editing and exposes the new response on re-run", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(respond(proven))
      .mockResolvedValueOnce(respond(exhausted));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await within(panel()).findByText("Minimum container count proven.");
    await user.click(screen.getByRole("button", { name: "Edit item A" }));
    await user.clear(screen.getByLabelText("Quantity"));
    await user.type(screen.getByLabelText("Quantity"), "3");
    await user.click(screen.getByRole("button", { name: "Save item" }));
    await waitFor(() => expect(within(panel()).queryByText("Minimum container count proven.")).toBeNull());
    expect(within(panel()).getByText("No packing result yet.")).toBeInTheDocument();
    await user.click(within(panel()).getByRole("button", { name: "Run packing" }));
    await within(panel()).findByText("Exact search reached its budget; minimum not proven.");
    expect(within(panel()).queryByText("The exact search established the minimum.")).toBeNull();
  });
});
