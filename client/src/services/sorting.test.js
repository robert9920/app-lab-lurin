import { describe, expect, it } from "vitest";
import { nextSort, rankIn, sortRows } from "./sorting";

const columns = {
  name: { value: (r) => r.name },
  amount: { value: (r) => r.amount, type: "number" },
  day: { value: (r) => r.day, type: "date" },
  state: { value: (r) => rankIn(["DRAFT", "CREATED", "CLOSED"])(r.state) },
};

describe("ordenamiento de tablas", () => {
  it("alterna ascendente, descendente y orden original", () => {
    let sort = { key: "", dir: "asc" };
    sort = nextSort(sort, "name");
    expect(sort).toEqual({ key: "name", dir: "asc" });
    sort = nextSort(sort, "name");
    expect(sort).toEqual({ key: "name", dir: "desc" });
    expect(nextSort(sort, "name")).toEqual({ key: "", dir: "asc" });
    expect(nextSort(sort, "day")).toEqual({ key: "day", dir: "asc" });
  });

  it("ordena texto en español sin distinguir tildes ni mayúsculas", () => {
    const rows = [{ name: "Ñandú" }, { name: "árbol" }, { name: "Zeta" }];
    expect(
      sortRows(rows, { key: "name", dir: "asc" }, columns).map((r) => r.name),
    ).toEqual(["árbol", "Ñandú", "Zeta"]);
    const codes = [{ name: "M-10" }, { name: "M-2" }];
    expect(
      sortRows(codes, { key: "name", dir: "asc" }, columns).map((r) => r.name),
    ).toEqual(["M-2", "M-10"]);
  });

  it("ordena números decimales y fechas en ambos sentidos", () => {
    const rows = [
      { amount: "10.50", day: "2026-03-01" },
      { amount: "9.99", day: "2026-01-15T10:00:00Z" },
      { amount: "100", day: "2026-02-01" },
    ];
    expect(
      sortRows(rows, { key: "amount", dir: "asc" }, columns).map(
        (r) => r.amount,
      ),
    ).toEqual(["9.99", "10.50", "100"]);
    expect(
      sortRows(rows, { key: "day", dir: "desc" }, columns).map((r) => r.day),
    ).toEqual(["2026-03-01", "2026-02-01", "2026-01-15T10:00:00Z"]);
  });

  it("deja los vacíos al final y conserva el orden en empates", () => {
    const rows = [
      { id: 1, amount: null },
      { id: 2, amount: 5 },
      { id: 3, amount: 5 },
      { id: 4, amount: "" },
      { id: 5, amount: 1 },
    ];
    for (const dir of ["asc", "desc"])
      expect(
        sortRows(rows, { key: "amount", dir }, columns)
          .slice(-2)
          .map((r) => r.id),
      ).toEqual([1, 4]);
    expect(
      sortRows(rows, { key: "amount", dir: "desc" }, columns).map((r) => r.id),
    ).toEqual([2, 3, 5, 1, 4]);
  });

  it("ordena estados por su posición y no modifica el arreglo original", () => {
    const rows = [{ state: "CLOSED" }, { state: "DRAFT" }, { state: "OTHER" }];
    expect(
      sortRows(rows, { key: "state", dir: "asc" }, columns).map((r) => r.state),
    ).toEqual(["DRAFT", "CLOSED", "OTHER"]);
    expect(rows[0].state).toBe("CLOSED");
    expect(sortRows(rows, { key: "", dir: "asc" }, columns)).toBe(rows);
  });
});
