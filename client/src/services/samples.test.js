import { describe, it, expect } from "vitest";
import {
  blankSample,
  parseSamples,
  prepareSample,
  sampleErrors,
  hasSampleData,
  draftRows,
} from "./samples";
describe("Muestras horizontales", () => {
  it("conserva filas parciales y valida valores informados sin exigir datos de envío", () => {
    expect(hasSampleData(blankSample())).toBe(false);
    const partial = { ...blankSample(), borehole: "DH-01" };
    expect(hasSampleData(partial)).toBe(true);
    expect(hasSampleData({ ...blankSample(), id: "existing" })).toBe(true);
    expect(sampleErrors(partial, [partial], { required: false })).toEqual({});
    expect(
      sampleErrors({ ...partial, weight: "1.11" }, [partial], {
        required: false,
      }),
    ).toHaveProperty("weight");
    expect(
      sampleErrors({ ...partial, northing: "123456" }, [partial], {
        required: false,
      }),
    ).toHaveProperty("northing");
    expect(sampleErrors(partial, [partial])).toHaveProperty("client_code");
  });
  it("separa sacos y kg y mantiene desconocidos y profundidad cero", () => {
    const [s] = parseSamples("DH-01\tM-01\t0\t2.5\tSuelo\t\t15.4\tNota");
    const r = prepareSample(s);
    expect(r.client_code).toBe("M-01");
    expect(r.depth_from).toBe("0");
    expect(r.depth_to).toBe("2.5");
    expect(r.quantity).toBeNull();
    expect(r.weight).toBe("15.4");
    expect(r.assay_ids).toEqual([]);
    expect(r).not.toHaveProperty("unit");
  });
  it("conserva la calicata vacía al pegar columnas opcionales", () => {
    const [s] = parseSamples("\tM-02\t\t\tRelaves\t2\t\t");
    expect(s.borehole).toBe("");
    expect(s.client_code).toBe("M-02");
    expect(s.material).toBe("Relaves");
    expect(s.quantity).toBe("2");
    expect(s.weight).toBe("");
  });
  it("envía el ID para conservar recepciones y excluye metadatos de servidor", () => {
    const r = prepareSample({
      ...blankSample(),
      id: "id",
      received_at: "date",
      client_code: "M",
      material: "Suelo",
    });
    expect(r.id).toBe("id");
    expect(r).not.toHaveProperty("received_at");
  });
  it("valida campos obligatorios, duplicados, sacos enteros y profundidades", () => {
    const s = {
      ...blankSample(),
      client_code: "M",
      material: "Suelo",
      quantity: "1.5",
      depth_from: "3",
      depth_to: "2",
    };
    const e = sampleErrors(s, [s, s]);
    expect(e.client_code).toBeTruthy();
    expect(e.quantity).toBeTruthy();
    expect(e.depth_to).toBeTruthy();
    const good = { ...blankSample(), client_code: "A", material: "Relave" };
    expect(sampleErrors(good, [good])).toEqual({});
  });
  it("distingue medianoche de hora ausente y valida fechas pegadas", () => {
    const [s] = parseSamples(
      [
        "P",
        "M1",
        "",
        "",
        "Relave",
        "",
        "",
        "",
        "",
        "",
        "2026-12-04",
        "00:00",
      ].join("\t"),
    );
    expect(prepareSample(s).sampled_time).toBe("00:00");
    expect(sampleErrors(s, [s])).toEqual({});
    expect(prepareSample({ ...s, sampled_time: "" }).sampled_time).toBeNull();
    expect(
      sampleErrors({ ...s, sampled_date: "2026-02-30" }, [s]),
    ).toHaveProperty("sampled_date");
    expect(sampleErrors({ ...s, sampled_date: "" }, [s])).toHaveProperty(
      "sampled_date",
    );
    expect(sampleErrors({ ...s, sampled_time: "25:30" }, [s])).toHaveProperty(
      "sampled_time",
    );
  });
  it("preserva materiales anteriores y exige Suelo o Relave en filas nuevas", () => {
    const row = { ...blankSample(), client_code: "M1", material: "Histórico" };
    expect(sampleErrors(row, [row])).toHaveProperty("material");
    expect(sampleErrors({ ...row, id: "existing" }, [row])).toEqual({});
  });
  it("guarda cambios válidos y conserva el último valor válido de un campo", () => {
    const old = {
      ...blankSample(),
      material: "Suelo",
      easting: "123456",
      notes: "inicial",
    };
    const changed = { ...old, easting: "123", notes: "editado" };
    const [safe] = draftRows([changed], [old]);
    expect(safe.easting).toBe("123456");
    expect(safe.notes).toBe("editado");
    expect(changed.easting).toBe("123");
  });
  it("permite igual muestra en puntos distintos y detecta repetidos sin calicata", () => {
    const one = { ...blankSample(), client_code: "M1", material: "Suelo" };
    const two = { ...one, borehole: "P1" };
    expect(sampleErrors(one, [one, two])).toEqual({});
    expect(sampleErrors(one, [one, { ...one, borehole: " " }])).toHaveProperty(
      "client_code",
    );
    expect(
      sampleErrors(two, [one, two, { ...two, borehole: " P1 " }]),
    ).toHaveProperty("client_code");
  });
});
