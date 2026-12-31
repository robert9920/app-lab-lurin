import { useState } from "react";
import useErrorNotice from "../hooks/useErrorNotice";
import { api, messageOf } from "../services/api";
import { notifySuccess } from "../services/notices";
import { Badge, Button, ErrorBox } from "./ui";

export default function AssayReviewState({
  task,
  request,
  onDone,
  showBadge = true,
}) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useErrorNotice();
  async function resubmit() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(
        `/requests/${request.id}/assays/resubmit`,
        { version: request.version, task_ids: [task.id] },
      );
      onDone(data);
      notifySuccess("Ensayo solicitado nuevamente.");
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }
  async function withdraw() {
    if (busy || !window.confirm("¿Retirar este ensayo de la solicitud?"))
      return;
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(
        `/requests/${request.id}/assays/${task.id}/withdraw`,
        { version: request.version },
      );
      onDone(data);
      notifySuccess("Ensayo retirado de la solicitud.");
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }
  if (task.approved || task.state === "CANCELLED") return null;
  return (
    <div className="assay-review-state">
      {task.review_status === "REJECTED" ? (
        <>
          {showBadge && <Badge state="REJECTED">Ensayo rechazado</Badge>}
          {task.review_reason && (
            <small className="block">Motivo: {task.review_reason}</small>
          )}
        </>
      ) : (
        showBadge && <small className="approval-note">Por aprobar</small>
      )}
      {task.can_resubmit && (
        <Button type="button" busy={busy} onClick={resubmit}>
          Volver a solicitar
        </Button>
      )}
      {task.can_withdraw && request && onDone && (
        <Button type="button" busy={busy} onClick={withdraw}>
          Retirar ensayo
        </Button>
      )}
      <ErrorBox>{error}</ErrorBox>
    </div>
  );
}
