import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { messages } from "../i18n/messages";
import { I18nProvider } from "../i18n/provider";

const XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
const XLSX_BYTES = new Uint8Array([0x50, 0x4b, 0x03, 0x04, 0x07]);

function workbookResponse(): Response {
  return new Response(XLSX_BYTES, {
    status: 200,
    headers: {
      "Content-Type": XLSX_TYPE,
      "Content-Disposition": 'attachment; filename="load-plan.xlsx"',
    },
  });
}

function renderPlanner() {
  render(<I18nProvider><App /></I18nProvider>);
}

describe("load-plan export (SPEC 007) — RED", () => {
  const objectUrl = vi.fn(() => "blob:load-plan");
  const revokeUrl = vi.fn();

  beforeEach(() => {
    vi.stubGlobal("URL", class extends URL {
      static createObjectURL = objectUrl;
      static revokeObjectURL = revokeUrl;
    });
    objectUrl.mockClear();
    revokeUrl.mockClear();
  });

  afterEach(() => vi.unstubAllGlobals());

  it("exports the current manual draft, without solver positions, as an API workbook download", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(workbookResponse());
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    renderPlanner();
    await user.type(screen.getByLabelText("Item ID"), "BOX-1");
    await user.clear(screen.getByLabelText("Quantity"));
    await user.type(screen.getByLabelText("Quantity"), "3");
    await user.click(screen.getByRole("button", { name: "Add item" }));
    await user.click(screen.getByRole("button", { name: "Export xlsx" }));

    await waitFor(() => expect(click).toHaveBeenCalledTimes(1));
    const calls = fetchMock.mock.calls.filter(([url]) => url === "/api/v1/compositions/export");
    expect(calls).toHaveLength(1);
    expect(calls[0][1]).toMatchObject({
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });
    const sent = JSON.parse(calls[0][1]?.body as string);
    expect(sent.container_template.id).toBe("CT-1");
    expect(sent.cargo_items).toMatchObject([{ id: "BOX-1", quantity: 3 }]);
    expect(sent.placements).toBeUndefined();
    expect(sent.containers).toBeUndefined();
    expect(objectUrl).toHaveBeenCalledWith(expect.any(Blob));
    expect((objectUrl.mock.calls[0] as unknown[])[0]).toMatchObject({
      size: XLSX_BYTES.length,
      type: XLSX_TYPE,
    });
    expect((click.mock.instances[0] as HTMLAnchorElement).download).toBe("load-plan.xlsx");
    expect((click.mock.instances[0] as HTMLAnchorElement).href).toBe("blob:load-plan");
    expect(revokeUrl).toHaveBeenCalledWith("blob:load-plan");
    expect(screen.getByRole("status")).toHaveTextContent("load-plan.xlsx");
  });

  it("allows an empty composition and announces loading until a real workbook is received", async () => {
    const user = userEvent.setup();
    let finish!: (response: Response) => void;
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(
      () => new Promise<Response>((resolve) => { finish = resolve; }),
    );
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    renderPlanner();
    const exportButton = screen.getByRole("button", { name: "Export xlsx" });
    await user.click(exportButton);
    expect(screen.getByRole("status")).toHaveTextContent("Exporting xlsx…");
    expect(exportButton).toBeDisabled();
    expect(objectUrl).not.toHaveBeenCalled();
    expect(JSON.parse(fetchMock.mock.calls[0][1]?.body as string).cargo_items).toEqual([]);
    await act(async () => { finish(workbookResponse()); });
    expect(await screen.findByRole("status")).toHaveTextContent("load-plan.xlsx");
    expect(screen.getByRole("button", { name: "Export xlsx" })).toBeEnabled();
  });

  it("shows structured 422 errors and never downloads or announces success", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({
      error: "domain_validation_failed",
      details: [{
        field: "cargo_items.0.length_cm", code: "must_be_whole_unit",
        reason: "must represent whole millimeters", value: "0.001",
      }],
    }), { status: 422, headers: { "Content-Type": "application/json" } }));
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    renderPlanner();
    await user.click(screen.getByRole("button", { name: "Export xlsx" }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Could not export xlsx.");
    expect(alert).toHaveTextContent("cargo_items.0.length_cm");
    expect(alert).toHaveTextContent("must_be_whole_unit");
    expect(objectUrl).not.toHaveBeenCalled();
    expect(click).not.toHaveBeenCalled();
    expect(screen.queryByText("load-plan.xlsx downloaded.")).not.toBeInTheDocument();
  });

  it("reports a network failure in pt-BR without creating an empty download", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("offline"));
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    renderPlanner();
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    await user.click(screen.getByRole("button", { name: "Exportar xlsx" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Não foi possível exportar xlsx.");
    expect(objectUrl).not.toHaveBeenCalled();
    expect(click).not.toHaveBeenCalled();
  });

  it("keeps the export action and feedback bilingual without changing the workbook filename", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValue(workbookResponse());
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    renderPlanner();
    await user.selectOptions(screen.getByLabelText("Language"), "pt-BR");
    await user.click(screen.getByRole("button", { name: "Exportar xlsx" }));
    expect(await screen.findByRole("status")).toHaveTextContent("load-plan.xlsx");
    expect((click.mock.instances[0] as HTMLAnchorElement).download).toBe("load-plan.xlsx");
    expect(Object.keys(messages.en).sort()).toEqual(Object.keys(messages["pt-BR"]).sort());
  });

  it("supports keyboard export at 375px and ignores a response after the draft changes", async () => {
    const previousWidth = window.innerWidth;
    Object.defineProperty(window, "innerWidth", { configurable: true, value: 375 });
    try {
      const user = userEvent.setup();
      let finish!: (response: Response) => void;
      vi.spyOn(globalThis, "fetch").mockImplementation(
        () => new Promise<Response>((resolve) => { finish = resolve; }),
      );
      const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
      renderPlanner();
      const exportButton = screen.getByRole("button", { name: "Export xlsx" });
      expect(exportButton).toBeVisible();
      exportButton.focus();
      await user.keyboard("{Enter}");
      expect(exportButton).toBeDisabled();
      await user.type(screen.getByLabelText("Item ID"), "NEW");
      await user.click(screen.getByRole("button", { name: "Add item" }));
      await act(async () => { finish(workbookResponse()); });
      expect(click).not.toHaveBeenCalled();
      expect(objectUrl).not.toHaveBeenCalled();
      expect(screen.queryByText("load-plan.xlsx downloaded.")).not.toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Export xlsx" })).toBeEnabled();
    } finally {
      Object.defineProperty(window, "innerWidth", { configurable: true, value: previousWidth });
    }
  });
});
