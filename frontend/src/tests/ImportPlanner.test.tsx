import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { messages } from "../i18n/messages";
import { I18nProvider } from "../i18n/provider";

const ENDPOINT = "/api/v1/compositions/import/preview";
const XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
const PREVIEW = {
  container_template: {
    id: "IMPORTED-CT", length_cm: "77.5", width_cm: "80",
    height_cm: "60", max_payload_kg: "10",
  },
  cargo_items: [{
    id: "IMPORTED-1", length_cm: "12.5", width_cm: "8",
    height_cm: "3", unit_weight_kg: "0.25", quantity: 3,
    loading_order: 4, allowed_orientations: ["standard_0", "turn_side_90"],
    allow_items_above: true, allow_items_below: false,
    orientation_dimensions: [
      { orientation: "standard_0", x_mm: 125, y_mm: 80, z_mm: 30 },
      { orientation: "turn_side_90", x_mm: 30, y_mm: 80, z_mm: 125 },
    ],
  }],
  totals: {
    cargo_type_count: 1, piece_count: 3,
    total_weight_kg: "0.75", total_volume_cm3: "900",
  },
};

function response(payload = PREVIEW): Response {
  return new Response(JSON.stringify(payload), {
    status: 200, headers: { "Content-Type": "application/json" },
  });
}

function deferred() {
  let resolve!: (value: Response) => void;
  const promise = new Promise<Response>((done) => { resolve = done; });
  return { promise, resolve };
}

function renderPlanner() {
  render(<I18nProvider><App /></I18nProvider>);
}

function workbook(name = "load-plan.xlsx") {
  return new File([new Uint8Array([0x50, 0x4b, 0x03, 0x04])], name, { type: XLSX_TYPE });
}

function importPanel() {
  return screen.getByRole("region", { name: "Import load plan" });
}

describe("load-plan import (SPEC 008) — RED", () => {
  it("starts empty with an accessible XLSX selector and no applicable preview", () => {
    renderPlanner();
    expect(within(importPanel()).getByLabelText("Choose load-plan.xlsx")).toHaveAttribute("type", "file");
    expect(within(importPanel()).getByText("Select a workbook to preview its container and cargo.")).toBeInTheDocument();
    expect(within(importPanel()).queryByRole("button", { name: "Apply preview" })).not.toBeInTheDocument();
  });

  it("uploads a selected file as multipart and keeps the draft unchanged while loading", async () => {
    const user = userEvent.setup();
    const pending = deferred();
    const fetchMock = vi.spyOn(globalThis, "fetch").mockReturnValue(pending.promise);
    renderPlanner();
    await user.type(screen.getByLabelText("Item ID"), "CURRENT");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.upload(within(importPanel()).getByLabelText("Choose load-plan.xlsx"), workbook());
    expect(fetchMock).toHaveBeenCalledWith(
      ENDPOINT,
      expect.objectContaining({ method: "POST", body: expect.any(FormData), signal: expect.any(AbortSignal) }),
    );
    const options = fetchMock.mock.calls[0][1] as RequestInit;
    expect(options.headers).toBeUndefined(); // browser sets the multipart boundary
    expect((options.body as FormData).get("file")).toMatchObject({
      name: "load-plan.xlsx", size: 4, type: XLSX_TYPE,
    });
    expect(within(importPanel()).getByRole("status")).toHaveTextContent("Reading load plan…");
    expect(screen.getByText("CURRENT")).toBeInTheDocument();
    expect(screen.getByLabelText("Container ID")).toHaveValue("CT-1");
    expect(within(importPanel()).queryByRole("button", { name: "Apply preview" })).not.toBeInTheDocument();
    await act(async () => { pending.resolve(response()); });
  });

  it("previews container and cargo without mutation, then applies both atomically", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(response());
    renderPlanner();
    await user.type(screen.getByLabelText("Item ID"), "CURRENT");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.upload(within(importPanel()).getByLabelText("Choose load-plan.xlsx"), workbook());
    const panel = importPanel();
    expect(await within(panel).findByText("IMPORTED-CT")).toBeInTheDocument();
    expect(within(panel).getByText("IMPORTED-1")).toBeInTheDocument();
    expect(within(panel).getByText(/3 pieces/)).toBeInTheDocument();
    expect(screen.getByLabelText("Container ID")).toHaveValue("CT-1");
    expect(screen.getByText("CURRENT")).toBeInTheDocument();
    const apply = within(panel).getByRole("button", { name: "Apply preview" });
    expect(apply).toBeEnabled();
    await user.click(apply);
    expect(screen.getByLabelText("Container ID")).toHaveValue("IMPORTED-CT");
    expect(screen.getAllByLabelText("Length (cm)")[0]).toHaveValue(77.5);
    expect(screen.queryByText("CURRENT")).not.toBeInTheDocument();
    expect(screen.getByText("IMPORTED-1")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Edit item IMPORTED-1" }));
    expect(screen.getByLabelText("Quantity")).toHaveValue(3);
    expect(screen.getByRole("checkbox", { name: "turn_side_90" })).toBeChecked();
    expect(within(panel).queryByRole("button", { name: "Apply preview" })).not.toBeInTheDocument();
    expect(within(panel).getByRole("status")).toHaveTextContent("Load plan applied.");
  });

  it("offers an empty composition as a valid preview and applies zero cargo items", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(response({
      ...PREVIEW, cargo_items: [],
      totals: { cargo_type_count: 0, piece_count: 0, total_weight_kg: "0", total_volume_cm3: "0" },
    }));
    renderPlanner();
    await user.type(screen.getByLabelText("Item ID"), "CURRENT");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.upload(within(importPanel()).getByLabelText("Choose load-plan.xlsx"), workbook());
    expect(await within(importPanel()).findByText("No cargo in workbook.")).toBeInTheDocument();
    expect(screen.getByText("CURRENT")).toBeInTheDocument();
    await user.click(within(importPanel()).getByRole("button", { name: "Apply preview" }));
    expect(screen.getByLabelText("Container ID")).toHaveValue("IMPORTED-CT");
    expect(screen.queryByText("CURRENT")).not.toBeInTheDocument();
    expect(screen.getByText("No cargo types yet. Add the first type and quantity.")).toBeInTheDocument();
  });

  it("shows structured sheet/cell errors in pt-BR, never applying an invalid file", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({
      error: "load_plan_import_failed",
      details: [
        { sheet: "Cargo", cell: "C3", code: "invalid_cell", reason: "expected an integer" },
        { sheet: "Cargo", cell: "L3", code: "invalid_cell", reason: "unknown orientation" },
      ],
    }), { status: 422, headers: { "Content-Type": "application/json" } }));
    renderPlanner();
    await user.type(screen.getByLabelText("Item ID"), "CURRENT");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    await user.upload(screen.getByLabelText("Selecionar load-plan.xlsx"), workbook());
    const panel = screen.getByRole("region", { name: "Importar plano de carga" });
    expect(await within(panel).findByRole("alert")).toHaveTextContent("Não foi possível importar o plano.");
    expect(within(panel).getByRole("alert")).toHaveTextContent("Cargo!C3");
    expect(within(panel).getByRole("alert")).toHaveTextContent("Cargo!L3");
    expect(within(panel).getByRole("alert")).toHaveTextContent("invalid_cell");
    expect(within(panel).queryByRole("button", { name: "Aplicar prévia" })).not.toBeInTheDocument();
    expect(screen.getByText("CURRENT")).toBeInTheDocument();
    expect(screen.getByLabelText("ID do container")).toHaveValue("CT-1");
    expect(Object.keys(messages.en).sort()).toEqual(Object.keys(messages["pt-BR"]).sort());
  });

  it("reports the upload size limit separately and preserves the current draft", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({
      error: "load_plan_import_failed",
      details: [{ sheet: null, cell: null, code: "file_too_large", reason: "workbook exceeds 5 MiB" }],
    }), { status: 413, headers: { "Content-Type": "application/json" } }));
    renderPlanner();
    await user.type(screen.getByLabelText("Item ID"), "CURRENT");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.upload(within(importPanel()).getByLabelText("Choose load-plan.xlsx"), workbook());
    expect(await within(importPanel()).findByRole("alert")).toHaveTextContent("file_too_large");
    expect(within(importPanel()).getByRole("alert")).toHaveTextContent("5 MiB");
    expect(within(importPanel()).queryByRole("button", { name: "Apply preview" })).not.toBeInTheDocument();
    expect(screen.getByText("CURRENT")).toBeInTheDocument();
  });

  it("drops a late response after an editor change", async () => {
    const user = userEvent.setup();
    const pending = deferred();
    vi.spyOn(globalThis, "fetch").mockReturnValue(pending.promise);
    renderPlanner();
    await user.upload(within(importPanel()).getByLabelText("Choose load-plan.xlsx"), workbook());
    await user.type(screen.getByLabelText("Item ID"), "NEW");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await act(async () => { pending.resolve(response()); });
    expect(within(importPanel()).queryByText("IMPORTED-CT")).not.toBeInTheDocument();
    expect(within(importPanel()).queryByRole("button", { name: "Apply preview" })).not.toBeInTheDocument();
    expect(screen.getByText("NEW")).toBeInTheDocument();
  });

  it("clears an already displayed preview when the draft changes", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(response());
    renderPlanner();
    await user.upload(within(importPanel()).getByLabelText("Choose load-plan.xlsx"), workbook());
    expect(await within(importPanel()).findByText("IMPORTED-CT")).toBeInTheDocument();
    await user.type(screen.getByLabelText("Item ID"), "NEW");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    expect(within(importPanel()).queryByRole("button", { name: "Apply preview" })).not.toBeInTheDocument();
    expect(screen.getByLabelText("Container ID")).toHaveValue("CT-1");
  });

  it("invalidates the first upload on file replacement and cancels a pending preview", async () => {
    const user = userEvent.setup();
    const first = deferred();
    const second = deferred();
    const fetchMock = vi.spyOn(globalThis, "fetch")
      .mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
    renderPlanner();
    const input = within(importPanel()).getByLabelText("Choose load-plan.xlsx");
    await user.upload(input, workbook("first.xlsx"));
    await user.upload(input, workbook("second.xlsx"));
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect((fetchMock.mock.calls[0][1] as RequestInit).signal?.aborted).toBe(true);
    await act(async () => { first.resolve(response()); });
    expect(within(importPanel()).queryByText("IMPORTED-CT")).not.toBeInTheDocument();
    await user.click(within(importPanel()).getByRole("button", { name: "Cancel preview" }));
    await act(async () => { second.resolve(response()); });
    expect(within(importPanel()).queryByRole("button", { name: "Apply preview" })).not.toBeInTheDocument();
    expect(screen.getByLabelText("Container ID")).toHaveValue("CT-1");
  });

  it("supports keyboard selection and application in pt-BR at mobile width", async () => {
    const previousWidth = window.innerWidth;
    Object.defineProperty(window, "innerWidth", { configurable: true, value: 375 });
    try {
      const user = userEvent.setup();
      vi.spyOn(globalThis, "fetch").mockResolvedValue(response());
      renderPlanner();
      await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
      const input = screen.getByLabelText("Selecionar load-plan.xlsx");
      expect(input).toBeVisible();
      input.focus();
      await user.upload(input, workbook());
      const apply = await screen.findByRole("button", { name: "Aplicar prévia" });
      apply.focus();
      await user.keyboard("{Enter}");
      await waitFor(() =>
        expect(screen.getByLabelText("ID do container")).toHaveValue("IMPORTED-CT"),
      );
    } finally {
      Object.defineProperty(window, "innerWidth", { configurable: true, value: previousWidth });
    }
  });
});
