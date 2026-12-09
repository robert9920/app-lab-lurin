const collator = new Intl.Collator("es", {
  sensitivity: "base",
  numeric: true,
});

const empty = (value) =>
  value === null ||
  value === undefined ||
  value === "" ||
  (typeof value === "number" && Number.isNaN(value));

function compare(a, b, type) {
  if (type === "number") return Number(a) - Number(b);
  if (type === "date") return Date.parse(a) - Date.parse(b);
  return collator.compare(String(a), String(b));
}

// Click cycle: ascending → descending → default order of the table.
export function nextSort(sort, key) {
  if (sort.key !== key) return { key, dir: "asc" };
  return sort.dir === "asc" ? { key, dir: "desc" } : { key: "", dir: "asc" };
}

// Position in a fixed list (status order); unknown values sort last.
export const rankIn = (list) => (value) => {
  const index = list.indexOf(value);
  return index < 0 ? null : index;
};

// columns: { key: { value: (row) => any, type: "text" | "number" | "date" } }.
// Empty values stay last in both directions; ties keep the original order.
export function sortRows(rows, sort, columns) {
  const column = sort?.key ? columns[sort.key] : null;
  if (!column) return rows;
  const factor = sort.dir === "desc" ? -1 : 1;
  return rows
    .map((row, index) => ({ row, index, value: column.value(row) }))
    .sort((a, b) => {
      const missingA = empty(a.value),
        missingB = empty(b.value);
      if (missingA || missingB)
        return missingA === missingB ? a.index - b.index : missingA ? 1 : -1;
      return (
        factor * compare(a.value, b.value, column.type || "text") ||
        a.index - b.index
      );
    })
    .map((item) => item.row);
}
