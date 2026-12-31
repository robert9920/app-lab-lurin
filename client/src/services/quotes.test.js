import { describe, expect, it } from "vitest";
import { acceptedIn, groupSelection, limaToday } from "./quotes";

describe("cotizaciones", () => {
  const group = {
    tasks: [
      { id: "a", client_approved: true },
      { id: "b", client_approved: false },
    ],
  };
  it("mantiene los ensayos aceptados al quitar la selección", () => {
    expect(groupSelection(group, ["a", "b"], false)).toEqual(["a"]);
    expect(groupSelection(group, ["a"], true)).toEqual(["a", "b"]);
    expect(acceptedIn(group, ["b"])).toBe(false);
    expect(acceptedIn(group, ["a", "b"])).toBe(true);
    expect(acceptedIn(undefined, [])).toBe(false);
  });
  it("usa el día de Lima para la vigencia", () => {
    expect(limaToday(new Date("2027-01-01T04:59:00Z"))).toBe("2026-12-31");
  });
});
