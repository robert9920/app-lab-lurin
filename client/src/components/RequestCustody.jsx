import { Button, Field, fmtDate } from "./ui";
import FilePicker from "./FilePicker";
import {
  applicantFields,
  dispatchFields,
  projectLabel,
} from "../services/custody";

const groups = [
  ["Datos del solicitante", applicantFields],
  ["Datos del envío (cadena de custodia)", dispatchFields],
];

export function CustodyForm({ form, change }) {
  return groups.map(([title, fields]) => {
    const locked = fields === applicantFields;
    return (
      <section className="custody-section" key={title}>
        <h2>{title}</h2>
        {locked && (
          <p className="muted">
            Provienen de tu cuenta. Para corregirlos, contacta al administrador.
          </p>
        )}
        <div className="form-grid">
          {fields.map(([key, label, max, optional]) => (
            <Field
              label={label + (locked ? "" : optional ? " (opcional)" : " *")}
              key={key}
            >
              {locked ? (
                <input
                  className="locked-input"
                  disabled
                  value={form[key] || "Sin registrar"}
                />
              ) : (
                <input
                  type={
                    key === "dispatch_date"
                      ? "date"
                      : key.endsWith("_email")
                        ? "email"
                        : key.endsWith("_phone")
                          ? "tel"
                          : "text"
                  }
                  maxLength={max}
                  required={!optional}
                  value={form[key]}
                  pattern={
                    !optional && max && !key.endsWith("_email")
                      ? ".*\\S.*"
                      : undefined
                  }
                  onChange={(e) => change(key, e.target.value)}
                />
              )}
            </Field>
          ))}
        </div>
      </section>
    );
  });
}

function CustodyLink({ rid, saved }) {
  const type = saved.mime.split("/")[1].toUpperCase();
  return (
    <a
      className="btn"
      href={"/api/requests/" + rid + "/custody?id=" + saved.id}
      download
    >
      Descargar cadena ({type})
    </a>
  );
}

export function ChainAttachment({
  rid,
  saved,
  pending,
  change,
  retry,
  retrying,
}) {
  const file = pending?.file;
  return (
    <section className="custody-section">
      <h2>Cadena de custodia (opcional)</h2>
      <p className="muted">
        El envío desde tu cuenta queda registrado. Si entregas una cadena en
        papel, adjunta la copia firmada en PDF (hasta 20 MB) o una foto JPEG,
        PNG o WebP (hasta 10 MB).
      </p>
      <div className="custody-file">
        <FilePicker
          label="Elegir cadena de custodia"
          accept="application/pdf,image/jpeg,image/png,image/webp"
          file={file}
          onSelect={(file) => change({ file })}
        />
        {file && <strong>{file.name}</strong>}
        {saved && <CustodyLink rid={rid} saved={saved} />}
        {pending && !file && <span>Se retirará al guardar.</span>}
        {retrying && file && (
          <Button type="button" onClick={retry}>
            Reintentar carga
          </Button>
        )}
        {pending ? (
          <Button type="button" onClick={() => change(null)}>
            {file ? "Descartar selección" : "Deshacer retiro"}
          </Button>
        ) : (
          saved && (
            <Button type="button" onClick={() => change({ file: null })}>
              Retirar cadena
            </Button>
          )
        )}
      </div>
    </section>
  );
}

export function CustodySummary({
  data,
  rid,
  saved,
  pending,
  review = false,
  children,
}) {
  const sections = review
    ? [
        ...groups,
        [
          "Servicio",
          [
            ["project", "Proyecto"],
            ["origin", "Procedencia de las muestras"],
            ["target_date", "Entrega de resultados"],
            ["estimated_arrival_date", "Arribo estimado"],
            ["notes", "Indicaciones generales"],
          ],
        ],
      ]
    : groups;
  const values = {
    ...data,
    project:
      projectLabel(data.project_id, data.project_name) || "Cliente externo",
    origin: [data.district, data.province, data.department]
      .filter(Boolean)
      .join(", "),
  };
  const entries = sections
    .map(([title, fields]) => [title, fields.filter(([k]) => values[k])])
    .filter(([, fields]) => fields.length);
  if (!entries.length && !saved && !children) return null;
  return (
    <div className="custody-summary">
      {entries.map(([title, fields]) => (
        <section key={title}>
          <h3>{title}</h3>
          <dl>
            {fields.map(([k, label]) => (
              <div key={k}>
                <dt>{label}</dt>
                <dd>{k.endsWith("_date") ? fmtDate(values[k]) : values[k]}</dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
      {(review || saved || children) && (
        <div className="custody-file">
          <strong>Cadena de custodia</strong>
          {pending?.file ? (
            pending.file.name
          ) : saved && !pending ? (
            <CustodyLink rid={rid} saved={saved} />
          ) : (
            review && "Sin adjunto"
          )}
          {children}
        </div>
      )}
    </div>
  );
}
