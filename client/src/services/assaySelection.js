export function availableAssays(catalog, query = "", category = "") {
  const needle = query.trim().toLocaleLowerCase("es");
  return catalog.filter(
    (a) =>
      a.active &&
      (!category || a.category === category) &&
      [a.name, a.code, a.method].some((v) =>
        String(v || "")
          .toLocaleLowerCase("es")
          .includes(needle),
      ),
  );
}
// The catalog starts every assay with this placeholder; it is not a real method.
const PLACEHOLDER_METHOD = "por confirmar con laboratorio";
export const knownMethod = (method) => {
  const text = String(method || "").trim();
  return text.toLocaleLowerCase("es") === PLACEHOLDER_METHOD ? "" : text;
};
export const formatDepth = (value) =>
  value === "" || value == null
    ? ""
    : Number.isFinite(Number(value))
      ? Number(value).toFixed(2)
      : value;
export const formatMoney = (value) =>
  new Intl.NumberFormat("es-PE", { style: "currency", currency: "USD" }).format(
    Number(value),
  );
