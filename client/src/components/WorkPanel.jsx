import { assayStatus, assayStatuses } from "../services/statuses";
import useErrorNotice from "../hooks/useErrorNotice";
import { useLocalSort } from "../hooks/useSort";
import { rankIn, sortRows } from "../services/sorting";
import AssayReviewState from "./AssayReviewState";
import { useEffect, useState } from "react";
import { api, messageOf } from "../services/api";
import { notifySuccess } from "../services/notices";
import {
  Badge,
  Button,
  Field,
  ErrorBox,
  Empty,
  SortHeader,
  fmtDate,
} from "./ui";
const actionResults = {
  assign: "asignación guardada",
  cancel: "cancelación registrada",
  resume: "trabajo retomado",
  start: "inicio registrado",
  observe: "observación registrada",
  complete: "término registrado",
};
const statusRank = rankIn(assayStatuses.map((s) => s.id));
const taskColumns = {
  sample: {
    value: (t) => [t.sample_borehole, t.sample_code].filter(Boolean).join(" "),
  },
  requester: { value: (t) => t.requester_name },
  status: {
    value: (t) => statusRank(t.assay_status || assayStatus(t)),
    type: "number",
  },
  technician: { value: (t) => t.technician_name },
  planned: { value: (t) => t.planned_start, type: "date" },
  actual: { value: (t) => t.started_at, type: "date" },
};
// With onSort the server already returns the rows in order (paginated list);
// otherwise the loaded rows are sorted here.
export default function WorkPanel({
  request,
  user,
  onDone,
  bulk = false,
  sort: serverSort,
  onSort,
}) {
  const [localSort, setLocalSort] = useLocalSort();
  const sort = onSort ? serverSort : localSort,
    setSort = onSort || setLocalSort;
  const rows = onSort
    ? request.tasks
    : sortRows(request.tasks, sort, taskColumns);
  const [selected, setSelected] = useState([]),
    [technicians, setTechnicians] = useState([]),
    [action, setAction] = useState(
      user.roles.includes("MANAGER") ? "assign" : "start",
    ),
    [tech, setTech] = useState(""),
    [start, setStart] = useState(""),
    [end, setEnd] = useState(""),
    [reason, setReason] = useState(""),
    [error, setError] = useErrorNotice(),
    [busy, setBusy] = useState(false);
  const staff = user.roles.some((r) => ["TECH", "MANAGER"].includes(r)),
    manager = user.roles.includes("MANAGER");
  const chosen = request.tasks.filter((t) => selected.includes(t.id));
  const actions = chosen.length
    ? (chosen[0].allowed_actions || []).filter((a) =>
        chosen.every((t) => t.allowed_actions?.includes(a)),
      )
    : [];
  const effectiveAction = actions.includes(action) ? action : actions[0] || "";
  const selectable = request.tasks.filter((t) => t.allowed_actions?.length);
  useEffect(() => {
    if (manager)
      api
        .get("/technicians")
        .then((r) => setTechnicians(r.data))
        .catch((e) => setError(messageOf(e)));
  }, [manager, setError]);
  async function apply() {
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(
        bulk ? "/work" : `/requests/${request.id}/tasks`,
        {
          ...(bulk
            ? {
                requests: Object.values(
                  request.tasks
                    .filter((t) => selected.includes(t.id))
                    .reduce((acc, t) => {
                      acc[t.request_id] ??= {
                        request_id: t.request_id,
                        version: t.request_version,
                        task_ids: [],
                      };
                      acc[t.request_id].task_ids.push(t.id);
                      return acc;
                    }, {}),
                ),
              }
            : { version: request.version, task_ids: selected }),
          action: effectiveAction,
          technician_id: tech || null,
          planned_start: start || null,
          planned_end: end || null,
          reason,
        },
      );
      onDone(data);
      notifySuccess(
        `${selected.length === 1 ? "1 ensayo" : selected.length + " ensayos"}: ${actionResults[effectiveAction]}.`,
      );
      setSelected([]);
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }
  const total = request.tasks.filter(
    (t) => t.row_kind !== "sample_without_assays",
  ).length;
  return (
    <>
      <ErrorBox>{error}</ErrorBox>
      <div className="card-title">
        <h2>Ensayos y programación</h2>
        <span>{total === 1 ? "1 ensayo" : total + " ensayos"}</span>
      </div>
      {staff && selectable.length > 0 && !selected.length && (
        <p className="work-hint">
          Selecciona ensayos para mostrar sus acciones.
        </p>
      )}
      <div
        className={`work-layout ${staff && selected.length > 0 && request.status !== "CLOSED" ? "" : "no-actions"}`}
      >
        <div className="work-table">
          {request.tasks.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    {staff && (
                      <th>
                        <input
                          aria-label="Seleccionar todos"
                          type="checkbox"
                          disabled={!selectable.length}
                          checked={
                            selectable.length > 0 &&
                            selected.length === selectable.length
                          }
                          onChange={(e) =>
                            setSelected(
                              e.target.checked
                                ? selectable.map((t) => t.id)
                                : [],
                            )
                          }
                        />
                      </th>
                    )}
                    <SortHeader column="sample" sort={sort} onSort={setSort}>
                      Muestra / ensayo
                    </SortHeader>
                    {bulk && (
                      <SortHeader
                        column="requester"
                        sort={sort}
                        onSort={setSort}
                      >
                        Solicitante / Empresa
                      </SortHeader>
                    )}
                    <SortHeader column="status" sort={sort} onSort={setSort}>
                      Estado
                    </SortHeader>
                    <SortHeader
                      column="technician"
                      sort={sort}
                      onSort={setSort}
                    >
                      Técnico
                    </SortHeader>
                    <SortHeader column="planned" sort={sort} onSort={setSort}>
                      Programación
                    </SortHeader>
                    <SortHeader column="actual" sort={sort} onSort={setSort}>
                      Inicio / fin real
                    </SortHeader>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((t) => (
                    <tr key={t.id || "sample-" + t.sample_id}>
                      {staff && (
                        <td>
                          {t.row_kind !== "sample_without_assays" && (
                            <input
                              aria-label={`Seleccionar ${t.sample_code} ${t.assay_name || t.name}`}
                              disabled={!t.allowed_actions?.length}
                              type="checkbox"
                              checked={selected.includes(t.id)}
                              onChange={(e) =>
                                setSelected(
                                  e.target.checked
                                    ? [...selected, t.id]
                                    : selected.filter((id) => id !== t.id),
                                )
                              }
                            />
                          )}
                        </td>
                      )}
                      <td>
                        <b>
                          {[t.sample_borehole, t.sample_code]
                            .filter(Boolean)
                            .join(" · ")}
                        </b>
                        {bulk && (
                          <small className="block">
                            {t.request_code} · {t.project_code} · OT:{" "}
                            {t.codigo_ot || "Sin OT"}
                          </small>
                        )}
                        <small className="block">
                          Material: <Badge state={t.condition} />
                        </small>
                        <small className="block">
                          {t.row_kind === "sample_without_assays"
                            ? "Ensayos por definir"
                            : t.assay_name || t.name}
                        </small>
                      </td>
                      {bulk && (
                        <td>
                          <b>{t.requester_name}</b>
                          <small className="block">{t.organization_name}</small>
                        </td>
                      )}
                      <td>
                        <Badge state={t.assay_status || assayStatus(t)} />
                        {t.approved &&
                          t.state === "PENDING" &&
                          !t.quote_ready && (
                            <small className="block approval-note">
                              Falta cotización aprobada
                            </small>
                          )}
                        {t.state_reason && (
                          <div className="assay-state-reason">
                            <strong>
                              {t.state === "CANCELLED"
                                ? "Motivo de cancelación"
                                : "Motivo de observación"}
                            </strong>
                            <span className="comment-text">
                              {t.state_reason}
                            </span>
                            <small>
                              {[
                                t.state_reason_author,
                                t.state_reason_at && fmtDate(t.state_reason_at),
                              ]
                                .filter(Boolean)
                                .join(" · ")}
                            </small>
                          </div>
                        )}
                        {t.row_kind !== "sample_without_assays" && (
                          <AssayReviewState
                            showBadge={false}
                            task={t}
                            request={request}
                            onDone={onDone}
                          />
                        )}
                      </td>
                      <td>{t.technician_name || "Sin asignar"}</td>
                      <td>
                        {fmtDate(t.planned_start)}
                        <small className="block">
                          {fmtDate(t.planned_end)}
                        </small>
                      </td>
                      <td>
                        {fmtDate(t.started_at)}
                        <small className="block">
                          {fmtDate(t.completed_at)}
                        </small>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty>
              {bulk
                ? "No hay ensayos con estos filtros."
                : "Esta solicitud todavía no tiene ensayos."}
            </Empty>
          )}
        </div>
        {staff && selected.length > 0 && request.status !== "CLOSED" && (
          <div className="bulk-panel">
            <b>
              {selected.length === 1
                ? "1 ensayo seleccionado"
                : selected.length + " ensayos seleccionados"}
            </b>
            <div className="form-grid">
              <Field label="Acción" required>
                <select
                  value={effectiveAction}
                  onChange={(e) => setAction(e.target.value)}
                >
                  {[
                    ["assign", "Asignar / programar"],
                    ["cancel", "Cancelar con motivo"],
                    ["resume", "Retomar observado"],
                    ["start", "Iniciar"],
                    ["observe", "Observar"],
                    ["complete", "Completar"],
                  ]
                    .filter(([v]) => actions.includes(v))
                    .map(([v, t]) => (
                      <option key={v} value={v}>
                        {t}
                      </option>
                    ))}
                </select>
              </Field>
              {effectiveAction === "assign" && (
                <Field label="Técnico" required>
                  <select
                    value={tech}
                    onChange={(e) => setTech(e.target.value)}
                  >
                    <option value="">Seleccionar</option>
                    {technicians.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.name}
                      </option>
                    ))}
                  </select>
                </Field>
              )}
            </div>
            {effectiveAction === "assign" && (
              <div className="form-grid">
                <Field label="Inicio previsto">
                  <input
                    type="date"
                    value={start}
                    onChange={(e) => setStart(e.target.value)}
                  />
                </Field>
                <Field label="Fin previsto">
                  <input
                    type="date"
                    value={end}
                    onChange={(e) => setEnd(e.target.value)}
                  />
                </Field>
              </div>
            )}
            <Field
              label="Motivo / nota interna"
              required={["observe", "cancel", "resume"].includes(
                effectiveAction,
              )}
            >
              <input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            </Field>
            {!actions.length && (
              <p role="status">
                La selección combina ensayos sin acciones comunes. Selecciona un
                grupo compatible.
              </p>
            )}
            <Button
              variant="primary"
              busy={busy}
              disabled={!effectiveAction}
              onClick={apply}
            >
              Aplicar a seleccionados
            </Button>
          </div>
        )}
      </div>
    </>
  );
}
