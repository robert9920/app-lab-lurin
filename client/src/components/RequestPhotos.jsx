import { useEffect, useState } from "react";
import FilePicker from "./FilePicker";
import { api } from "../services/api";

export const emptyPhotos = () => ({ mode: null, files: {}, removed: [] });
const scopeKey = (row) => row.sample_id || "global";

function Preview({ file }) {
  const [url, setUrl] = useState("");
  useEffect(() => {
    const objectUrl = URL.createObjectURL(file);
    setUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [file]);
  return (
    url && <img className="photo-thumb" src={url} alt="Foto seleccionada" />
  );
}

export function PhotoFields({
  value,
  change,
  samples,
  existing = [],
  disabled = false,
  lockMode = false,
}) {
  const mode =
    value.mode ??
    (existing.length ? (existing[0].sample_id ? "samples" : "global") : "none");
  const targets =
    mode === "global"
      ? [{ id: "global", name: "Foto global" }]
      : mode === "samples"
        ? samples
        : [];
  function selectFile(id, file) {
    const files = { ...value.files };
    if (file) files[id] = { id: crypto.randomUUID(), file };
    else delete files[id];
    change({
      ...value,
      mode,
      files,
      removed: file
        ? value.removed.filter((key) => key !== id)
        : [...value.removed, id],
    });
  }
  return (
    <fieldset disabled={disabled} className="photo-fields">
      <legend>Fotografías opcionales</legend>
      <label>
        Modo de carga
        <select
          disabled={lockMode}
          value={mode}
          onChange={(e) =>
            change({ mode: e.target.value, files: {}, removed: [] })
          }
        >
          <option value="none">Sin fotos</option>
          <option value="global">Una foto global</option>
          <option value="samples">Una por muestra</option>
        </select>
      </label>
      {targets.map((t) => {
        const entry = value.files[t.id],
          old = existing.find(
            (f) => scopeKey(f) === t.id && !value.removed.includes(t.id),
          );
        return (
          <div key={t.id} className="photo-upload-card">
            {t.id === "global" ? (
              <strong>Foto global</strong>
            ) : (
              <dl className="photo-sample">
                <div>
                  <dt>Calicata / Sondaje</dt>
                  <dd>{t.borehole || "—"}</dd>
                </div>
                <div>
                  <dt>Muestra</dt>
                  <dd>{t.name}</dd>
                </div>
              </dl>
            )}
            <FilePicker
              accept="image/jpeg,image/png,image/webp"
              label={
                "Elegir foto · " +
                [t.borehole, t.name].filter(Boolean).join(" · ")
              }
              file={entry?.file}
              onSelect={(file) => selectFile(t.id, file)}
            />
            {entry && (
              <small className="file-picker-name">{entry.file.name}</small>
            )}
            {entry ? (
              <Preview file={entry.file} />
            ) : (
              old && (
                <img
                  className="photo-thumb"
                  loading="lazy"
                  src={old.url}
                  alt={t.name}
                />
              )
            )}
            {(entry || old) && (
              <button
                type="button"
                className="btn"
                onClick={() => selectFile(t.id, null)}
              >
                Retirar foto
              </button>
            )}
          </div>
        );
      })}
    </fieldset>
  );
}

export async function syncPhotos(
  rid,
  selection,
  operation,
  sampleIds,
  progress,
) {
  if (selection.mode === null) return;
  const url = "/requests/" + rid + "/photos";
  const records = (await api.get(url)).data.filter(
    (r) => (r.operacion || null) === operation,
  );
  const entries = Object.entries(selection.files).filter(
    ([key]) => key === "global" || sampleIds.includes(key),
  );
  if (entries.some(([, v]) => v.file.size > 10 * 1024 * 1024))
    throw new Error("Cada foto admite hasta 10 MB.");
  if (!operation) {
    for (const row of records) {
      const key = scopeKey(row);
      if (selection.mode === "none" || selection.removed.includes(key)) {
        await api.delete(url + "/" + row.id);
      }
    }
  }
  for (const [index, [key, entry]] of entries.entries()) {
    if (records.some((r) => r.id === entry.id)) continue;
    const previous = records.find((r) => scopeKey(r) === key);
    const params = {
      id: entry.id,
      ...(!operation ? { change_mode: true } : {}),
      ...(!operation && previous ? { replace: previous.id } : {}),
      ...(operation ? { operation } : {}),
      ...(key === "global" ? {} : { sample: key }),
    };
    const note = "Foto " + (index + 1) + " de " + entries.length;
    progress(note);
    await api.post(url, entry.file, {
      params,
      headers: { "Content-Type": entry.file.type },
      onUploadProgress: (e) =>
        progress(
          note +
            (e.total
              ? " · " + Math.round((e.loaded / e.total) * 100) + " %"
              : ""),
        ),
    });
  }
}

export function PhotoGallery({ request, reception = false }) {
  const [rows, setRows] = useState([]),
    [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    api
      .get("/requests/" + request.id + "/photos")
      .then(({ data }) => {
        if (active) setRows(data);
      })
      .catch(() => {
        if (active) setError("No se pudieron cargar las fotografías.");
      });
    return () => {
      active = false;
    };
  }, [request.id, request.version]);
  const visible = rows.filter((r) => Boolean(r.operacion) === reception);
  return error ? (
    <p role="alert">{error}</p>
  ) : (
    visible.length > 0 && (
      <section>
        <h3>Fotografías de {reception ? "recepción" : "la solicitud"}</h3>
        <div className="photo-gallery">
          {visible.map((r) => {
            const sample = request.samples.find((s) => s.id === r.sample_id);
            const label = r.sample_id
              ? [sample?.borehole, sample?.client_code]
                  .filter(Boolean)
                  .join(" · ") || "Foto de muestra"
              : "Foto global";
            const url = "/api/requests/" + request.id + "/photos/" + r.id;
            return (
              <figure key={r.id}>
                <a href={url} target="_blank" rel="noreferrer">
                  <img
                    className="photo-thumb"
                    src={url}
                    loading="lazy"
                    alt={label}
                  />
                </a>
                <figcaption>
                  {label}
                  {reception &&
                    " · " +
                      new Date(r.created_at).toLocaleString("es-PE", {
                        timeZone: "America/Lima",
                      })}
                </figcaption>
              </figure>
            );
          })}
        </div>
      </section>
    )
  );
}
