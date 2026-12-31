import { describe, expect, it } from "vitest";
import { generatePassword, passwordRules, validPassword } from "./passwords";

describe("contraseñas", () => {
  it("genera contraseñas distintas que cumplen todas las reglas", () => {
    const made = Array.from({ length: 200 }, generatePassword);
    expect(new Set(made).size).toBe(200);
    expect(made.every(validPassword)).toBe(true);
    expect(made.every((p) => /^(\w{5}-){3}\w{5}$/.test(p))).toBe(true);
  });
  it("indica cada requisito pendiente", () => {
    const failing = (v) =>
      passwordRules.filter(([, test]) => !test(v)).map(([label]) => label);
    expect(failing("corta")).toHaveLength(3);
    expect(failing("sin-mayusculas-2026")).toEqual(["Una letra mayúscula"]);
    expect(failing("Ñandú-ficticio-2026")).toEqual([]);
    expect(validPassword("Aa1".repeat(43))).toBe(false);
  });
});
