import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { messages } from "../i18n/messages";
import { I18nProvider } from "../i18n/provider";

const first = { cargo_item_id: "A", piece_index: 1 };
const second = { cargo_item_id: "A", piece_index: 2 };
const cargo = {
  id: "A", length_cm: "100", width_cm: "80", height_cm: "60",
  unit_weight_kg: "10", quantity: 2,
  allowed_orientations: [
    "standard_0", "standard_90", "turn_up_0", "turn_up_90",
    "turn_side_0", "turn_side_90",
  ],
  allow_items_above: false, allow_items_below: false, loading_order: 1,
  orientation_dimensions: [
    { orientation: "standard_0", x_mm: 1000, y_mm: 800, z_mm: 600 },
    { orientation: "standard_90", x_mm: 800, y_mm: 1000, z_mm: 600 },
    { orientation: "turn_up_0", x_mm: 1000, y_mm: 600, z_mm: 800 },
    { orientation: "turn_up_90", x_mm: 600, y_mm: 1000, z_mm: 800 },
    { orientation: "turn_side_0", x_mm: 800, y_mm: 600, z_mm: 1000 },
    { orientation: "turn_side_90", x_mm: 600, y_mm: 800, z_mm: 1000 },
  ],
};
const base = {
  container_template: {
    id: "CT-1", length_cm: "1200", width_cm: "240",
    height_cm: "260", max_payload_kg: "20000",
  },
  cargo_items: [cargo],
  totals: { cargo_type_count: 1, piece_count: 2, total_weight_kg: "20", total_volume_cm3: "960000" },
};
const placed = {
  piece: first, container_index: 1, orientation: "standard_0",
  x_mm: 0, y_mm: 0, z_mm: 0, supports: [],
  dimensions: { x_mm: 1000, y_mm: 800, z_mm: 600 },
};
const unplaced = {
  code: "piece_unplaced", reason: "Piece has no placement.",
  field: "placements[A:2]", piece: second, related_pieces: [],
};
const invalid = { ...base, valid: false, placements: [placed], violations: [unplaced] };
const valid = {
  ...base, valid: true, placements: [
    placed, { ...placed, piece: second, x_mm: 1000 },
  ], violations: [],
};

function respond(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status, headers: { "Content-Type": "application/json" },
  });
}

function renderWorkspace() {
  render(<I18nProvider><App /></I18nProvider>);
}

async function addCargo(quantity = "2") {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText("Item ID"), "A");
  await user.clear(screen.getByLabelText("Quantity"));
  await user.type(screen.getByLabelText("Quantity"), quantity);
  await user.click(screen.getByRole("button", { name: "Add item" }));
  return user;
}

function workspace() {
  return screen.getByRole("region", { name: "Physical workspace" });
}

describe("physical workspace (SPEC 003)", () => {
  it("expands quantity into stable one-based piece rows without placing them implicitly", async () => {
    renderWorkspace();
    expect(within(workspace()).getByText("No pieces to position.")).toBeInTheDocument();
    const user = await addCargo("3");
    expect(within(workspace()).getByRole("row", { name: /A #1/ })).toBeInTheDocument();
    expect(within(workspace()).getByRole("row", { name: /A #2/ })).toBeInTheDocument();
    expect(within(workspace()).getByRole("row", { name: /A #3/ })).toBeInTheDocument();
    expect(within(workspace()).getAllByText("Not placed")).toHaveLength(3);
    await user.click(screen.getByRole("button", { name: "Edit item A" }));
    await user.clear(screen.getByLabelText("Quantity"));
    await user.type(screen.getByLabelText("Quantity"), "2");
    await user.click(screen.getByRole("button", { name: "Save item" }));
    expect(within(workspace()).queryByRole("row", { name: /A #3/ })).not.toBeInTheDocument();
    expect(within(workspace()).getByRole("row", { name: /A #2/ })).toBeInTheDocument();
  });

  it("can validate an empty composition without inventing pieces", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(respond({
      ...base, cargo_items: [],
      totals: { cargo_type_count: 0, piece_count: 0, total_weight_kg: "0", total_volume_cm3: "0" },
      valid: true, placements: [], violations: [],
    }));
    renderWorkspace();
    const user = userEvent.setup();
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    expect(await within(workspace()).findByText("Physical composition is valid.")).toBeInTheDocument();
    const sent = JSON.parse(fetchMock.mock.calls[0][1]?.body as string);
    expect(sent).toMatchObject({ cargo_items: [], placements: [] });
  });

  it("edits only one identical piece, preserving orientation, coordinates and explicit supports", async () => {
    renderWorkspace();
    const user = await addCargo();
    await user.click(within(workspace()).getByRole("button", { name: "Edit placement A #2" }));
    await user.selectOptions(within(workspace()).getByLabelText("Orientation — A #2"), "standard_90");
    await user.clear(within(workspace()).getByLabelText("X (mm) — A #2"));
    await user.type(within(workspace()).getByLabelText("X (mm) — A #2"), "800");
    await user.clear(within(workspace()).getByLabelText("Y (mm) — A #2"));
    await user.type(within(workspace()).getByLabelText("Y (mm) — A #2"), "0");
    await user.clear(within(workspace()).getByLabelText("Z (mm) — A #2"));
    await user.type(within(workspace()).getByLabelText("Z (mm) — A #2"), "600");
    await user.click(within(workspace()).getByRole("checkbox", { name: "Support A #1" }));
    await user.click(within(workspace()).getByRole("button", { name: "Save placement A #2" }));
    expect(within(workspace()).getByRole("row", { name: /A #1/ })).toHaveTextContent("Not placed");
    expect(within(workspace()).getByRole("row", { name: /A #2/ })).toHaveTextContent("800");
    await user.click(within(workspace()).getByRole("button", { name: "Edit placement A #2" }));
    expect(within(workspace()).getByLabelText("Orientation — A #2")).toHaveValue("standard_90");
    expect(within(workspace()).getByLabelText("Z (mm) — A #2")).toHaveValue(600);
    expect(within(workspace()).getByRole("checkbox", { name: "Support A #1" })).toBeChecked();
    await user.click(within(workspace()).getByRole("button", { name: "Remove placement A #2" }));
    expect(within(workspace()).getByRole("row", { name: /A #2/ })).toHaveTextContent("Not placed");
  });

  it("supports keyboard editing and validation without a pointer", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(invalid));
    renderWorkspace();
    const user = await addCargo();
    const edit = within(workspace()).getByRole("button", { name: "Edit placement A #1" });
    edit.focus();
    await user.keyboard("{Enter}");
    expect(within(workspace()).getByLabelText("X (mm) — A #1")).toBeInTheDocument();
    const save = within(workspace()).getByRole("button", { name: "Save placement A #1" });
    save.focus();
    await user.keyboard("{Enter}");
    const validate = within(workspace()).getByRole("button", { name: "Validate placements" });
    validate.focus();
    await user.keyboard("{Enter}");
    expect(await within(workspace()).findByText("Physical conflicts found.")).toBeInTheDocument();
  });

  it("sends only explicitly placed pieces with integer mm and structured references", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(invalid));
    renderWorkspace();
    const user = await addCargo();
    await user.click(within(workspace()).getByRole("button", { name: "Edit placement A #1" }));
    await user.click(within(workspace()).getByRole("button", { name: "Save placement A #1" }));
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    await screen.findByText("Physical conflicts found.");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/compositions/validate-placements",
      expect.objectContaining({ method: "POST" }),
    );
    const sent = JSON.parse(fetchMock.mock.calls[0][1]?.body as string);
    expect(sent.cargo_items[0]).toMatchObject({ id: "A", quantity: 2, loading_order: 1 });
    expect(sent.container_template).toMatchObject({ id: "CT-1" });
    expect(sent.placements).toEqual([{
      piece: first, container_index: 1, orientation: "standard_0",
      x_mm: 0, y_mm: 0, z_mm: 0, supports: [],
    }]);
  });

  it("distinguishes empty, loading, physical invalidity, validity and recoverable network failure", async () => {
    let resolve!: (response: Response) => void;
    const fetchMock = vi.spyOn(globalThis, "fetch")
      .mockImplementationOnce(() => new Promise<Response>((finish) => { resolve = finish; }))
      .mockResolvedValueOnce(respond(valid))
      .mockRejectedValueOnce(new Error("offline"));
    renderWorkspace();
    const user = await addCargo();
    await user.click(within(workspace()).getByRole("button", { name: "Edit placement A #1" }));
    await user.click(within(workspace()).getByRole("button", { name: "Save placement A #1" }));
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    expect(within(workspace()).getByRole("status")).toHaveTextContent("Validating placements…");
    expect(within(workspace()).getByRole("button", { name: "Validating placements…" })).toBeDisabled();
    resolve(respond(invalid));
    expect(await within(workspace()).findByText("Physical conflicts found.")).toBeInTheDocument();
    expect(within(workspace()).getByText("Piece has no placement.")).toBeInTheDocument();
    for (const index of (["1", "2"] as const)) {
      await user.click(within(workspace()).getByRole("button", { name: `Edit placement A #${index}` }));
      if (index === "2") {
        await user.clear(within(workspace()).getByLabelText("X (mm) — A #2"));
        await user.type(within(workspace()).getByLabelText("X (mm) — A #2"), "1000");
      }
      await user.click(within(workspace()).getByRole("button", { name: `Save placement A #${index}` }));
    }
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    expect(await within(workspace()).findByText("Physical composition is valid.")).toBeInTheDocument();
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    expect(await within(workspace()).findByRole("alert")).toHaveTextContent("Could not validate placements.");
    expect(within(workspace()).getByRole("row", { name: /A #1/ })).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("shows a 422 shape error without treating it as physical invalidity or clearing edits", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond({
      error: "request_validation_failed",
      details: [{ field: "placements.0.x_mm", code: "int_type", reason: "Input should be a valid integer", value: 1.5 }],
    }, 422));
    renderWorkspace();
    const user = await addCargo();
    await user.click(within(workspace()).getByRole("button", { name: "Edit placement A #1" }));
    await user.clear(within(workspace()).getByLabelText("X (mm) — A #1"));
    await user.type(within(workspace()).getByLabelText("X (mm) — A #1"), "12");
    await user.click(within(workspace()).getByRole("button", { name: "Save placement A #1" }));
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    expect(await within(workspace()).findByRole("alert")).toHaveTextContent("placements.0.x_mm");
    expect(within(workspace()).queryByText("Physical conflicts found.")).not.toBeInTheDocument();
    expect(within(workspace()).getByRole("row", { name: /A #1/ })).toHaveTextContent("12");
  });

  it("localizes malformed API errors without translating their codes or field paths", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond({
      error: "request_validation_failed",
      details: [{
        field: "placements.0.x_mm", code: "int_type",
        reason: "Input should be a valid integer", value: 1.5,
      }],
    }, 422));
    renderWorkspace();
    const user = await addCargo();
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    const panel = screen.getByRole("region", { name: "Área física" });
    await user.click(within(panel).getByRole("button", { name: "Validar posições" }));
    const alert = await within(panel).findByRole("alert");
    expect(alert).toHaveTextContent("Valor inválido.");
    expect(alert).toHaveTextContent("placements.0.x_mm");
    expect(alert).toHaveTextContent("int_type");
    expect(alert).not.toHaveTextContent("Input should be a valid integer");
  });

  it("shows API-authoritative conflicts on accessible plan and elevation views", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(invalid));
    renderWorkspace();
    const user = await addCargo();
    await user.click(within(workspace()).getByRole("button", { name: "Edit placement A #1" }));
    await user.click(within(workspace()).getByRole("button", { name: "Save placement A #1" }));
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    expect(await within(workspace()).findByText("Physical conflicts found.")).toBeInTheDocument();
    expect(within(workspace()).getByRole("img", { name: "Plan view" })).toBeInTheDocument();
    expect(within(workspace()).getByRole("img", { name: "Elevation view" })).toBeInTheDocument();
    await user.click(within(workspace()).getByRole("button", { name: /A #2.*Piece has no placement/ }));
    expect(within(workspace()).getByRole("row", { name: /A #2/ })).toHaveAttribute("aria-selected", "true");
    expect(within(workspace()).getByText("A #2 — not placed")).toBeInTheDocument();
    expect(within(workspace()).getByText("A #1 — X 0, Y 0, Z 0 mm; 1000 × 800 × 600 mm")).toBeInTheDocument();
    expect(within(workspace()).getByText(/piece_unplaced/)).toBeInTheDocument();
  });

  it("uses the API-provided oriented extents for the plan and elevation, not cargo dimensions", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond({
      ...valid,
      placements: [
        placed,
        {
          ...placed, piece: second, orientation: "standard_90", x_mm: 1000,
          dimensions: { x_mm: 800, y_mm: 1000, z_mm: 600 },
        },
      ],
    }));
    renderWorkspace();
    const user = await addCargo();
    for (const index of (["1", "2"] as const)) {
      await user.click(within(workspace()).getByRole("button", { name: `Edit placement A #${index}` }));
      if (index === "2") {
        await user.selectOptions(within(workspace()).getByLabelText("Orientation — A #2"), "standard_90");
        await user.clear(within(workspace()).getByLabelText("X (mm) — A #2"));
        await user.type(within(workspace()).getByLabelText("X (mm) — A #2"), "1000");
      }
      await user.click(within(workspace()).getByRole("button", { name: `Save placement A #${index}` }));
    }
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    expect(await within(workspace()).findByText("Physical composition is valid.")).toBeInTheDocument();
    const plan = within(workspace()).getByRole("img", { name: "Plan view" });
    const elevation = within(workspace()).getByRole("img", { name: "Elevation view" });
    const planBoxes = plan.querySelectorAll("rect");
    const elevationBoxes = elevation.querySelectorAll("rect");
    expect(planBoxes).toHaveLength(3); // container + two pieces
    expect(elevationBoxes).toHaveLength(3);
    expect(Number(planBoxes[2].getAttribute("x"))).toBeGreaterThan(Number(planBoxes[1].getAttribute("x")));
    expect(Number(planBoxes[2].getAttribute("width"))).toBeLessThan(Number(planBoxes[1].getAttribute("width")));
    expect(Number(planBoxes[2].getAttribute("height"))).toBeGreaterThan(Number(planBoxes[1].getAttribute("height")));
    expect(within(workspace()).getByText("A #2 — X 1000, Y 0, Z 0 mm; 800 × 1000 × 600 mm"))
      .toBeInTheDocument();
  });

  it("localizes workspace controls, states and diagnostics while keeping technical codes stable", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(invalid));
    renderWorkspace();
    const user = await addCargo();
    await user.click(within(workspace()).getByRole("button", { name: "Edit placement A #1" }));
    await user.click(within(workspace()).getByRole("button", { name: "Save placement A #1" }));
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    const panel = screen.getByRole("region", { name: "Área física" });
    await user.click(within(panel).getByRole("button", { name: "Validar posições" }));
    expect(await within(panel).findByText("Conflitos físicos encontrados.")).toBeInTheDocument();
    expect(within(panel).getByText("Peça sem posição.")).toBeInTheDocument();
    expect(within(panel).getByText(/piece_unplaced/)).toBeInTheDocument();
    expect(Object.keys(messages.en).sort()).toEqual(Object.keys(messages["pt-BR"]).sort());
  });

  it("ignores a stale response after a placement edit and after a newer validation", async () => {
    const pending: Array<(response: Response) => void> = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(
      () => new Promise<Response>((resolve) => pending.push(resolve)),
    );
    renderWorkspace();
    const user = await addCargo();
    for (const index of (["1", "2"] as const)) {
      await user.click(within(workspace()).getByRole("button", { name: `Edit placement A #${index}` }));
      if (index === "2") {
        await user.clear(within(workspace()).getByLabelText("X (mm) — A #2"));
        await user.type(within(workspace()).getByLabelText("X (mm) — A #2"), "1000");
      }
      await user.click(within(workspace()).getByRole("button", { name: `Save placement A #${index}` }));
    }
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    await user.click(within(workspace()).getByRole("button", { name: "Edit placement A #2" }));
    await user.click(within(workspace()).getByRole("button", { name: "Remove placement A #2" }));
    await user.click(within(workspace()).getByRole("button", { name: "Validate placements" }));
    pending[1](respond(invalid));
    expect(await within(workspace()).findByText("Physical conflicts found.")).toBeInTheDocument();
    pending[0](respond(valid));
    await waitFor(() => expect(within(workspace()).getByText("Piece has no placement.")).toBeInTheDocument());
    expect(within(workspace()).queryByText("Physical composition is valid.")).not.toBeInTheDocument();
  });
});
