import { assayStatuses, countLabel } from "../services/statuses";
import { useNetworkBusy } from "../services/api";
import { dismissSuccess, useSuccessNotice } from "../services/notices";
import {
  X,
  LoaderCircle,
  Inbox,
  ArrowUpRight,
  ChevronUp,
  ChevronDown,
  ChevronsUpDown,
  CircleAlert,
  CircleCheck,
} from "lucide-react";
import { cloneElement, isValidElement, useId } from "react";
import { createPortal } from "react-dom";
export const labels = {
  CREATED: "Creado",
  PENDING_REVIEW: "Por aprobar",
  PENDING_EXECUTION: "Pendiente Ejecución",
  DRAFT: "Borrador",
  WAITING_ASSAYS: "Pendiente de ensayos",
  SUBMITTED: "En revisión",
  OBSERVED: "Observado",
  APPROVED: "Aprobado",
  REJECTED: "Rechazado",
  CLOSED: "Cerrado",
  PENDING: "Pendiente",
  RUNNING: "En ejecución",
  COMPLETED: "Completado",
  CANCELLED: "Cancelado",
  OK: "Conforme",
  DAMAGED: "Dañado",
  INSUFFICIENT: "Insuficiente",
  NOT_RECEIVED: "No recibida",
  MANAGER: "Jefe / supervisor",
  TECH: "Técnico",
  CLIENT: "Cliente",
  ADMIN: "Administrador",
  QUOTER: "Comercial",
};
export function Badge({ state, children }) {
  return (
    <span className={`badge badge-${state}`}>
      <i />
      {children || labels[state] || state}
    </span>
  );
}
export function Button({ children, variant = "", busy = false, ...props }) {
  return (
    <button
      className={`btn ${variant}`}
      {...props}
      disabled={busy || props.disabled}
    >
      {busy && <LoaderCircle size={16} className="spin" />}
      {children}
    </button>
  );
}
export function Field({ label, children, hint }) {
  const generatedId = useId();
  const id = children?.props?.id || generatedId;
  return (
    <div className="field">
      <label htmlFor={id}>
        <span>{label}</span>
      </label>
      {isValidElement(children) ? cloneElement(children, { id }) : children}
      {hint && <small>{hint}</small>}
    </div>
  );
}
// Column header that toggles the table order; sort = { key, dir }.
export function SortHeader({ column, sort, onSort, className, children }) {
  const active = sort.key === column;
  const Icon = active
    ? sort.dir === "desc"
      ? ChevronDown
      : ChevronUp
    : ChevronsUpDown;
  return (
    <th
      className={className}
      aria-sort={
        active ? (sort.dir === "desc" ? "descending" : "ascending") : undefined
      }
    >
      <button
        type="button"
        className={`sort-button ${active ? "active" : ""}`}
        onClick={() => onSort(column)}
      >
        <span>{children}</span>
        <Icon size={14} aria-hidden="true" />
      </button>
    </th>
  );
}
export function Empty({ children = "Todavía no hay registros." }) {
  return (
    <div className="empty">
      <Inbox size={32} />
      <p>{children}</p>
    </div>
  );
}
// Takes a useErrorNotice() notice. It floats over the page, so it is seen from
// any scroll position and above dialogs; inline keeps it next to its field.
export function ErrorBox({ children: notice, inline = false }) {
  if (!notice) return null;
  if (inline)
    return (
      <small
        key={notice.id}
        role="alert"
        className="cell-error transient-error"
      >
        {notice.message}
      </small>
    );
  return <FloatingNotice notice={notice} onClose={notice.dismiss} />;
}
// Mounted once for the whole application; see notifySuccess().
export function SuccessNotice() {
  const notice = useSuccessNotice();
  return (
    notice && (
      <FloatingNotice success notice={notice} onClose={dismissSuccess} />
    )
  );
}
function FloatingNotice({ notice, onClose, success = false }) {
  const Icon = success ? CircleCheck : CircleAlert;
  return createPortal(
    <div
      key={notice.id}
      role={success ? "status" : "alert"}
      className={`error-box transient-error ${success ? "success-box" : ""}`}
    >
      <Icon size={22} aria-hidden="true" />
      <span>{notice.message}</span>
      <button type="button" aria-label="Cerrar aviso" onClick={onClose}>
        <X size={18} />
      </button>
    </div>,
    document.getElementById("notices"),
  );
}
export function Modal({ title, children, onClose }) {
  return (
    <div
      className="modal-back"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <section
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onKeyDown={(e) => {
          if (e.key === "Escape") onClose();
        }}
      >
        <header>
          <h2>{title}</h2>
          <button className="icon-btn" aria-label="Cerrar" onClick={onClose}>
            <X />
          </button>
        </header>
        {children}
      </section>
    </div>
  );
}
export function PageHead({ eyebrow, title, description, children }) {
  return (
    <div className="page-head">
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      <div className="actions">{children}</div>
    </div>
  );
}
export function CardTitle({ children, aside }) {
  return (
    <div className="card-title">
      <h2>{children}</h2>
      {aside || <ArrowUpRight size={18} />}
    </div>
  );
}
export const fmtDate = (value) =>
  value
    ? new Intl.DateTimeFormat("es-PE", {
        dateStyle: "medium",
        timeZone: "America/Lima",
      }).format(
        new Date(value.length === 10 ? `${value}T12:00:00-05:00` : value),
      )
    : "Sin fecha";

export function Loading({ children = "Cargando…", compact = false }) {
  return (
    <div
      className={`loading-state ${compact ? "compact" : ""}`}
      role="status"
      aria-live="polite"
    >
      <LoaderCircle className="spin" size={20} aria-hidden="true" />
      <span>{children}</span>
    </div>
  );
}
export function NetworkLoading() {
  const busy = useNetworkBusy();
  return busy ? (
    <div className="network-loading">
      <Loading compact>Actualizando información…</Loading>
    </div>
  ) : null;
}
export function RequestBadges({
  request,
  includeRequest = true,
  legacy = false,
}) {
  if (legacy)
    return (
      <div className="status-stack">
        <Badge state={request.status} />
        {request.status === "WAITING_ASSAYS" &&
          request.unapproved_count > 0 && <Badge state="SUBMITTED" />}
        {(request.pending_assays || request.undefined_samples > 0) &&
          request.status !== "WAITING_ASSAYS" && (
            <Badge state="WAITING_ASSAYS">Ensayos pendientes de definir</Badge>
          )}
        {request.status === "APPROVED" && request.unapproved_count > 0 && (
          <Badge state="PENDING">{request.unapproved_count} por aprobar</Badge>
        )}
      </div>
    );
  return (
    <div className="status-stack assay-counts">
      {includeRequest && (
        <Badge
          state={request.status === "DRAFT" ? "DRAFT" : request.request_status}
        />
      )}
      {assayStatuses.map(({ id }) => {
        const n = Number(request.assay_counts?.[id] || 0);
        return n > 0 ? (
          <Badge key={id} state={id}>
            {countLabel(id, n)}
          </Badge>
        ) : null;
      })}
    </div>
  );
}

export function ReceptionBadges({ request }) {
  const conditions = [
    ["NOT_RECEIVED", "sin recibir", "sin recibir"],
    ["OBSERVED", "observada", "observadas"],
    ["DAMAGED", "dañada", "dañadas"],
    ["INSUFFICIENT", "insuficiente", "insuficientes"],
  ];
  return (
    <div className="status-stack">
      {conditions.map(([state, singular, plural]) => {
        const n = Number(request.reception_counts?.[state] || 0);
        return n > 0 ? (
          <Badge key={state} state={state}>
            {n} {n === 1 ? singular : plural}
          </Badge>
        ) : null;
      })}
      {!request.codigo_ot && <Badge state="NOT_RECEIVED">Sin OT</Badge>}
    </div>
  );
}

export function ClearFilters({ setParams, onClear }) {
  return (
    <Button
      type="button"
      onClick={() => {
        setParams(new URLSearchParams(), { replace: true });
        onClear();
      }}
    >
      Borrar filtros
    </Button>
  );
}
