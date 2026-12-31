const dollars = new Intl.NumberFormat("es-PE", {
  style: "currency",
  currency: "USD",
  currencyDisplay: "code",
});
export const money = (amount) => dollars.format(Number(amount));

// ISO day in Lima, comparable with the dates stored in a quote.
export const limaToday = (now = new Date()) =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "America/Lima" }).format(now);

// Assays the client already accepted cannot be taken out of a later revision.
export function groupSelection(group, current, checked) {
  return group.tasks
    .filter((t) =>
      checked ? true : t.client_approved && current.includes(t.id),
    )
    .map((t) => t.id);
}
export const acceptedIn = (group, taskIds) =>
  !!group?.tasks.some((t) => t.client_approved && taskIds.includes(t.id));
