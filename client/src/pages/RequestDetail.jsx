import { projectLabel } from "../services/custody";
import { CustodySummary } from "../components/RequestCustody";
import { PhotoGallery } from "../components/RequestPhotos";
import useErrorNotice from "../hooks/useErrorNotice";
import { useState, useEffect } from "react";
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import { api, messageOf, download, fetchPdf } from "../services/api";
import { notifySuccess } from "../services/notices";
import { useAuth } from "../context/AuthContext";
import { safeReturn } from "../services/navigation";
import { forgetDraft } from "../services/editorSession";
import {
  PageHead,
  BackLink,
  Loading,
  RequestBadges,
  Badge,
  Button,
  Field,
  ErrorBox,
  Empty,
  SortHeader,
  fmtDate,
} from "../components/ui";
import { useLocalSort } from "../hooks/useSort";
import { rankIn, sortRows } from "../services/sorting";
import WorkOrderForm from "../components/WorkOrderForm";
import AssaysReview from "../components/AssaysReview";
import ReceptionForm from "../components/ReceptionForm";
import WorkPanel from "../components/WorkPanel";
import RequestQuotes from "../components/RequestQuotes";
import ReportUpload from "../components/ReportUpload";
const conditionRank = rankIn([
  "NOT_RECEIVED",
  "OK",
  "OBSERVED",
  "DAMAGED",
  "INSUFFICIENT",
]);
const editsLabel = (edits) => {
  if (!edits) return "";
  if (!edits.count) return " · Sin ediciones desde el envío";
  return ` · Editada ${edits.count} ${edits.count === 1 ? "vez" : "veces"} · última: ${fmtDate(edits.last_at)}`;
};
const sampleAssays = (request, sample) =>
  request.tasks
    .filter((t) => t.sample_id === sample.id)
    .map((t) => t.assay_name || t.name)
    .join(", ");

const actionResults = {
  submit: "enviada al laboratorio",
  observe: "observada",
  cancel: "cancelada",
  close: "cerrada",
};

export default function RequestDetail() {
  const navigate = useNavigate();
  const { id } = useParams(),
    { user } = useAuth(),
    [params, setParams] = useSearchParams();
  const [r, setR] = useState(null),
    [error, setError] = useErrorNotice(),
    [busy, setBusy] = useState(false),
    [reason, setReason] = useState(""),
    [comment, setComment] = useState(""),
    [internal, setInternal] = useState(false),
    [labelIds, setLabelIds] = useState([]);
  const [reviewOpen, setReviewOpen] = useState(false),
    [loading, setLoading] = useState(true);
  const [sampleSort, setSampleSort] = useLocalSort();
  const staff = user.roles.some((x) => ["TECH", "MANAGER"].includes(x)),
    manager = user.roles.includes("MANAGER"),
    commercial = user.roles.includes("QUOTER"),
    canWrite = staff || commercial || user.roles.includes("CLIENT");
  const tabs = [
    ["summary", "Resumen y muestras"],
    ...(r?.quote ? [["quotes", "Cotizaciones"]] : []),
    ["reception", "Recepción"],
    ["work", "Ensayos"],
    ["documents", "Documentos"],
    ["history", "Historial"],
  ];
  const tab = tabs.some(([key]) => key === params.get("tab"))
    ? params.get("tab")
    : "summary";
  function openTab(key) {
    const next = new URLSearchParams(params);
    next.set("tab", key);
    setParams(next);
  }
  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .get("/requests/" + id)
      .then((x) => {
        if (active) setR(x.data);
      })
      .catch((e) => {
        if (active) setError(messageOf(e));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id, setError]);
  async function act(action) {
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/requests/" + id + "/actions", {
        version: r.version,
        action,
        reason,
      });
      setR(data);
      setReason("");
      notifySuccess(`Solicitud ${r.code} ${actionResults[action]}.`);
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }
  async function deleteDraft() {
    if (
      busy ||
      !window.confirm(
        "¿Eliminar definitivamente este borrador con sus muestras, ensayos y fotos?",
      )
    )
      return;
    setBusy(true);
    setError("");
    try {
      await api.delete("/requests/" + id, { data: { version: r.version } });
      forgetDraft(id);
      notifySuccess(`Borrador ${r.code} eliminado.`);
      navigate(back.startsWith("/requests") ? back : "/requests", {
        replace: true,
      });
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }
  async function addComment(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const { data } = await api.post("/requests/" + id + "/comments", {
        version: r.version,
        body: comment,
        internal,
      });
      setR(data);
      setComment("");
      notifySuccess("Comentario añadido.");
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }
  async function print(kind) {
    try {
      await fetchPdf(
        "/requests/" +
          id +
          "/print/" +
          kind +
          (kind === "labels" ? "?sample_ids=" + labelIds.join(",") : ""),
        kind + ".pdf",
      );
    } catch (e) {
      setError(messageOf(e));
    }
  }
  async function exportExcel() {
    try {
      await fetchPdf(
        "/requests/" + id + "/matrix",
        "muestras-" + r.code + ".xlsx",
        false,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      );
    } catch (e) {
      setError(messageOf(e));
    }
  }
  const back = safeReturn(params.get("from"));
  return (
    <>
      <BackLink to={back}>Volver a la lista</BackLink>
      <ErrorBox>{error}</ErrorBox>
      {reviewOpen && r && (
        <AssaysReview
          key={r.version}
          request={r}
          onDone={setR}
          onClose={() => setReviewOpen(false)}
        />
      )}
      {r ? (
        <>
          <PageHead
            eyebrow={
              projectLabel(r.project.code, r.project.name) ||
              "SOLICITUD DE SERVICIO"
            }
            title={r.code}
            description={[
              r.project.organization_name,
              [r.district, r.province, r.department].filter(Boolean).join(", "),
            ]
              .filter(Boolean)
              .join(" · ")}
          >
            <RequestBadges request={r} />
          </PageHead>
          {r.quote?.can_decide && tab !== "quotes" && (
            <div className="quote-banner" role="status">
              <span>
                <b>Cotización por aprobar.</b> {r.quote.code} · R
                {r.quote.revision} espera tu respuesta para iniciar los ensayos.
              </span>
              <Button variant="primary" onClick={() => openTab("quotes")}>
                Revisar cotización
              </Button>
            </div>
          )}
          {r.cancellation && (
            <div className="quote-banner cancelled-banner">
              <span>
                <b>Solicitud cancelada.</b> Motivo:{" "}
                <span className="comment-text">{r.cancellation.reason}</span>
                <small className="block">
                  {[r.cancellation.author, fmtDate(r.cancellation.at)]
                    .filter(Boolean)
                    .join(" · ")}
                </small>
              </span>
            </div>
          )}
          <div className="tabs">
            {tabs.map(([key, name]) => (
              <button
                key={key}
                className={tab === key ? "active" : ""}
                onClick={() => openTab(key)}
              >
                {name}
              </button>
            ))}
          </div>
          <section
            className={
              "card form-card" +
              (tab === "summary"
                ? " request-summary"
                : tab === "work"
                  ? " work-detail"
                  : "")
            }
          >
            {tab === "summary" && (
              <>
                <div className="summary-heading">
                  <h2>Solicitud y muestras</h2>
                  {r.can_edit && (
                    <Link className="btn" to={"/requests/" + id + "/edit"}>
                      Editar solicitud
                    </Link>
                  )}
                </div>
                <p className="muted">
                  Arribo estimado: {fmtDate(r.estimated_arrival_date)} · Fecha
                  objetivo entrega resultados: {fmtDate(r.target_date)} · OT:{" "}
                  {r.codigo_ot || "Sin OT"}
                  {editsLabel(r.edits)}
                </p>
                <CustodySummary data={r} rid={r.id} saved={r.custody_file}>
                  {r.can_export && (
                    <Button onClick={exportExcel}>Exportar Excel</Button>
                  )}
                </CustodySummary>
                {r.samples.length ? (
                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          {[
                            ["sample", "Muestra"],
                            ["sampled", "Fecha / hora muestreo"],
                            ["coordinates", "Coordenadas (Este / Norte)"],
                            ["material", "Material / cantidad"],
                            ["assays", "Ensayos solicitados"],
                            ["condition", "Recepción"],
                            [
                              "description",
                              "Descripción de la muestra",
                              "comments-column",
                            ],
                            [
                              "notes",
                              "Observaciones de campo",
                              "comments-column",
                            ],
                          ].map(([key, label, className]) => (
                            <SortHeader
                              key={key}
                              column={key}
                              className={className}
                              sort={sampleSort}
                              onSort={setSampleSort}
                            >
                              {label}
                            </SortHeader>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {sortRows(r.samples, sampleSort, {
                          sample: { value: (s) => s.client_code },
                          sampled: {
                            value: (s) =>
                              s.sampled_date &&
                              s.sampled_date + "T" + (s.sampled_time || ""),
                          },
                          coordinates: {
                            value: (s) => s.easting ?? s.northing,
                            type: "number",
                          },
                          material: { value: (s) => s.material },
                          assays: { value: (s) => sampleAssays(r, s) },
                          condition: {
                            value: (s) => conditionRank(s.condition),
                            type: "number",
                          },
                          description: { value: (s) => s.description },
                          notes: { value: (s) => s.notes },
                        }).map((s) => (
                          <tr key={s.id}>
                            <td>
                              <b>{s.client_code || "Muestra sin definir"}</b>
                              <small className="block">{s.borehole}</small>
                            </td>
                            <td>
                              {s.sampled_date
                                ? fmtDate(s.sampled_date)
                                : "Sin dato"}
                              {s.sampled_time && (
                                <small className="block">
                                  {s.sampled_time.slice(0, 5)}
                                </small>
                              )}
                            </td>
                            <td>
                              Este: {s.easting ?? "Sin dato"}
                              <small className="block">
                                Norte: {s.northing ?? "Sin dato"}
                              </small>
                            </td>
                            <td>
                              {s.material || "Tipo sin definir"}
                              {(s.depth_from != null || s.depth_to != null) && (
                                <small className="block">
                                  Prof.:{" "}
                                  {s.depth_from == null
                                    ? "Sin dato"
                                    : Number(s.depth_from).toFixed(2)}{" "}
                                  –{" "}
                                  {s.depth_to == null
                                    ? "Sin dato"
                                    : Number(s.depth_to).toFixed(2)}{" "}
                                  m
                                </small>
                              )}
                              <small className="block">
                                Recipientes: {s.quantity ?? "Sin dato"} · Peso:{" "}
                                {s.weight ?? "Sin dato"} kg
                              </small>
                            </td>
                            <td>
                              {sampleAssays(r, s) || "Pendientes de definir"}
                            </td>
                            <td>
                              <Badge state={s.condition} />
                            </td>
                            <td className="comments-column">
                              {s.description && (
                                <span className="comment-text">
                                  {s.description}
                                </span>
                              )}
                            </td>
                            <td className="comments-column">
                              {s.notes && (
                                <span className="comment-text">{s.notes}</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <Empty>Esta solicitud todavía no tiene muestras.</Empty>
                )}
                <PhotoGallery request={r} />
                <div className="summary-footer">
                  {r.notes && (
                    <div className="general-comment">
                      <strong>Indicaciones generales</strong>
                      <p className="comment-text">{r.notes}</p>
                    </div>
                  )}
                  <div className="form-actions">
                    {r.can_edit && ["DRAFT", "OBSERVED"].includes(r.status) && (
                      <Button
                        variant="primary"
                        busy={busy}
                        onClick={() => act("submit")}
                      >
                        Enviar al laboratorio
                      </Button>
                    )}
                    {r.can_delete_draft && (
                      <Button disabled={busy} onClick={deleteDraft}>
                        Eliminar borrador
                      </Button>
                    )}
                    {r.cancel_blocked && (
                      <p className="muted">
                        La cotización ya fue aprobada. Para cancelar la
                        solicitud, comunícate con el área comercial.
                      </p>
                    )}
                    {r.can_cancel && (
                      <>
                        <Field
                          required
                          label={
                            r.can_observe
                              ? "Motivo de observación o cancelación"
                              : "Motivo de cancelación"
                          }
                        >
                          <input
                            value={reason}
                            onChange={(e) => setReason(e.target.value)}
                          />
                        </Field>
                        {r.can_observe && (
                          <Button
                            busy={busy}
                            disabled={!reason.trim()}
                            onClick={() => act("observe")}
                          >
                            Observar
                          </Button>
                        )}
                        <Button
                          busy={busy}
                          disabled={!reason.trim()}
                          onClick={() => act("cancel")}
                        >
                          Cancelar solicitud
                        </Button>
                      </>
                    )}
                    {commercial &&
                      r.request_status === "CREATED" &&
                      ["WAITING_ASSAYS", "SUBMITTED", "APPROVED"].includes(
                        r.status,
                      ) &&
                      r.unapproved_count > 0 && (
                        <Button
                          busy={busy}
                          variant="primary"
                          onClick={() => setReviewOpen(true)}
                        >
                          Revisar ensayos ({r.unapproved_count})
                        </Button>
                      )}
                    {manager &&
                      r.request_status === "CREATED" &&
                      r.status === "APPROVED" && (
                        <Button busy={busy} onClick={() => act("close")}>
                          Cerrar servicio
                        </Button>
                      )}
                  </div>
                </div>
              </>
            )}
            {tab === "quotes" && (
              <RequestQuotes
                request={r}
                commercial={commercial}
                onDone={setR}
              />
            )}
            {tab === "reception" && (
              <>
                {manager &&
                  r.request_status === "CREATED" &&
                  [
                    "WAITING_ASSAYS",
                    "SUBMITTED",
                    "OBSERVED",
                    "APPROVED",
                  ].includes(r.status) && (
                    <WorkOrderForm
                      key={"ot-" + r.version}
                      request={r}
                      onDone={setR}
                    />
                  )}
                {r.request_status === "CREATED" &&
                (manager || r.samples.some((s) => s.can_receive)) &&
                [
                  "WAITING_ASSAYS",
                  "SUBMITTED",
                  "OBSERVED",
                  "APPROVED",
                ].includes(r.status) ? (
                  <ReceptionForm key={r.version} request={r} onDone={setR} />
                ) : (
                  <>
                    <h2>Estado de recepción</h2>
                    {!r.samples.length && (
                      <Empty>Esta solicitud todavía no tiene muestras.</Empty>
                    )}
                    {r.samples.map((s) => (
                      <div className="due-row" key={s.id}>
                        <div>
                          <b>
                            {[s.borehole, s.client_code]
                              .filter(Boolean)
                              .join(" · ")}
                          </b>
                          <p>{s.reception_notes}</p>
                          <small>
                            {fmtDate(s.received_at)} · {s.transport}
                          </small>
                        </div>
                        <Badge state={s.condition} />
                      </div>
                    ))}
                  </>
                )}
                {staff && (manager || r.samples.some((s) => s.can_print)) && (
                  <fieldset className="label-picker">
                    <legend>Seleccionar etiquetas · 95 × 68 mm · A4</legend>
                    <label className="check-label">
                      <input
                        type="checkbox"
                        checked={
                          r.samples.some((s) => s.received_at && s.can_print) &&
                          labelIds.length ===
                            r.samples.filter(
                              (s) => s.received_at && s.can_print,
                            ).length
                        }
                        onChange={(e) =>
                          setLabelIds(
                            e.target.checked
                              ? r.samples
                                  .filter((s) => s.received_at && s.can_print)
                                  .map((s) => s.id)
                              : [],
                          )
                        }
                      />
                      Todas las muestras recibidas
                    </label>
                    {r.samples
                      .filter((s) => s.received_at && s.can_print)
                      .map((s) => (
                        <label className="check-label" key={s.id}>
                          <input
                            type="checkbox"
                            checked={labelIds.includes(s.id)}
                            onChange={(e) =>
                              setLabelIds(
                                e.target.checked
                                  ? [...labelIds, s.id]
                                  : labelIds.filter((id) => id !== s.id),
                              )
                            }
                          />
                          {[s.borehole, s.client_code, s.codigo_laboratorio]
                            .filter(Boolean)
                            .join(" · ")}
                        </label>
                      ))}
                    <p className="muted">
                      Dos columnas, ocho etiquetas por hoja. Imprime a tamaño
                      real (100 %).
                    </p>
                  </fieldset>
                )}
                {staff && (manager || r.samples.some((s) => s.can_print)) && (
                  <div className="form-actions">
                    <Button onClick={() => print("receipt")}>
                      Descargar acta actual
                    </Button>
                    <Button
                      disabled={!labelIds.length}
                      onClick={() => print("labels")}
                    >
                      Imprimir etiquetas
                    </Button>
                  </div>
                )}
              </>
            )}
            {tab === "work" && (
              <WorkPanel request={r} user={user} onDone={setR} />
            )}{" "}
            {tab === "documents" && (
              <>
                <h2>Informes PDF</h2>
                <p className="muted">
                  Cada carga conserva una versión y queda disponible
                  inmediatamente para las personas autorizadas del proyecto.
                </p>
                {r.request_status === "CREATED" &&
                  (manager || r.samples.some((s) => s.can_receive)) &&
                  r.request_status === "CREATED" &&
                  r.status === "APPROVED" && (
                    <ReportUpload
                      request={r}
                      onDone={() =>
                        api.get("/requests/" + id).then((x) => setR(x.data))
                      }
                    />
                  )}{" "}
                {r.reports.length ? (
                  r.reports.map((d) => (
                    <div className="due-row" key={d.id}>
                      <div>
                        <b>
                          {d.name} · Versión {d.version}
                        </b>
                        <small className="block">
                          {fmtDate(d.created_at)} ·{" "}
                          {(d.bytes / 1024).toFixed(0)} KB
                        </small>
                      </div>
                      <div className="actions">
                        <Button
                          onClick={() =>
                            download(d.id, d.name, true).catch((e) =>
                              setError(messageOf(e)),
                            )
                          }
                        >
                          Ver PDF
                        </Button>
                        <Button
                          onClick={() =>
                            download(d.id, d.name).catch((e) =>
                              setError(messageOf(e)),
                            )
                          }
                        >
                          Descargar
                        </Button>
                      </div>
                    </div>
                  ))
                ) : (
                  <Empty>No hay informes disponibles.</Empty>
                )}
              </>
            )}
            {tab === "history" && (
              <>
                <h2>Historial y comentarios</h2>
                {canWrite && r.request_status === "CREATED" && (
                  <form className="comment-form" onSubmit={addComment}>
                    <Field label="Comentario">
                      <textarea
                        required
                        maxLength={5000}
                        value={comment}
                        onChange={(e) => setComment(e.target.value)}
                      />
                    </Field>
                    {staff &&
                      r.request_status === "CREATED" &&
                      (manager || r.samples.some((s) => s.can_receive)) && (
                        <label className="check-label">
                          <input
                            type="checkbox"
                            checked={internal}
                            onChange={(e) => setInternal(e.target.checked)}
                          />
                          Solo laboratorio
                        </label>
                      )}
                    <div className="form-actions">
                      <Button busy={busy} variant="primary">
                        Añadir comentario
                      </Button>
                    </div>
                  </form>
                )}
                {!r.activity.length && (
                  <Empty>Todavía no hay movimientos registrados.</Empty>
                )}
                {r.activity.map((a) => (
                  <article className="history-entry" key={a.id}>
                    <b>{a.message}</b>
                    <small className="block">
                      {a.actor_name} ·{" "}
                      {new Date(a.created_at).toLocaleString("es-PE", {
                        timeZone: "America/Lima",
                      })}
                      {a.internal ? " · Interno" : ""}
                    </small>
                    {a.description_lines?.map((line, i) => (
                      <p className="history-description" key={i}>
                        {line}
                      </p>
                    ))}
                  </article>
                ))}
              </>
            )}
            {tab === "reception" && <PhotoGallery request={r} reception />}
          </section>
        </>
      ) : loading ? (
        <Loading>Cargando solicitud…</Loading>
      ) : (
        <Empty>
          No se pudo abrir la solicitud. Vuelve a la lista o recarga la página.
        </Empty>
      )}
    </>
  );
}
