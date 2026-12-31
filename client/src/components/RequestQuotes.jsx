import { useState } from "react";
import { Link } from "react-router-dom";
import useErrorNotice from "../hooks/useErrorNotice";
import { api, fetchPdf, messageOf } from "../services/api";
import { notifySuccess } from "../services/notices";
import { limaToday, money } from "../services/quotes";
import { quoteLabels } from "../services/statuses";
import { Badge, Button, Empty, ErrorBox, Field, fmtDate } from "./ui";

export function QuoteBadge({ status }) {
  return <Badge state={"QUOTE_" + status}>{quoteLabels[status]}</Badge>;
}

const pendingText = (n) =>
  n === 1
    ? "1 ensayo aprobado espera una cotización aceptada por el cliente para iniciarse."
    : n +
      " ensayos aprobados esperan una cotización aceptada por el cliente para iniciarse.";

// Quote documents for the author and Comercial; the laboratory only receives the state.
export default function RequestQuotes({ request, commercial, onDone }) {
  const [error, setError] = useErrorNotice();
  const [busy, setBusy] = useState("");
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const { quote } = request;
  const path = "/requests/" + request.id + "/quotes/";
  async function open(row, kind) {
    const name = quote.code + "-R" + row.revision;
    try {
      if (kind === "evidence")
        await fetchPdf(
          path + row.id + "/evidence",
          "aprobacion-" + name,
          false,
          null,
        );
      else
        await fetchPdf(
          path + row.id + "/download" + (kind === "view" ? "?inline=true" : ""),
          name + ".pdf",
          kind === "view",
        );
    } catch (e) {
      setError(messageOf(e));
    }
  }
  async function decide(row, decision) {
    if (
      decision === "APPROVED" &&
      !window.confirm(
        "¿Aprobar la cotización " +
          quote.code +
          " R" +
          row.revision +
          " por " +
          money(row.total) +
          "? El laboratorio podrá iniciar sus ensayos.",
      )
    )
      return;
    setBusy(decision);
    setError("");
    try {
      const { data } = await api.post(path + row.id + "/decision", {
        sha256: row.sha256,
        decision,
        reason: decision === "REJECTED" ? reason : "",
      });
      setRejecting(false);
      setReason("");
      onDone(data);
      notifySuccess(
        `Cotización ${quote.code} ${decision === "APPROVED" ? "aprobada" : "rechazada"}.`,
      );
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy("");
    }
  }
  const revisions = quote.revisions || [];
  return (
    <>
      <div className="summary-heading">
        <h2>Cotizaciones</h2>
        {commercial && quote.id && (
          <Link className="btn" to={"/quotes/" + quote.id}>
            Gestionar cotización
          </Link>
        )}
      </div>
      <ErrorBox>{error}</ErrorBox>
      {quote.waiting_assays > 0 && (
        <p className="notice-line">{pendingText(quote.waiting_assays)}</p>
      )}
      {!quote.revisions && quote.status && (
        <p>
          Revisión R{quote.revision}: <QuoteBadge status={quote.status} />{" "}
          {quote.decided_at && fmtDate(quote.decided_at)}
        </p>
      )}
      {!quote.status && (
        <Empty>
          {commercial
            ? "Esta solicitud todavía no tiene cotización. Se emite desde Cotizaciones."
            : "Todavía no hay cotizaciones para esta solicitud."}
        </Empty>
      )}
      {revisions.map((row, index) => (
        <article className="quote-card" key={row.id}>
          <div className="quote-card-head">
            <b>
              {quote.code} · R{row.revision}
            </b>
            <QuoteBadge status={row.approval_status} />
            {row.approval_status === "PENDING" &&
              row.valid_until < limaToday() && (
                <Badge state="OBSERVED">Vencida</Badge>
              )}
          </div>
          <dl className="quote-summary">
            {[
              ["Emisión", fmtDate(row.issue_date)],
              ["Vigencia hasta", fmtDate(row.valid_until)],
              ["Ensayos incluidos", row.assay_count],
              ["Total (con IGV)", money(row.total)],
            ].map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          {row.decided_at && (
            <p className="muted">
              {row.approval_status === "APPROVED"
                ? row.decision_origin === "COMMERCIAL"
                  ? "Aprobación del cliente registrada por "
                  : "Aprobada por "
                : "Rechazada por "}
              {row.decided_by} · {fmtDate(row.decided_at)}
            </p>
          )}
          {row.decision_reason && (
            <p className="comment-text">Motivo: {row.decision_reason}</p>
          )}
          <div className="quote-actions">
            <Button onClick={() => open(row, "view")}>Ver PDF</Button>
            <Button onClick={() => open(row, "download")}>Descargar PDF</Button>
            {row.has_evidence && (
              <Button onClick={() => open(row, "evidence")}>
                Descargar evidencia
              </Button>
            )}
            {index === 0 && quote.can_decide && !rejecting && (
              <>
                <Button
                  variant="primary"
                  busy={busy === "APPROVED"}
                  disabled={!!busy}
                  onClick={() => decide(row, "APPROVED")}
                >
                  Aprobar cotización
                </Button>
                <Button disabled={!!busy} onClick={() => setRejecting(true)}>
                  Rechazar
                </Button>
              </>
            )}
          </div>
          {index === 0 && quote.can_decide && rejecting && (
            <form
              className="quote-reject"
              onSubmit={(e) => {
                e.preventDefault();
                decide(row, "REJECTED");
              }}
            >
              <Field label="Motivo del rechazo">
                <textarea
                  required
                  autoFocus
                  maxLength={3000}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </Field>
              <div className="quote-actions">
                <Button
                  type="button"
                  disabled={!!busy}
                  onClick={() => setRejecting(false)}
                >
                  Volver
                </Button>
                <Button
                  variant="primary"
                  busy={busy === "REJECTED"}
                  disabled={!reason.trim()}
                >
                  Confirmar rechazo
                </Button>
              </div>
            </form>
          )}
        </article>
      ))}
    </>
  );
}
