import { useState } from "react";
import useErrorNotice from "../hooks/useErrorNotice";
import { api, messageOf } from "../services/api";
import { notifySuccess } from "../services/notices";
import { Modal, Button, ErrorBox, RequiredMark } from "./ui";

export default function AssaysReview({ request, onDone, onClose }) {
  const tasks = request.tasks.filter((t) => t.can_review);
  const [decisions, setDecisions] = useState({}),
    [attempted, setAttempted] = useState(false),
    [busy, setBusy] = useState(false);
  const [error, setError] = useErrorNotice();
  const [checked, setChecked] = useState([]);
  const [commonReason, setCommonReason] = useState("");
  function applyGroup(decision) {
    setDecisions((old) => ({
      ...old,
      ...Object.fromEntries(
        checked.map((id) => [
          id,
          { decision, reason: decision === "REJECTED" ? commonReason : "" },
        ]),
      ),
    }));
  }
  function update(id, key, value) {
    setDecisions((old) => ({ ...old, [id]: { ...old[id], [key]: value } }));
  }
  const selected = tasks.filter((t) => decisions[t.id]?.decision);
  async function save(e) {
    e.preventDefault();
    if (busy || !selected.length) return;
    setAttempted(true);
    if (
      selected.some(
        (t) =>
          decisions[t.id].decision === "REJECTED" &&
          !decisions[t.id].reason?.trim(),
      )
    ) {
      setError("Indica el motivo de cada ensayo que rechazas.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(`/requests/${request.id}/assays/review`, {
        version: request.version,
        decisions: selected.map((t) => ({
          task_id: t.id,
          decision: decisions[t.id].decision,
          reason: decisions[t.id].reason || "",
        })),
      });
      onDone(data);
      notifySuccess("Decisiones guardadas.");
      onClose();
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal title="Revisar ensayos" onClose={() => !busy && onClose()}>
      <form className="review-form" noValidate onSubmit={save}>
        <p>
          Elige una decisión para cada ensayo que quieras revisar. Los demás
          seguirán pendientes.
        </p>
        <ErrorBox>{error}</ErrorBox>
        <div className="actions review-bulk">
          <label>
            Motivo común de rechazo
            <input
              value={commonReason}
              maxLength={3000}
              onChange={(e) => setCommonReason(e.target.value)}
            />
          </label>
          <Button
            type="button"
            disabled={busy || !checked.length}
            onClick={() => applyGroup("APPROVED")}
          >
            Aprobar seleccionados
          </Button>
          <Button
            type="button"
            disabled={busy || !checked.length}
            onClick={() => applyGroup("REJECTED")}
          >
            Rechazar seleccionados
          </Button>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>
                  <input
                    aria-label="Seleccionar todos los ensayos"
                    type="checkbox"
                    checked={
                      tasks.length > 0 && tasks.length === checked.length
                    }
                    onChange={(e) =>
                      setChecked(e.target.checked ? tasks.map((t) => t.id) : [])
                    }
                  />
                </th>
                <th>Muestra / ensayo</th>
                <th>Decisión</th>
                <th>Motivo</th>
              </tr>
            </thead>
            <tbody>
              {tasks.map((t) => (
                <tr key={t.id}>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`Seleccionar ${t.sample_code} · ${t.name || t.assay_name}`}
                      checked={checked.includes(t.id)}
                      onChange={(e) =>
                        setChecked((old) =>
                          e.target.checked
                            ? [...old, t.id]
                            : old.filter((id) => id !== t.id),
                        )
                      }
                    />
                  </td>
                  <td>
                    <b>
                      {[t.sample_borehole, t.sample_code]
                        .filter(Boolean)
                        .join(" · ")}
                    </b>
                    <small className="block">{t.name || t.assay_name}</small>
                  </td>
                  <td>
                    <select
                      disabled={busy}
                      aria-label={`Decisión · ${t.sample_code} · ${t.name || t.assay_name}`}
                      value={decisions[t.id]?.decision || ""}
                      onChange={(e) => update(t.id, "decision", e.target.value)}
                    >
                      <option value="">Sin decisión</option>
                      <option value="APPROVED">Aprobar</option>
                      <option value="REJECTED">Rechazar</option>
                    </select>
                  </td>
                  <td>
                    <div className="marked-control">
                      <textarea
                        aria-required={decisions[t.id]?.decision === "REJECTED"}
                        disabled={busy || !decisions[t.id]?.decision}
                        aria-invalid={
                          attempted &&
                          decisions[t.id]?.decision === "REJECTED" &&
                          !decisions[t.id]?.reason?.trim()
                        }
                        aria-label={`Motivo · ${t.sample_code} · ${t.name || t.assay_name}`}
                        maxLength={3000}
                        placeholder={
                          decisions[t.id]?.decision === "REJECTED"
                            ? "Obligatorio al rechazar"
                            : ""
                        }
                        value={decisions[t.id]?.reason || ""}
                        onChange={(e) => update(t.id, "reason", e.target.value)}
                      />{" "}
                      {decisions[t.id]?.decision === "REJECTED" && (
                        <RequiredMark />
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="form-actions">
          <Button type="button" disabled={busy} onClick={onClose}>
            Cancelar
          </Button>
          <Button
            type="submit"
            variant="primary"
            busy={busy}
            disabled={!selected.length}
          >
            Guardar decisiones ({selected.length})
          </Button>
        </div>
      </form>
    </Modal>
  );
}
