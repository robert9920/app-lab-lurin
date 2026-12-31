import { afterEach, beforeEach, expect, it, vi } from "vitest";
import {
  currentSuccess,
  dismissSuccess,
  notifySuccess,
  savedRequestMessage,
} from "./notices";

beforeEach(() => vi.useFakeTimers());
afterEach(() => {
  dismissSuccess();
  vi.useRealTimers();
});

it("keeps one confirmation for three seconds and restarts it with a new one", () => {
  notifySuccess("Primera");
  vi.advanceTimersByTime(3000);
  expect(currentSuccess().message).toBe("Primera");
  const { id } = currentSuccess();
  notifySuccess("Primera");
  expect(currentSuccess().id).not.toBe(id);
  vi.advanceTimersByTime(3000);
  expect(currentSuccess()).not.toBeNull();
  vi.advanceTimersByTime(500);
  expect(currentSuccess()).toBeNull();
});

it("names what happened to the request", () => {
  const text = (status, submit, isNew = false) =>
    savedRequestMessage("SOL-26-00000001", { status, submit, isNew });
  expect(text("DRAFT", false, true)).toBe("Borrador SOL-26-00000001 guardado.");
  expect(text("DRAFT", true, true)).toContain("creada y enviada");
  expect(text("DRAFT", true)).toBe(
    "Solicitud SOL-26-00000001 enviada al laboratorio.",
  );
  expect(text("OBSERVED", true)).toContain("actualizada y enviada");
  expect(text("APPROVED", true)).toBe("Solicitud SOL-26-00000001 actualizada.");
});
