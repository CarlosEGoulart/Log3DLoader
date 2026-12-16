import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { messages } from "../i18n/messages";
import { I18nProvider } from "../i18n/provider";

const VALIDATED_COMPOSITION = {
  container_template: {
    id: "CT-1",
    length_cm: "1200",
    width_cm: "240",
    height_cm: "260",
    max_payload_kg: "20000",
  },
  cargo_items: [
    {
      id: "ITEM-1",
      length_cm: "100",
      width_cm: "80",
      height_cm: "60",
      unit_weight_kg: "10",
      quantity: 4,
      allowed_orientations: [
        "standard_0",
        "standard_90",
        "turn_up_0",
        "turn_up_90",
        "turn_side_0",
        "turn_side_90",
      ],
      allow_items_above: false,
      allow_items_below: false,
      loading_order: 1,
      orientation_dimensions: [
        { orientation: "standard_0", x_mm: 1000, y_mm: 800, z_mm: 600 },
        { orientation: "standard_90", x_mm: 800, y_mm: 1000, z_mm: 600 },
        { orientation: "turn_up_0", x_mm: 1000, y_mm: 600, z_mm: 800 },
        { orientation: "turn_up_90", x_mm: 600, y_mm: 1000, z_mm: 800 },
        { orientation: "turn_side_0", x_mm: 800, y_mm: 600, z_mm: 1000 },
        { orientation: "turn_side_90", x_mm: 600, y_mm: 800, z_mm: 1000 },
      ],
    },
  ],
  totals: {
    cargo_type_count: 1,
    piece_count: 4,
    total_weight_kg: "40",
    total_volume_cm3: "1920000",
  },
};

const VALIDATED_CONTAINER = VALIDATED_COMPOSITION.container_template;

function renderApp() {
  return render(<I18nProvider><App /></I18nProvider>);
}

describe("initial load planner", () => {
  it("keeps the English and Portuguese dictionaries in parity", () => {
    expect(Object.keys(messages.en).sort()).toEqual(Object.keys(messages["pt-BR"]).sort());
    for (const locale of ["en", "pt-BR"] as const) {
      expect(Object.values(messages[locale]).every((text) => text.trim().length > 0)).toBe(true);
    }
  });

  it("switches the complete interface between English and Brazilian Portuguese", async () => {
    const user = userEvent.setup();
    renderApp();
    expect(screen.getByRole("heading", { name: "Load planner" })).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    expect(screen.getByRole("heading", { name: "Planejador de carga" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Adicionar item" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Validar composição" })).toBeInTheDocument();
  });

  it("keeps the selected locale in localStorage", async () => {
    const user = userEvent.setup();
    renderApp();
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    expect(window.localStorage.getItem("log3dloader.locale")).toBe("pt-BR");
    expect(document.documentElement.lang).toBe("pt-BR");
  });

  it("preserves the cargo draft and saved items when switching locales", async () => {
    const user = userEvent.setup();
    renderApp();
    await user.type(screen.getByLabelText("Item ID"), "ITEM-1");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.type(screen.getByLabelText("Item ID"), "DRAFT-2");
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    expect(screen.getByLabelText("ID do item")).toHaveValue("DRAFT-2");
    expect(screen.getByText("ITEM-1")).toBeInTheDocument();
  });

  it("shows an empty state before cargo is added", () => {
    renderApp();
    expect(screen.getByText("No cargo types yet. Add the first type and quantity.")).toBeInTheDocument();
  });

  it("adds, edits and removes a cargo type with quantity", async () => {
    const user = userEvent.setup();
    renderApp();
    await user.type(screen.getByLabelText("Item ID"), "ITEM-1");
    await user.clear(screen.getByLabelText("Quantity"));
    await user.type(screen.getByLabelText("Quantity"), "4");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    expect(screen.getByText("ITEM-1")).toBeInTheDocument();
    expect(screen.getByText("4 × (100 × 80 × 60 cm)")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Edit item ITEM-1" }));
    await user.clear(screen.getByLabelText("Quantity"));
    await user.type(screen.getByLabelText("Quantity"), "5");
    await user.click(screen.getByRole("button", { name: "Save item" }));
    expect(screen.getByText("5 × (100 × 80 × 60 cm)")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Remove item ITEM-1" }));
    expect(screen.getByText("No cargo types yet. Add the first type and quantity.")).toBeInTheDocument();
  });

  it("edits by stable identity even when the item ID changes", async () => {
    const user = userEvent.setup();
    renderApp();
    await user.type(screen.getByLabelText("Item ID"), "ITEM-1");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.click(screen.getByRole("button", { name: "Edit item ITEM-1" }));
    await user.clear(screen.getByLabelText("Item ID"));
    await user.type(screen.getByLabelText("Item ID"), "ITEM-2");
    await user.click(screen.getByRole("button", { name: "Save item" }));

    expect(screen.getByText("ITEM-2")).toBeInTheDocument();
    expect(screen.queryByText("ITEM-1")).not.toBeInTheDocument();
    expect(screen.getAllByRole("listitem")).toHaveLength(1);
  });

  it("validates the container against the API and displays the canonical result", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(VALIDATED_CONTAINER), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    renderApp();
    await user.click(screen.getByRole("button", { name: "Save container" }));

    expect(await screen.findByText("Container validated successfully.")).toBeInTheDocument();
    expect(document.querySelector(".canonical-value")?.textContent).toContain(
      "1200 × 240 × 260 cm · 20000 kg",
    );
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/container-templates/validate",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("announces container loading and canonicalizes decimal input from the API", async () => {
    const user = userEvent.setup();
    let resolveResponse!: (response: Response) => void;
    const fetchMock = vi.spyOn(globalThis, "fetch").mockReturnValue(
      new Promise<Response>((resolve) => { resolveResponse = resolve; }),
    );
    renderApp();
    const length = screen.getAllByLabelText("Length (cm)")[0];
    await user.clear(length);
    await user.type(length, "77.5");
    await user.click(screen.getByRole("button", { name: "Save container" }));
    expect(screen.getByRole("status")).toHaveTextContent("Validating container");
    expect(screen.getByRole("button", { name: "Validating container…" })).toBeDisabled();
    expect(JSON.parse(fetchMock.mock.calls[0][1]?.body as string).length_cm).toBe(77.5);
    resolveResponse(new Response(JSON.stringify({
      ...VALIDATED_CONTAINER,
      length_cm: "77.5",
      max_payload_kg: "0.125",
    }), { status: 200, headers: { "Content-Type": "application/json" } }));
    expect(await screen.findByText("Container validated successfully.")).toBeInTheDocument();
    expect(document.querySelector(".canonical-value")?.textContent).toContain("77.5");
  });

  it("localizes container errors and associates them only with the container field", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({
      error: "domain_validation_failed",
      details: [{ field: "length_cm", code: "must_be_whole_unit", reason: "must represent whole millimeters", value: "0.001" }],
    }), { status: 422, headers: { "Content-Type": "application/json" } }));
    renderApp();
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    await user.click(screen.getByRole("button", { name: "Salvar container" }));
    const containerPanel = screen.getByRole("region", { name: "Container" });
    expect(await within(containerPanel).findByRole("alert")).toHaveTextContent(/milímetro ou grama inteiro/i);
    expect(screen.getAllByLabelText("Comprimento (cm)")[0]).toHaveAttribute("aria-invalid", "true");
    const summaryAlert = screen.getByText(/não foi possível validar o container/i)
      .closest(".api-status__error");
    expect(summaryAlert).toHaveTextContent("must_be_whole_unit");
    expect(summaryAlert).toHaveTextContent("0.001");
  });

  it("does not assign cargo errors to container fields with the same name", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({
      error: "domain_validation_failed",
      details: [{ field: "cargo_items.0.length_cm", code: "must_be_whole_unit", reason: "must represent whole millimeters", value: "0.001" }],
    }), { status: 422, headers: { "Content-Type": "application/json" } }));
    renderApp();
    await user.click(screen.getByRole("button", { name: "Validate composition" }));
    expect(await screen.findByText("cargo_items.0.length_cm")).toBeInTheDocument();
    expect(screen.getAllByLabelText("Length (cm)")[0]).toHaveAttribute("aria-invalid", "false");
    expect(screen.getAllByLabelText("Length (cm)")[1]).toHaveAttribute("aria-invalid", "true");
  });

  it("associates nested container errors with the container field only", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({
      error: "domain_validation_failed",
      details: [{
        field: "container_template.length_cm",
        code: "must_be_whole_unit",
        reason: "must represent whole millimeters",
        value: "0.001",
      }],
    }), { status: 422, headers: { "Content-Type": "application/json" } }));
    renderApp();
    await user.click(screen.getByRole("button", { name: "Validate composition" }));
    expect(await screen.findByText("container_template.length_cm")).toBeInTheDocument();
    expect(screen.getAllByLabelText("Length (cm)")[0]).toHaveAttribute("aria-invalid", "true");
    expect(screen.getAllByLabelText("Length (cm)")[1]).toHaveAttribute("aria-invalid", "false");
  });

  it("validates against the API and displays totals and orientation dimensions", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(VALIDATED_COMPOSITION), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    renderApp();
    await user.type(screen.getByLabelText("Item ID"), "ITEM-1");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.click(screen.getByRole("button", { name: "Validate composition" }));

    await waitFor(() => expect(screen.getByText("Composition validated successfully.")).toBeInTheDocument());
    expect(screen.getByText("4")).toBeInTheDocument();
    expect(screen.getByText("40")).toBeInTheDocument();
    expect(screen.getByText("1920000")).toBeInTheDocument();
    expect(screen.getByRole("rowheader", { name: "standard_0" })).toBeInTheDocument();
    expect(screen.getAllByRole("rowheader").map((row) => row.textContent)).toEqual(
      VALIDATED_COMPOSITION.cargo_items[0].allowed_orientations,
    );
    expect(screen.getByRole("columnheader", { name: "X (mm)" })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Y (mm)" })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Z (mm)" })).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/compositions/validate",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("labels every primary editor control accessibly", () => {
    renderApp();
    expect(screen.getByLabelText("Container ID")).toBeInTheDocument();
    expect(screen.getAllByLabelText("Length (cm)")).toHaveLength(2);
    expect(screen.getAllByLabelText("Width (cm)")).toHaveLength(2);
    expect(screen.getAllByLabelText("Height (cm)")).toHaveLength(2);
    expect(screen.getByLabelText("Maximum payload (kg)")).toBeInTheDocument();
    expect(screen.getByLabelText("Item ID")).toBeInTheDocument();
    expect(screen.getByLabelText("Quantity")).toBeInTheDocument();
    expect(screen.getByRole("group", { name: "Allowed orientations" })).toHaveAttribute(
      "aria-required",
      "true",
    );
    expect(screen.getByRole("group", { name: "Allowed orientations" })).toHaveAttribute(
      "aria-describedby",
      "orientation-help",
    );
    expect(screen.getByText("Select at least one orientation for this cargo type.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Validate composition" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Add item" })).toBeEnabled();
  });

  it("adds a cargo type through the keyboard", async () => {
    const user = userEvent.setup();
    renderApp();
    const itemId = screen.getByLabelText("Item ID");
    itemId.focus();
    await user.keyboard("ITEM-KEYBOARD");
    await user.tab();
    await user.tab();
    await user.tab();
    await user.tab();
    await user.tab();
    await user.keyboard("7");
    await user.keyboard("{Enter}");
    expect(screen.getByText("7 × (100 × 80 × 60 cm)")).toBeInTheDocument();
  });

  it("lets the API reject an empty orientation set instead of duplicating its invariant", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({
      error: "request_validation_failed",
      details: [{ field: "cargo_items.0.allowed_orientations", code: "too_short", reason: "List should have at least 1 item", value: [] }],
    }), { status: 422, headers: { "Content-Type": "application/json" } }));
    renderApp();
    const orientationGroup = screen.getByRole("group", { name: "Allowed orientations" });
    for (const orientation of [
      "standard_0",
      "standard_90",
      "turn_up_0",
      "turn_up_90",
      "turn_side_0",
      "turn_side_90",
    ]) {
      await user.click(screen.getByRole("checkbox", { name: orientation }));
    }
    await user.type(screen.getByLabelText("Item ID"), "ITEM-1");
    expect(screen.getByRole("button", { name: "Add item" })).toBeEnabled();
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.click(screen.getByRole("button", { name: "Validate composition" }));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(await screen.findByText("cargo_items.0.allowed_orientations")).toBeInTheDocument();
    expect(orientationGroup).toHaveAttribute("aria-describedby");
  });

  it("localizes operational states", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(VALIDATED_COMPOSITION), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    renderApp();
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    await user.click(screen.getByRole("button", { name: "Validar composição" }));
    expect(await screen.findByText("Composição validada com sucesso.")).toBeInTheDocument();
  });

  it("presents loading and success states around API validation", async () => {
    const user = userEvent.setup();
    let resolveResponse: ((response: Response) => void) | undefined;
    vi.spyOn(globalThis, "fetch").mockReturnValue(
      new Promise<Response>((resolve) => {
        resolveResponse = resolve;
      }),
    );
    renderApp();
    await user.click(screen.getByRole("button", { name: "Validate composition" }));
    expect(screen.getByRole("status")).toHaveTextContent("Validating composition…");
    resolveResponse?.(
      new Response(JSON.stringify(VALIDATED_COMPOSITION), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    expect(await screen.findByText("Composition validated successfully.")).toBeInTheDocument();
  });

  it("discards a validation response invalidated by a newer edit", async () => {
    const user = userEvent.setup();
    let resolveResponse: ((response: Response) => void) | undefined;
    vi.spyOn(globalThis, "fetch").mockReturnValue(
      new Promise<Response>((resolve) => {
        resolveResponse = resolve;
      }),
    );
    renderApp();
    await user.click(screen.getByRole("button", { name: "Validate composition" }));
    await user.type(screen.getByLabelText("Item ID"), "ITEM-1");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    resolveResponse?.(
      new Response(JSON.stringify(VALIDATED_COMPOSITION), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    await waitFor(() => expect(screen.queryByRole("status")).not.toBeInTheDocument());
    expect(screen.queryByText("Composition validated successfully.")).not.toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Composition summary" })).not.toBeInTheDocument();
  });

  it("discards a container response when its draft changes during validation", async () => {
    const user = userEvent.setup();
    let resolveResponse!: (response: Response) => void;
    vi.spyOn(globalThis, "fetch").mockReturnValue(
      new Promise<Response>((resolve) => { resolveResponse = resolve; }),
    );
    renderApp();
    await user.click(screen.getByRole("button", { name: "Save container" }));
    const length = screen.getAllByLabelText("Length (cm)")[0];
    await user.clear(length);
    await user.type(length, "180");
    resolveResponse(new Response(JSON.stringify(VALIDATED_CONTAINER), {
      status: 200, headers: { "Content-Type": "application/json" },
    }));
    await waitFor(() => expect(screen.queryByText("Validating container…")).not.toBeInTheDocument());
    expect(screen.queryByText("Container validated successfully.")).not.toBeInTheDocument();
    expect(document.querySelector(".canonical-value")).not.toBeInTheDocument();
    expect(length).toHaveValue(180);
  });

  it("does not leave container loading stuck when composition validation supersedes it", async () => {
    const user = userEvent.setup();
    let resolveContainer!: (response: Response) => void;
    vi.spyOn(globalThis, "fetch")
      .mockImplementationOnce(() => new Promise<Response>((resolve) => { resolveContainer = resolve; }))
      .mockResolvedValueOnce(new Response(JSON.stringify(VALIDATED_COMPOSITION), {
        status: 200, headers: { "Content-Type": "application/json" },
      }));
    renderApp();
    await user.click(screen.getByRole("button", { name: "Save container" }));
    await user.click(screen.getByRole("button", { name: "Validate composition" }));
    resolveContainer(new Response(JSON.stringify(VALIDATED_CONTAINER), {
      status: 200, headers: { "Content-Type": "application/json" },
    }));
    expect(await screen.findByText("Composition validated successfully.")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Save container" })).toBeEnabled(),
    );
  });

  it("presents a structured API error with localized guidance", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          error: "request_validation_failed",
          details: [
            {
              field: "cargo_items.0.quantity",
              code: "greater_than_equal",
              reason: "Input should be greater than or equal to 1",
              value: 0,
            },
          ],
        }),
        { status: 422, headers: { "Content-Type": "application/json" } },
      ),
    );
    renderApp();
    await user.click(screen.getByRole("button", { name: "Validate composition" }));
    expect(await screen.findByText("cargo_items.0.quantity")).toBeInTheDocument();
    expect(document.querySelector(".field-error")?.textContent).toContain(
      "quantity: Invalid value.",
    );
    expect(screen.getByText("(0)")).toBeInTheDocument();
  });
});
