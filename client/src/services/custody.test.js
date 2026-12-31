import { describe, expect, it } from "vitest";
import {
  applicantDefaults,
  applicantValues,
  custodyValues,
  projectLabel,
  missingCustody,
  selectProject,
} from "./custody";
import { blankSample, prepareSample, hasSampleData } from "./samples";

describe("cadena de custodia de la solicitud", () => {
  it("precarga una copia de los contactos sin cambiar la cuenta", () => {
    const user = {
      name: "Rosa",
      phone: "900",
      organization_name: "Lara",
      tax_id: "2012",
      email: "rosa@example.com",
    };
    const copy = applicantDefaults(user);
    expect(copy.applicant_tax_id).toBe("2012");
    copy.applicant_contacts = "Luis";
    expect(user.name).toBe("Rosa");
    expect(missingCustody(copy)).toHaveLength(4);
    expect(
      missingCustody({
        ...copy,
        custody_reference: "CC1",
        dispatch_date: "2026-10-23",
        sender_name: "Ana",
        sender_phone: "123",
      }),
    ).toEqual([]);
    expect(custodyValues({ ...copy, id: "a" })).not.toHaveProperty("id");
  });
  it("toma el solicitante de la cuenta en borradores y conserva lo enviado", () => {
    const user = { name: "Rosa", job_title: "Jefa", organization_id: "o" };
    const saved = {
      organization_id: "o",
      status: "DRAFT",
      applicant_contacts: "Luis",
    };
    expect(applicantValues(saved, user).applicant_contacts).toBe("Rosa");
    const sent = applicantValues({ ...saved, status: "SUBMITTED" }, user);
    expect(sent.applicant_contacts).toBe("Luis");
    expect(sent.applicant_position).toBe("Jefa");
    // Missing account data never blocks the client.
    expect(missingCustody(sent)).not.toContain("Teléfono");
  });
  it("sugiere la procedencia sin sobrescribir una ubicación manual", () => {
    const origin = { district: "Lurín", province: "Lima", department: "Lima" };
    expect(selectProject({}, "P01", origin)).toEqual({
      ...origin,
      project_id: "P01",
    });
    expect(selectProject({ district: "Otro" }, "P01", origin)).toEqual({
      district: "Otro",
      project_id: "P01",
    });
    expect(projectLabel("P01", "Planta")).toBe("P01 - Planta");
    expect(projectLabel("P01", "P01")).toBe("P01");
  });
  it("conserva una fila con solo descripción y separa el comentario de campo", () => {
    const row = { ...blankSample(), description: "Arena" };
    expect(hasSampleData(row)).toBe(true);
    expect(prepareSample({ ...row, notes: "Agua" })).toMatchObject({
      description: "Arena",
      notes: "Agua",
    });
  });
});
