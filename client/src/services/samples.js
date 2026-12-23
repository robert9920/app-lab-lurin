export const blankSample = () => ({
  row_key: crypto.randomUUID(),
  sampled_date: "",
  sampled_time: "",
  client_code: "",
  borehole: "",
  material: "",
  depth_from: "",
  depth_to: "",
  quantity: "",
  weight: "",
  easting: "",
  northing: "",
  description: "",
  notes: "",
  assay_ids: [],
});
export function parseSamples(text) {
  return text
    .replace(/^[\r\n]+|[\r\n]+$/g, "")
    .split(/\r?\n/)
    .filter((row) => row.trim())
    .map((row) => {
      const [
        borehole = "",
        client_code = "",
        depth_from = "",
        depth_to = "",
        material = "",
        quantity = "",
        weight = "",
        notes = "",
        easting = "",
        northing = "",
        sampled_date = "",
        sampled_time = "",
      ] = row.split("\t");
      return {
        ...blankSample(),
        borehole,
        client_code,
        depth_from,
        depth_to,
        material,
        quantity,
        weight,
        notes,
        easting,
        northing,
        sampled_date,
        sampled_time,
      };
    });
}
export function prepareSample(s) {
  const nullable = (v) => (v === "" || v == null ? null : Number(v));
  // Decimal strings preserve PostgreSQL precision beyond JavaScript's float range.
  const depth = (v) => (v === "" || v == null ? null : String(v));
  return {
    ...(s.id ? { id: s.id } : {}),
    ...(!s.id && s.row_key ? { row_key: s.row_key } : {}),
    sampled_date: s.sampled_date || null,
    sampled_time: s.sampled_time || null,
    client_code: s.client_code,
    borehole: s.borehole,
    material: s.material,
    depth_from: depth(s.depth_from),
    depth_to: depth(s.depth_to),
    quantity: nullable(s.quantity),
    weight: depth(s.weight),
    easting: nullable(s.easting),
    northing: nullable(s.northing),
    description: s.description,
    notes: s.notes,
    assay_ids: s.assay_ids,
  };
}
export function hasSampleData(s) {
  return Object.entries(s).some(([key, value]) =>
    key === "row_key"
      ? false
      : key === "id"
        ? !!value
        : Array.isArray(value)
          ? value.length > 0
          : value != null && String(value).trim() !== "",
  );
}

function sampleKey(row) {
  const code = row.client_code?.trim();
  return code ? JSON.stringify([row.borehole?.trim() || "", code]) : "";
}

export function sampleErrors(s, rows, { required = true } = {}) {
  const errors = {};
  if (s.sampled_time && !s.sampled_date)
    errors.sampled_date = "Indica la fecha de muestreo para registrar la hora.";
  if (required && !s.client_code.trim())
    errors.client_code = "Indica la muestra.";
  else if (
    s.client_code.trim() &&
    rows.filter((r) => sampleKey(r) === sampleKey(s)).length > 1
  )
    errors.client_code = "Código repetido en la misma calicata o sondaje.";
  if (s.sampled_date) {
    const parsed = new Date(s.sampled_date + "T00:00:00Z");
    if (
      !/^\d{4}-\d{2}-\d{2}$/.test(s.sampled_date) ||
      !Number.isFinite(parsed.valueOf()) ||
      parsed.toISOString().slice(0, 10) !== s.sampled_date
    )
      errors.sampled_date = "Ingresa una fecha válida (AAAA-MM-DD).";
  }
  if (
    s.sampled_time &&
    !/^([01]\d|2[0-3]):[0-5]\d(:[0-5]\d(\.\d{1,6})?)?$/.test(s.sampled_time)
  )
    errors.sampled_time = "Ingresa la hora de Lima en formato HH:mm.";
  if (!s.id && s.material && !["Suelo", "Relave"].includes(s.material))
    errors.material = "Selecciona Suelo o Relave.";
  if (required && !s.material.trim()) errors.material = "Indica el tipo.";
  for (const k of ["depth_from", "depth_to", "quantity", "weight"]) {
    if (
      s[k] !== "" &&
      s[k] != null &&
      (!Number.isFinite(Number(s[k])) ||
        Number(s[k]) < 0 ||
        (["quantity", "weight"].includes(k) && Number(s[k]) === 0))
    )
      errors[k] = "Revisa el valor.";
  }
  if (
    s.quantity !== "" &&
    s.quantity != null &&
    !Number.isInteger(Number(s.quantity))
  )
    errors.quantity = "Recipientes enteros.";
  if (
    s.weight !== "" &&
    s.weight != null &&
    Math.abs(Number(s.weight) * 10 - Math.round(Number(s.weight) * 10)) > 1e-8
  )
    errors.weight = "Peso: máximo un decimal.";
  for (const [key, low, high, name] of [
    ["easting", 100000, 1000000, "Este"],
    ["northing", 1000000, 10000000, "Norte"],
  ]) {
    if (
      s[key] !== "" &&
      s[key] != null &&
      (!Number.isFinite(Number(s[key])) ||
        Number(s[key]) < low ||
        Number(s[key]) >= high)
    )
      errors[key] =
        `Coordenadas ${name}: ${key === "easting" ? 6 : 7} dígitos enteros.`;
  }
  if (
    s.depth_from !== "" &&
    s.depth_to !== "" &&
    s.depth_from != null &&
    s.depth_to != null &&
    Number(s.depth_to) < Number(s.depth_from)
  )
    errors.depth_to = "Menor que inicial.";
  return errors;
}

// Preserve the last valid field values on the server while the editor keeps the raw input.
export function draftRows(rows, saved = []) {
  const previous = new Map(saved.map((row) => [row.id || row.row_key, row]));
  const result = rows.map((row) => {
    const errors = sampleErrors(row, rows, { required: false });
    const keys = new Set(Object.keys(errors));
    if (keys.has("client_code")) keys.add("borehole");
    if (!keys.size) return row;
    if (keys.has("sampled_date") || keys.has("sampled_time")) {
      keys.add("sampled_date");
      keys.add("sampled_time");
    }
    if (keys.has("depth_from") || keys.has("depth_to")) {
      keys.add("depth_from");
      keys.add("depth_to");
    }
    const old = previous.get(row.id || row.row_key);
    return {
      ...row,
      ...Object.fromEntries([...keys].map((key) => [key, old?.[key] ?? ""])),
    };
  });
  // A restored code may also be in use by a different, newly edited row.
  const codes = result.map(sampleKey).filter(Boolean);
  if (new Set(codes).size !== codes.length)
    return result.map((row) => ({
      ...row,
      client_code: previous.get(row.id || row.row_key)?.client_code ?? "",
      borehole: previous.get(row.id || row.row_key)?.borehole ?? "",
    }));
  return result;
}
