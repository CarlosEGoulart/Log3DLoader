import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { messages } from "../i18n/messages";
import { I18nProvider } from "../i18n/provider";

const a1 = { cargo_item_id: "A", piece_index: 1 };
const a2 = { cargo_item_id: "A", piece_index: 2 };
const b1 = { cargo_item_id: "B", piece_index: 1 };
const totals = {
  cargo_type_count: 1, piece_count: 2, total_weight_kg: "20", total_volume_cm3: "960000",
};
const container = {
  id: "CT-1", length_cm: "1200", width_cm: "240", height_cm: "260", max_payload_kg: "20000",
};
const item = (id: string, loading_order: number, quantity = 1) => ({
  id, length_cm: "100", width_cm: "80", height_cm: "60",
  unit_weight_kg: "10", quantity,
  allowed_orientations: ["standard_0"],
  allow_items_above: false, allow_items_below: false, loading_order,
  orientation_dimensions: [{ orientation: "standard_0", x_mm: 1000, y_mm: 800, z_mm: 600 }],
});
const empty = {
  container_template: container, cargo_items: [],
  totals: { ...totals, cargo_type_count: 0, piece_count: 0, total_weight_kg: "0", total_volume_cm3: "0" },
  unloading_groups: [], coverage: "complete", valid: true, violations: [],
};
const partial = {
  container_template: container, cargo_items: [item("A", 1, 2)],
  totals, unloading_groups: [{ loading_order: 1, pieces: [a1, a2] }],
  coverage: "partial", valid: false, violations: [],
};
const conflict = {
  ...partial,
  cargo_items: [item("A", 1, 2), item("B", 5)],
  totals: { ...totals, cargo_type_count: 2, piece_count: 3, total_weight_kg: "30", total_volume_cm3: "1440000" },
  violations: [{
    code: "group_order_conflict",
    reason: "Source group must be at least the target group to unload first.",
    field: "dependencies[A:1]", piece: a1, related_pieces: [b1],
  }],
  unloading_groups: [
    { loading_order: 5, pieces: [b1] },
    { loading_order: 1, pieces: [a1, a2] },
  ],
};
const complete = {
  ...partial, coverage: "complete", valid: true, violations: [],
};
const fixedPartial = {
  ...conflict, cargo_items: [item("A", 5, 2), item("B", 5)],
  unloading_groups: [{ loading_order: 5, pieces: [a1, a2, b1] }],
  violations: [],
};

function respond(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status, headers: { "Content-Type": "application/json" },
  });
}

function renderPlanner() {
  render(<I18nProvider><App /></I18nProvider>);
}

function panel() {
  return screen.getByRole("region", { name: "Unloading order" });
}

async function addCargo(id = "A", quantity = "2") {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText("Item ID"), id);
  await user.clear(screen.getByLabelText("Quantity"));
  await user.type(screen.getByLabelText("Quantity"), quantity);
  await user.click(screen.getByRole("button", { name: "Add item" }));
  return user;
}

async function addConflictingPair(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText("Item ID"), "B");
  await user.clear(screen.getByLabelText("Stop group"));
  await user.type(screen.getByLabelText("Stop group"), "5");
  await user.click(screen.getByRole("button", { name: "Add item" }));
  await user.click(within(panel()).getByRole("button", { name: "Add unloading dependency" }));
  await user.selectOptions(within(panel()).getByRole("combobox", { name: "Keep until unloaded" }), "B:1");
  await user.click(within(panel()).getByRole("button", { name: "Save unloading dependency" }));
}

function callsForUnloading(fetchMock: { mock: { calls: Parameters<typeof fetch>[] } }) {
  return fetchMock.mock.calls.filter(([url]) =>
    url === "/api/v1/compositions/validate-unloading");
}

describe("unloading workspace (SPEC 004) — RED", () => {
  it("exposes an accessible empty state and sends the empty draft to the dedicated API", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(empty));
    renderPlanner();
    expect(within(panel()).getByText("No stop groups yet.")).toBeInTheDocument();
    const user = userEvent.setup();
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    expect(await within(panel()).findByText("No groups to unload.")).toBeInTheDocument();
    expect(callsForUnloading(fetchMock)).toHaveLength(1);
    const sent = JSON.parse(callsForUnloading(fetchMock)[0][1]?.body as string);
    expect(sent).toMatchObject({ cargo_items: [], placements: [], dependencies: [] });
    expect(sent.container_template).toMatchObject({ id: "CT-1" });
  });

  it("uses API groups in descending stop order and corrects the existing cargo group field", async () => {
    const ordered = {
      ...partial, coverage: "partial", valid: false, violations: [],
      cargo_items: [item("A", 2), item("B", 9)],
      totals: { ...totals, cargo_type_count: 2 },
      unloading_groups: [
        { loading_order: 9, pieces: [b1] },
        { loading_order: 2, pieces: [a1] },
      ],
    };
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(ordered));
    renderPlanner();
    const user = await addCargo("A", "1");
    await user.type(screen.getByLabelText("Item ID"), "B");
    await user.clear(screen.getByLabelText("Stop group"));
    await user.type(screen.getByLabelText("Stop group"), "9");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.click(screen.getByRole("button", { name: "Edit item A" }));
    expect(screen.getByLabelText("Stop group")).toHaveValue(1);
    await user.clear(screen.getByLabelText("Stop group"));
    await user.type(screen.getByLabelText("Stop group"), "2");
    await user.click(screen.getByRole("button", { name: "Save item" }));
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    const order = await within(panel()).findByRole("list", { name: "Unload groups, highest first" });
    expect(within(order).getAllByRole("listitem").map((element) => element.textContent))
      .toEqual(expect.arrayContaining([expect.stringContaining("9"), expect.stringContaining("2")]));
    expect(within(order).getAllByRole("listitem")[0]).toHaveTextContent("B #1");
    expect(within(order).getAllByRole("listitem")[1]).toHaveTextContent("A #1");
    const sent = JSON.parse(callsForUnloading(fetchMock)[0][1]?.body as string);
    expect(sent.cargo_items.find((cargo: { id: string }) => cargo.id === "A").loading_order).toBe(2);
    expect(within(panel()).queryByText(/physical loading sequence/i)).not.toBeInTheDocument();
  });

  it("edits declared dependencies independently of placement supports and sends both to the API", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(partial));
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Add unloading dependency" }));
    expect(within(panel()).getByRole("combobox", { name: "Unload first" })).toBeInTheDocument();
    await user.selectOptions(within(panel()).getByRole("combobox", { name: "Unload first" }), "A:1");
    await user.selectOptions(within(panel()).getByRole("combobox", { name: "Keep until unloaded" }), "A:2");
    await user.click(within(panel()).getByRole("button", { name: "Save unloading dependency" }));
    await user.click(screen.getByRole("button", { name: "Edit placement A #1" }));
    await user.click(screen.getByRole("checkbox", { name: "Support A #2" }));
    await user.click(screen.getByRole("button", { name: "Save placement A #1" }));
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    await within(panel()).findByText("Unloading coverage is partial.");
    const sent = JSON.parse(callsForUnloading(fetchMock)[0][1]?.body as string);
    expect(sent.dependencies).toEqual([{ piece: a1, target: a2 }]);
    expect(sent.placements).toMatchObject([{ piece: a1, supports: [a2] }]);
    await user.click(within(panel()).getByRole("button", {
      name: "Remove unloading dependency A #1 → A #2",
    }));
    expect(screen.getByRole("button", { name: "Edit placement A #1" })).toBeInTheDocument();
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    await waitFor(() => expect(callsForUnloading(fetchMock)).toHaveLength(2));
    const after = JSON.parse(callsForUnloading(fetchMock)[1][1]?.body as string);
    expect(after.dependencies).toEqual([]);
    expect(after.placements[0].supports).toEqual([a2]);
  });

  it("edits a declared dependency without changing a saved placement", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(partial));
    renderPlanner();
    const user = await addCargo();
    await user.click(screen.getByRole("button", { name: "Edit placement A #1" }));
    await user.click(screen.getByRole("button", { name: "Save placement A #1" }));
    await user.click(within(panel()).getByRole("button", { name: "Add unloading dependency" }));
    await user.click(within(panel()).getByRole("button", { name: "Save unloading dependency" }));
    await user.click(within(panel()).getByRole("button", {
      name: "Edit unloading dependency A #1 → A #2",
    }));
    await user.selectOptions(within(panel()).getByRole("combobox", { name: "Unload first" }), "A:2");
    await user.selectOptions(within(panel()).getByRole("combobox", { name: "Keep until unloaded" }), "A:1");
    await user.click(within(panel()).getByRole("button", { name: "Save unloading dependency" }));
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    await within(panel()).findByText("Unloading coverage is partial.");
    const sent = JSON.parse(callsForUnloading(fetchMock)[0][1]?.body as string);
    expect(sent.dependencies).toEqual([{ piece: a2, target: a1 }]);
    expect(sent.placements).toMatchObject([{ piece: a1 }]);
  });

  it("shows partial coverage and a known conflict simultaneously with a focusable piece warning", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(conflict));
    renderPlanner();
    const user = await addCargo();
    await addConflictingPair(user);
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    expect(await within(panel()).findByText("Unloading coverage is partial.")).toBeInTheDocument();
    expect(within(panel()).getByText("Stop group conflict.")).toBeInTheDocument();
    expect(within(panel()).getByText("group_order_conflict")).toBeInTheDocument();
    expect(within(panel()).getByText("dependencies[A:1]")).toBeInTheDocument();
    const warning = within(panel()).getByRole("button", { name: /A #1.*Stop group conflict/i });
    warning.focus();
    await user.keyboard("{Enter}");
    expect(screen.getByRole("row", { name: /A #1/ })).toHaveAttribute("aria-selected", "true");
  });

  it("keeps placements while correcting a group and relies on the next API result", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(respond(conflict))
      .mockResolvedValueOnce(respond(fixedPartial));
    renderPlanner();
    const user = await addCargo();
    await addConflictingPair(user);
    await user.click(screen.getByRole("button", { name: "Edit placement A #1" }));
    await user.click(screen.getByRole("button", { name: "Save placement A #1" }));
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    await within(panel()).findByText("Stop group conflict.");
    await user.click(screen.getByRole("button", { name: "Edit item A" }));
    await user.clear(screen.getByLabelText("Stop group"));
    await user.type(screen.getByLabelText("Stop group"), "5");
    await user.click(screen.getByRole("button", { name: "Save item" }));
    expect(within(panel()).queryByText("Stop group conflict.")).not.toBeInTheDocument();
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    expect(await within(panel()).findByText("Unloading coverage is partial.")).toBeInTheDocument();
    expect(within(panel()).queryByText("Stop group conflict.")).not.toBeInTheDocument();
    const sent = JSON.parse(callsForUnloading(fetchMock)[1][1]?.body as string);
    expect(sent.cargo_items[0].loading_order).toBe(5);
    expect(sent.placements).toMatchObject([{ piece: a1 }]);
  });

  it("shows the API's complete valid result after positioning every piece", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(complete));
    renderPlanner();
    const user = await addCargo();
    for (const index of [1, 2]) {
      await user.click(screen.getByRole("button", { name: `Edit placement A #${index}` }));
      await user.click(screen.getByRole("button", { name: `Save placement A #${index}` }));
    }
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    expect(await within(panel()).findByText("Unloading groups are valid.")).toBeInTheDocument();
    expect(within(panel()).queryByText("Unloading coverage is partial.")).not.toBeInTheDocument();
  });

  it("announces loading and distinguishes recoverable 422 from a network error", async () => {
    let finish!: (value: Response) => void;
    vi.spyOn(globalThis, "fetch")
      .mockImplementationOnce(() => new Promise<Response>((resolve) => { finish = resolve; }))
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
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    expect(within(panel()).getByRole("status")).toHaveTextContent("Validating unloading…");
    expect(within(panel()).getByRole("button", { name: "Validating unloading…" })).toBeDisabled();
    finish(respond(partial));
    expect(await within(panel()).findByText("Unloading coverage is partial.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Edit item A" }));
    await user.clear(screen.getAllByLabelText("Length (cm)")[1]);
    await user.type(screen.getAllByLabelText("Length (cm)")[1], "0.001");
    await user.click(screen.getByRole("button", { name: "Save item" }));
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    const error = await within(panel()).findByRole("alert");
    expect(error).toHaveTextContent("cargo_items.0.length_cm");
    expect(error).toHaveTextContent("must_be_whole_unit");
    expect(within(panel()).queryByText("Stop group conflict.")).not.toBeInTheDocument();
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    expect(await within(panel()).findByRole("alert")).toHaveTextContent("Could not validate unloading.");
    expect(screen.getByRole("row", { name: /A #1/ })).toBeInTheDocument();
  });

  it("localizes group controls, warnings and 422 errors in pt-BR without translating technical codes", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(respond(conflict))
      .mockResolvedValueOnce(respond({
        error: "domain_validation_failed",
        details: [{
          field: "cargo_items.0.length_cm", code: "must_be_whole_unit",
          reason: "must represent whole millimeters", value: "0.001",
        }],
      }, 422));
    renderPlanner();
    const user = await addCargo();
    await addConflictingPair(user);
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    const unloading = screen.getByRole("region", { name: "Ordem de descarga" });
    expect(screen.getByLabelText("Grupo de parada")).toBeInTheDocument();
    expect(within(unloading).getByRole("button", { name: "Validar descarga" })).toBeEnabled();
    await user.click(within(unloading).getByRole("button", { name: "Validar descarga" }));
    expect(await within(unloading).findByText("Cobertura de descarga parcial.")).toBeInTheDocument();
    expect(within(unloading).getByText("Conflito entre grupos de parada.")).toBeInTheDocument();
    expect(within(unloading).getByText("group_order_conflict")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Editar item A" }));
    await user.clear(screen.getAllByLabelText("Comprimento (cm)")[1]);
    await user.type(screen.getAllByLabelText("Comprimento (cm)")[1], "0.001");
    await user.click(screen.getByRole("button", { name: "Salvar item" }));
    await user.click(within(unloading).getByRole("button", { name: "Validar descarga" }));
    const alert = await within(unloading).findByRole("alert");
    expect(alert).toHaveTextContent("cargo_items.0.length_cm");
    expect(alert).toHaveTextContent("must_be_whole_unit");
    expect(alert).not.toHaveTextContent("must represent whole millimeters");
    expect(Object.keys(messages.en).sort()).toEqual(Object.keys(messages["pt-BR"]).sort());
  });

  it("discards stale responses after dependency or placement edits even if the old fetch resolves last", async () => {
    const pending: Array<(response: Response) => void> = [];
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(
      () => new Promise<Response>((resolve) => pending.push(resolve)),
    );
    renderPlanner();
    const user = await addCargo();
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    await user.click(within(panel()).getByRole("button", { name: "Add unloading dependency" }));
    await user.selectOptions(within(panel()).getByRole("combobox", { name: "Keep until unloaded" }), "A:2");
    await user.click(within(panel()).getByRole("button", { name: "Save unloading dependency" }));
    await user.click(screen.getByRole("button", { name: "Edit placement A #1" }));
    await user.click(screen.getByRole("button", { name: "Save placement A #1" }));
    await user.click(screen.getByRole("button", { name: "Edit item A" }));
    await user.clear(screen.getByLabelText("Stop group"));
    await user.type(screen.getByLabelText("Stop group"), "5");
    await user.click(screen.getByRole("button", { name: "Save item" }));
    await user.click(within(panel()).getByRole("button", { name: "Validate unloading" }));
    expect(callsForUnloading(fetchMock)).toHaveLength(2);
    const revised = {
      ...partial, cargo_items: [item("A", 5, 2)],
      unloading_groups: [{ loading_order: 5, pieces: [a1, a2] }],
    };
    pending[1](respond(revised));
    expect(await within(panel()).findByText("Unloading coverage is partial.")).toBeInTheDocument();
    await act(async () => { pending[0](respond(partial)); });
    await waitFor(() => expect(within(panel()).getByRole("list", { name: "Unload groups, highest first" }))
      .toHaveTextContent("5"));
    expect(within(panel()).getByRole("list", { name: "Unload groups, highest first" }))
      .not.toHaveTextContent("Group 1");
  });

  it("keeps keyboard-only dependency controls reachable at a 375px viewport", async () => {
    const previousWidth = window.innerWidth;
    Object.defineProperty(window, "innerWidth", { configurable: true, value: 375 });
    try {
      vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(partial));
      renderPlanner();
      const user = await addCargo();
      const add = within(panel()).getByRole("button", { name: "Add unloading dependency" });
      add.focus();
      await user.keyboard("{Enter}");
      const source = within(panel()).getByRole("combobox", { name: "Unload first" });
      expect(source).toBeVisible();
      expect(within(panel()).getByRole("combobox", { name: "Keep until unloaded" })).toBeVisible();
      const save = within(panel()).getByRole("button", { name: "Save unloading dependency" });
      save.focus();
      await user.keyboard("{Enter}");
      const validate = within(panel()).getByRole("button", { name: "Validate unloading" });
      validate.focus();
      await user.keyboard("{Enter}");
      expect(await within(panel()).findByText("Unloading coverage is partial.")).toBeInTheDocument();
    } finally {
      Object.defineProperty(window, "innerWidth", { configurable: true, value: previousWidth });
    }
  });
});
