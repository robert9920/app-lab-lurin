export const applicantFields = [
  ["applicant_company", "Empresa solicitante (cliente)", 250],
  ["applicant_tax_id", "RUC", 40],
  ["applicant_contacts", "Contacto(s)", 400],
  ["applicant_position", "Cargo", 200, true],
  ["applicant_email", "Correo electrónico", 254],
  ["applicant_phone", "Teléfono", 120],
];
export const dispatchFields = [
  [
    "custody_reference",
    "N.º de solicitud o cadena de custodia del cliente",
    150,
  ],
  ["dispatch_date", "Fecha de envío"],
  ["sender_name", "Personal responsable del envío", 250],
  ["sender_phone", "Teléfono del responsable", 120],
  ["sender_email", "Correo del responsable", 254, true],
  ["shipping_method", "Medio de envío o guía", 250, true],
];
const fields = [...applicantFields, ...dispatchFields];

export function custodyValues(source) {
  return Object.fromEntries(fields.map(([k]) => [k, source[k] ?? ""]));
}

export function applicantDefaults(user) {
  return custodyValues({
    applicant_company: user.organization_name,
    applicant_tax_id: user.tax_id,
    applicant_contacts: user.name,
    applicant_position: user.job_title,
    applicant_email: user.email,
    applicant_phone: user.phone,
  });
}

// A sent request keeps the copy it was sent with; the account fills only its gaps.
export function applicantValues(request, user) {
  const account =
    request.organization_id === user.organization_id
      ? applicantDefaults(user)
      : {};
  return Object.fromEntries(
    applicantFields.map(([k]) => [
      k,
      (request.status === "DRAFT"
        ? account[k] || request[k]
        : request[k] || account[k]) || "",
    ]),
  );
}

export const projectLabel = (code, name) =>
  code && name && code !== name ? code + " - " + name : code || "";

export function selectProject(form, code, origin) {
  const next = { ...form, project_id: code };
  if (
    origin &&
    ![form.district, form.province, form.department].some((v) => v?.trim())
  ) {
    for (const key of ["district", "province", "department"])
      next[key] = origin[key] || "";
  }
  return next;
}

export function missingCustody(form) {
  // Applicant data belongs to the account, so the client cannot complete it here.
  return dispatchFields
    .filter(([key, , , optional]) => !optional && !form[key]?.trim())
    .map(([, label]) => label);
}
