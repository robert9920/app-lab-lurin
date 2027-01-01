import { useEffect, useRef, useState } from "react";
import {
  Link,
  Route,
  Routes,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import {
  Button,
  Empty,
  ErrorBox,
  Field,
  FilterPanel,
  RequiredMark,
  Loading,
  PageHead,
  BackLink,
  SortHeader,
} from "../components/ui";
import FilterInput, { DateFilters } from "../components/FilterInput";
import SearchSelect from "../components/SearchSelect";
import { api, fetchPdf, messageOf, peekRead } from "../services/api";
import { notifySuccess } from "../services/notices";
import { quoteStatuses } from "../services/statuses";
import { acceptedIn, groupSelection, money } from "../services/quotes";
import { QuoteBadge } from "../components/RequestQuotes";
import FilePicker from "../components/FilePicker";
import { knownMethod } from "../services/assaySelection";
import useErrorNotice from "../hooks/useErrorNotice";
import { useLocalSort, useUrlSort } from "../hooks/useSort";
import { sortRows } from "../services/sorting";

const url = "/quotes";
const dateLabel = (day) =>
  day ? day.slice(0, 10).split("-").reverse().join("/") : "—";
const limaTime = new Intl.DateTimeFormat("es-PE", {
  timeZone: "America/Lima",
  dateStyle: "short",
  timeStyle: "short",
});
const editedLabel = (row) =>
  row.edited_by_name
    ? "Editada por " +
      row.edited_by_name +
      " · " +
      limaTime.format(new Date(row.edited_at))
    : "";
const nameForPdf = (code, revision) => code + "-R" + revision + ".pdf";
const pdfPath = (id, document) =>
  url + "/" + id + "/revisions/" + document + "/download";

// The history list reuses the shared read cache: a previous result is shown at
// once and refreshed in the background, like the other listings.
function useQuoteData(path, params, setError, reload = 0) {
  const query = new URLSearchParams(
    Object.entries(JSON.parse(params)).filter(([, value]) => value !== ""),
  ).toString();
  const endpoint = query ? path + "?" + query : path;
  const [data, setData] = useState(() => peekRead(endpoint) || null);
  const [loading, setLoading] = useState(() => !peekRead(endpoint));
  useEffect(() => {
    let live = true;
    const cached = peekRead(endpoint);
    setData(cached || null);
    setLoading(!cached);
    setError("");
    api
      .get(endpoint)
      .then(({ data: result }) => {
        if (live) setData(result);
      })
      .catch((error) => {
        if (live) setError(messageOf(error));
      })
      .finally(() => {
        if (live) setLoading(false);
      });
    return () => {
      live = false;
    };
  }, [endpoint, setError, reload]);
  return { data, loading };
}

function Panels({ children }) {
  return <div className="quote-panels">{children}</div>;
}

const quoteFilters = [
  "q",
  "customer",
  "contact",
  "approval_status",
  "created_from",
  "created_to",
];
const assays = (n) => n + (n === 1 ? " ensayo" : " ensayos");

function History() {
  const [params, setParams] = useSearchParams();
  const page = Math.max(1, Number(params.get("page")) || 1);
  function filter(key, value) {
    const next = new URLSearchParams(params);
    value ? next.set(key, value) : next.delete(key);
    next.delete("page");
    setParams(next, { replace: true });
  }
  const [error, setError] = useErrorNotice();
  const filters = Object.fromEntries(
    quoteFilters.map((key) => [key, params.get(key) || ""]),
  );
  const [sort, setSort] = useUrlSort();
  const { data, loading } = useQuoteData(
    url,
    JSON.stringify({
      ...filters,
      page,
      limit: 30,
      ...(sort.key ? { sort: sort.key, dir: sort.dir } : {}),
    }),
    setError,
  );
  const goToPage = (n) => {
    const next = new URLSearchParams(params);
    next.set("page", n);
    setParams(next);
  };
  const from = url + (params.size ? "?" + params : "");
  const requestLink = (row, tab) =>
    "/requests/" + row.request_id + "?" + new URLSearchParams({ tab, from });
  async function download(row) {
    try {
      await fetchPdf(
        pdfPath(row.id, row.document_id),
        nameForPdf(row.code, row.revision),
      );
    } catch (e) {
      setError(messageOf(e));
    }
  }
  return (
    <>
      <PageHead
        eyebrow="GESTIÓN COMERCIAL"
        title="Cotizaciones"
        description="Revisa, emite y sigue la aprobación de cada cotización."
      >
        <div className="quote-actions">
          <Link className="btn" to="rules">
            Reglas
          </Link>
          <Link className="btn primary" to="new">
            Nueva cotización
          </Link>
        </div>
      </PageHead>
      <ErrorBox>{error}</ErrorBox>
      <div className="listing-layout">
        <FilterPanel params={params} setParams={setParams} columns={6}>
          <Field label="Buscar por código">
            <FilterInput
              placeholder="Cotización o solicitud"
              maxLength={150}
              value={filters.q}
              onChange={(value) => filter("q", value)}
            />
          </Field>
          {[
            ["customer", "Cliente"],
            ["contact", "Persona de contacto"],
          ].map(([key, label]) => (
            <Field key={key} label={label}>
              <SearchSelect
                value={filters[key]}
                onChange={(value) => filter(key, value)}
                remote={"/quotes/filter-options?kind=" + key}
              />
            </Field>
          ))}
          <Field label="Estado">
            <SearchSelect
              multiple
              value={filters.approval_status}
              onChange={(value) => filter("approval_status", value)}
              options={quoteStatuses}
            />
          </Field>
          <DateFilters params={params} filter={filter} label="Emitida" />
        </FilterPanel>
        <section className="card results-panel" aria-busy={loading}>
          {loading ? (
            <Loading>Cargando cotizaciones…</Loading>
          ) : (
            data &&
            (data.items.length ? (
              <>
                <div className="table-scroll">
                  <table className="quote-history-table">
                    <thead>
                      <tr>
                        {[
                          ["request", "Solicitud"],
                          ["code", "Cotización"],
                          ["status", "Estado"],
                          ["customer", "Cliente"],
                          ["creator", "Cotizador"],
                          ["issued", "Emisión"],
                          ["valid_until", "Vigencia hasta"],
                          ["total", "Total"],
                        ].map(([key, label]) => (
                          <SortHeader
                            key={key}
                            column={key}
                            sort={sort}
                            onSort={setSort}
                          >
                            {label}
                          </SortHeader>
                        ))}
                        <th className="quote-action-cell">Acciones</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.items.map((row) => (
                        <tr key={row.id || row.request_id}>
                          <td>
                            {row.request_id ? (
                              <Link
                                className="table-link"
                                to={requestLink(row, "summary")}
                              >
                                <b>{row.request_code}</b>
                              </Link>
                            ) : (
                              "Directa"
                            )}
                          </td>
                          <td>
                            {row.id ? (
                              <>
                                <strong>{row.code}</strong>
                                <small className="block">
                                  Rev. {row.revision}
                                </small>
                              </>
                            ) : (
                              "Sin cotización"
                            )}
                          </td>
                          <td>
                            <QuoteBadge status={row.approval_status} />
                            {row.review_count > 0 && (
                              <small className="block approval-note">
                                {assays(row.review_count)} por revisar
                              </small>
                            )}
                            {row.unquoted_count > 0 && (
                              <small className="block approval-note">
                                {assays(row.unquoted_count)}{" "}
                                {row.id ? "por añadir" : "por cotizar"}
                              </small>
                            )}
                          </td>
                          <td>
                            {row.customer}
                            {row.contact && (
                              <small className="block">{row.contact}</small>
                            )}
                          </td>
                          <td>{row.creator_name || "—"}</td>
                          <td>{dateLabel(row.issue_date)}</td>
                          <td>{dateLabel(row.valid_until)}</td>
                          <td>{row.id ? money(row.total) : "—"}</td>
                          <td className="quote-action-cell">
                            <div className="quote-actions">
                              {row.review_count > 0 && (
                                <Link
                                  className="btn"
                                  to={requestLink(row, "summary")}
                                >
                                  Revisar ensayos
                                </Link>
                              )}
                              {!row.id && row.unquoted_count > 0 && (
                                <Link
                                  className="btn primary"
                                  to={"new?request=" + row.request_id}
                                >
                                  Crear cotización
                                </Link>
                              )}
                              {row.id && (
                                <>
                                  <Link className="btn" to={row.id}>
                                    Ver historial
                                  </Link>
                                  <Button onClick={() => download(row)}>
                                    Descargar PDF
                                  </Button>
                                </>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <nav className="pager" aria-label="Paginación de cotizaciones">
                  <span>
                    {data.total} {data.total === 1 ? "registro" : "registros"} ·
                    Página {page}
                  </span>
                  <Button
                    disabled={page === 1}
                    onClick={() => goToPage(page - 1)}
                  >
                    Anterior
                  </Button>
                  <Button
                    disabled={page * data.limit >= data.total}
                    onClick={() => goToPage(page + 1)}
                  >
                    Siguiente
                  </Button>
                </nav>
              </>
            ) : (
              <Empty>No hay cotizaciones con estos filtros.</Empty>
            ))
          )}
        </section>
      </div>
    </>
  );
}

const revisionColumns = {
  revision: { value: (r) => r.revision, type: "number" },
  customer: { value: (r) => r.customer },
  issued: { value: (r) => r.issue_date, type: "date" },
  issuer: { value: (r) => r.issuer_name },
  total: { value: (r) => r.total, type: "number" },
  status: { value: (r) => r.approval_status },
};

// Comercial registers an acceptance received outside the application, always with its evidence.
function ApprovalForm({ quote, revision, onDone }) {
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useErrorNotice();
  async function save(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.put(
        url + "/" + quote.id + "/revisions/" + revision.id + "/approval",
        file,
        {
          headers: {
            "Content-Type": file.type,
            "X-Quote-Sha256": revision.sha256,
          },
        },
      );
      notifySuccess(`Aprobación de ${quote.code} registrada.`);
      onDone();
    } catch (e) {
      setError(messageOf(e));
      setBusy(false);
    }
  }
  return (
    <section className="card form-card">
      <h2>Registrar aprobación del cliente</h2>
      <p className="muted">
        El cliente puede aprobar la revisión R{revision.revision} desde su
        solicitud. Si la aceptó por otro medio, adjunta la evidencia: PDF (hasta
        20 MB) o imagen JPEG, PNG o WebP (hasta 10 MB).
      </p>
      <ErrorBox>{error}</ErrorBox>
      <form className="custody-file" onSubmit={save}>
        <Field label="Evidencia" required>
          <FilePicker
            accept="application/pdf,image/jpeg,image/png,image/webp"
            file={file}
            onSelect={setFile}
          />
        </Field>
        {file && <strong>{file.name}</strong>}
        <Button variant="primary" busy={busy} disabled={!file}>
          Registrar aprobación
        </Button>
      </form>
    </section>
  );
}

function Detail() {
  const { id } = useParams();
  const [error, setError] = useErrorNotice();
  const [reload, setReload] = useState(0);
  const { data, loading } = useQuoteData(
    url + "/" + id,
    "{}",
    setError,
    reload,
  );
  const [sort, setSort] = useLocalSort();
  const latest = data
    ? Math.max(0, ...data.revisions.map((row) => row.revision))
    : 0;
  async function download(row) {
    try {
      await fetchPdf(pdfPath(id, row.id), nameForPdf(data.code, row.revision));
    } catch (e) {
      setError(messageOf(e));
    }
  }
  async function evidence(row) {
    try {
      await fetchPdf(
        "/requests/" + data.request_id + "/quotes/" + row.id + "/evidence",
        "aprobacion-" + data.code + "-R" + row.revision,
        false,
        null,
      );
    } catch (e) {
      setError(messageOf(e));
    }
  }
  return (
    <>
      <BackLink to={url}>Cotizaciones</BackLink>
      <PageHead
        eyebrow="GESTIÓN COMERCIAL"
        title={data?.code || "Historial de cotización"}
        description={
          data && !data.request_id ? "Cotización directa" : undefined
        }
      >
        {data?.request_id && (
          <Link
            className="btn"
            to={"/requests/" + data.request_id + "?from=" + url}
          >
            Solicitud {data.request_code}
          </Link>
        )}
        {data?.latest && data.can_revise && (
          <Link className="btn primary" to="revise">
            Nueva revisión
          </Link>
        )}
      </PageHead>
      <ErrorBox>{error}</ErrorBox>
      {loading ? (
        <Loading>Cargando revisiones…</Loading>
      ) : (
        data && (
          <Panels>
            <section className="card form-card">
              <h2>Revisiones emitidas</h2>
              <div className="table-scroll rounded-table">
                <table className="quote-history-table">
                  <thead>
                    <tr>
                      {[
                        ["revision", "Revisión"],
                        ["customer", "Cliente"],
                        ["issued", "Fecha de emisión"],
                        ["issuer", "Emitió"],
                        ["total", "Total"],
                        ["status", "Estado"],
                      ].map(([key, label]) => (
                        <SortHeader
                          key={key}
                          column={key}
                          sort={sort}
                          onSort={setSort}
                        >
                          {label}
                        </SortHeader>
                      ))}
                      <th className="quote-action-cell">Acciones</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sortRows(data.revisions, sort, revisionColumns).map(
                      (row) => (
                        <tr key={row.id}>
                          <td>R{row.revision}</td>
                          <td>{row.customer}</td>
                          <td>{dateLabel(row.issue_date)}</td>
                          <td>
                            {row.issuer_name}
                            {row.edited_by_name && (
                              <small className="block">
                                {editedLabel(row)}
                              </small>
                            )}
                          </td>
                          <td>{money(row.total)}</td>
                          <td>
                            <QuoteBadge status={row.approval_status} />
                            {row.decided_at && (
                              <small className="block">
                                {row.decided_by} ·{" "}
                                {limaTime.format(new Date(row.decided_at))}
                              </small>
                            )}
                            {row.decision_reason && (
                              <small className="block comment-text">
                                Motivo: {row.decision_reason}
                              </small>
                            )}
                          </td>
                          <td className="quote-action-cell">
                            <div className="quote-actions">
                              {data.can_edit && row.revision === latest && (
                                <Link
                                  className="btn"
                                  to={"revisions/" + row.id + "/edit"}
                                >
                                  Editar
                                </Link>
                              )}
                              <Button onClick={() => download(row)}>
                                Descargar PDF
                              </Button>
                              {row.has_evidence && (
                                <Button onClick={() => evidence(row)}>
                                  Evidencia
                                </Button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ),
                    )}
                  </tbody>
                </table>
              </div>
            </section>
            {data.can_record_approval && (
              <ApprovalForm
                key={data.revisions[0].id}
                quote={data}
                revision={data.revisions[0]}
                onDone={() => setReload((n) => n + 1)}
              />
            )}
            {data.latest?.exception_reason && (
              <section className="card form-card">
                <h2>Motivo de excepción de la última revisión</h2>
                <p className="comment-text">{data.latest.exception_reason}</p>
              </section>
            )}
          </Panels>
        )
      )}
    </>
  );
}

const rulesFields = [
  ["vigencia_dias", "Vigencia de la oferta (días calendario)", "int"],
  ["pago_dias", "Pago del saldo (días calendario)", "int"],
  ["custodia_dias", "Custodia de muestras (días calendario)", "int"],
  ["igv", "IGV (%)", "percent"],
  ["anticipo", "Anticipo (%)", "percent"],
  ["descuento_maximo", "Descuento máximo sin aprobación (%)", "percent"],
  ["dias_muestra_adicional", "Días por muestra adicional", "decimal"],
  ["margen_externo", "Margen sobre el costo del proveedor (%)", "percent"],
  ["muestras_preparacion", "Muestras por servicio de preparación", "int"],
  ["muestras_eliminacion", "Muestras por servicio de eliminación", "int"],
  ["prefijo", "Prefijo del correlativo", "text"],
  ["ultimo_correlativo", "Último correlativo emitido", "int"],
  ["version_tarifario", "Versión del tarifario", "text"],
];
const fractionText = (value) => (Number(value) / 100).toFixed(4);
const percentage = (value) => String(Number((Number(value) * 100).toFixed(2)));

function Rules() {
  const [error, setError] = useErrorNotice();
  const { data, loading } = useQuoteData(url + "/rules", "{}", setError);
  if (loading) return <Loading>Cargando reglas…</Loading>;
  return (
    <>
      <BackLink to={url}>Cotizaciones</BackLink>
      <PageHead
        eyebrow="GESTIÓN COMERCIAL"
        title="Reglas de cotización"
        description="Se aplican a las próximas emisiones."
      />
      <ErrorBox>{error}</ErrorBox>
      {data && <RulesForm data={data} />}
    </>
  );
}

function editableRules(data) {
  return {
    ...Object.fromEntries(
      rulesFields.map(([k, , type]) => [
        k,
        type === "percent" ? percentage(data[k]) : String(data[k]),
      ]),
    ),
    version: data.version,
  };
}

function RulesForm({ data }) {
  const [form, setForm] = useState(() => editableRules(data));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useErrorNotice();
  function change(key, value) {
    setForm((f) => ({ ...f, [key]: value }));
  }
  async function save(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const payload = { ...form };
      for (const [k, , type] of rulesFields) {
        if (type === "percent") payload[k] = fractionText(form[k]);
        if (type === "int") payload[k] = Number(form[k]);
      }
      const response = await api.put(url + "/rules", payload);
      setForm(editableRules(response.data));
      notifySuccess("Reglas guardadas.");
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="card form-card quote-rules-form" onSubmit={save}>
      <ErrorBox>{error}</ErrorBox>
      <div className="quote-fields">
        {rulesFields.map(([k, label, type]) => (
          <Field label={label} key={k}>
            <input
              required
              type={type === "text" ? "text" : "number"}
              value={form[k]}
              min={type === "text" ? undefined : "0"}
              step={type === "int" ? "1" : "0.01"}
              maxLength={type === "text" ? 60 : undefined}
              onChange={(e) =>
                change(
                  k,
                  k === "prefijo"
                    ? e.target.value.toUpperCase()
                    : e.target.value,
                )
              }
            />
          </Field>
        ))}
      </div>
      <div className="form-actions">
        <Button variant="primary" type="submit" busy={busy}>
          Guardar reglas
        </Button>
      </div>
    </form>
  );
}

function NewQuote() {
  const [params] = useSearchParams();
  const requested = params.get("request") || "";
  const [mode, setMode] = useState(requested ? "request" : "direct");
  const [request, setRequest] = useState(requested);
  const [prepared, setPrepared] = useState(null);
  const [catalog, setCatalog] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useErrorNotice();
  const opened = useRef(false);
  useEffect(() => {
    // From the list the request is already chosen, so the editor opens at once.
    if (!requested || opened.current) return;
    opened.current = true;
    prepare();
  });
  async function prepare() {
    setBusy(true);
    try {
      const [prepared, tariff] = await Promise.all([
        api.get(url + "/prepare", {
          params: mode === "request" ? { request_id: request } : {},
        }),
        api.get(url + "/catalog"),
      ]);
      setPrepared(prepared.data);
      setCatalog(tariff.data);
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }
  if (prepared) return <Editor prepared={prepared} catalog={catalog} />;
  return (
    <>
      <BackLink to={url}>Cotizaciones</BackLink>
      <PageHead eyebrow="GESTIÓN COMERCIAL" title="Nueva cotización" />
      <section className="card form-card">
        <ErrorBox>{error}</ErrorBox>
        <div className="quote-fields">
          <Field label="Origen" required>
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value)}
              disabled={busy}
            >
              <option value="direct">Cotización directa</option>
              <option value="request">Desde una solicitud</option>
            </select>
          </Field>
          {mode === "request" && (
            <Field label="Solicitud con ensayos aprobados" required>
              <SearchSelect
                value={request}
                onChange={setRequest}
                remote="/quotes/requests?scope=quotes"
                placeholder="Buscar por código, empresa o proyecto"
                disabled={busy}
              />
            </Field>
          )}
        </div>
        <div className="form-actions">
          <Button
            variant="primary"
            busy={busy}
            disabled={mode === "request" && !request}
            onClick={prepare}
          >
            Continuar
          </Button>
        </div>
      </section>
    </>
  );
}

// Loads the latest revision into the editor: as a new revision, or (with did) to replace it.
function Revise() {
  const { id, did } = useParams();
  const [editor, setEditor] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useErrorNotice();
  useEffect(() => {
    const abort = new AbortController();
    const options = { signal: abort.signal };
    async function load() {
      try {
        const { data: quote } = await api.get(url + "/" + id, options);
        const [prepared, tariff] = await Promise.all([
          api.get(url + "/prepare", {
            ...options,
            params: { request_id: quote.request_id },
          }),
          api.get(url + "/catalog", options),
        ]);
        if (abort.signal.aborted) return;
        const target = did
          ? quote.revisions.find((row) => row.id === did)
          : null;
        if (did && target?.revision !== quote.latest_revision)
          throw new Error(
            "Solo se puede editar la última revisión. Vuelve al historial.",
          );
        const old = quote.latest.input;
        const approved = new Set(
          prepared.data.approved_groups.flatMap((group) =>
            group.tasks.map((t) => t.id),
          ),
        );
        const allowedCatalog = new Set(
          tariff.data
            .filter((x) => !quote.request_id || x.service_code)
            .map((x) => x.id),
        );
        const lines = old.lines.flatMap((line) => {
          if (line.source === "CATALOG")
            return allowedCatalog.has(line.catalog_id) ? [line] : [];
          if (line.source !== "APPROVED") return [line];
          const task_ids = line.task_ids.filter((tid) => approved.has(tid));
          return task_ids.length ? [{ ...line, task_ids }] : [];
        });
        setEditor({
          catalog: tariff.data,
          prepared: {
            ...prepared.data,
            quote_id: quote.id,
            quote_code: quote.code,
            previous_revision: quote.latest_revision,
            ...(target
              ? {
                  revision_id: target.id,
                  replace_sha256: target.sha256,
                  // An edit keeps the stored header, including date and author.
                  header: { ...old.header },
                }
              : {
                  header: {
                    ...old.header,
                    issue_date: prepared.data.header.issue_date,
                    sample_count: quote.request_id
                      ? null
                      : old.header.sample_count,
                    prepared_by: prepared.data.header.prepared_by,
                  },
                }),
            lines,
          },
        });
      } catch (e) {
        if (!abort.signal.aborted)
          setError(e.response ? messageOf(e) : e.message);
      } finally {
        if (!abort.signal.aborted) setLoading(false);
      }
    }
    load();
    return () => abort.abort();
  }, [id, did, setError]);
  if (loading) return <Loading>Cargando datos de la revisión…</Loading>;
  if (!editor)
    return (
      <>
        <BackLink to={url + "/" + id}>Historial</BackLink>
        <ErrorBox>{error}</ErrorBox>
        <Empty>No se pudieron cargar los datos de la revisión.</Empty>
      </>
    );
  return <Editor {...editor} />;
}

const headerFields = [
  ["customer", "Cliente", "text", 200],
  ["tax_id", "RUC del cliente", "text", 30],
  ["contact", "Atención", "text", 200],
  ["job_title", "Cargo", "text", 150],
  ["email", "Correo", "email", 254],
  ["reference", "Proyecto / referencia", "text", 250],
  ["customer_request", "Solicitud del cliente", "text", 150],
  ["prepared_by", "Elaborado por", "text", 200],
  ["approved_by", "Aprobado por", "text", 200],
  ["issue_date", "Fecha de emisión", "date"],
];
const localLine = (input) => ({ ...input, key: crypto.randomUUID() });
function editableLine(line) {
  return localLine({
    ...line,
    discount_pct: percentage(line.discount || 0),
    task_ids: line.task_ids || [],
  });
}

function quotePayload(prepared, header, lines) {
  return {
    request_id: prepared.request_id,
    quote_id: prepared.quote_id,
    previous_revision: prepared.previous_revision,
    ...(prepared.replace_sha256
      ? { replace_sha256: prepared.replace_sha256 }
      : {}),
    header: {
      ...header,
      sample_count: header.sample_count ? Number(header.sample_count) : null,
      declared_days: header.declared_days ? Number(header.declared_days) : null,
      mass_per_sample: header.mass_per_sample || null,
    },
    lines: lines.map((line) => ({
      source: line.source,
      discount: fractionText(line.discount_pct),
      ...(line.source === "APPROVED"
        ? { catalog_id: line.catalog_id, task_ids: line.task_ids }
        : { quantity: line.quantity ? Number(line.quantity) : null }),
      ...(line.source === "CATALOG" ? { catalog_id: line.catalog_id } : {}),
      ...(line.source === "EXT"
        ? {
            description: line.description,
            method: line.method,
            supplier_cost: line.supplier_cost || null,
            max_days: line.max_days || null,
          }
        : {}),
    })),
  };
}

function Editor({ prepared, catalog }) {
  const navigate = useNavigate();
  const [header, setHeader] = useState(prepared.header);
  const [lines, setLines] = useState(() => prepared.lines.map(editableLine));
  const [item, setItem] = useState("");
  const [view, setView] = useState(null);
  const [reason, setReason] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useErrorNotice();
  const attempt = useRef(null);
  const issuing = useRef(false);
  const linked = !!prepared.request_id;
  const replacing = !!prepared.replace_sha256;
  const index = new Map(catalog.map((entry) => [entry.id, entry]));
  const samples = new Set(
    prepared.approved_groups.flatMap((group) =>
      group.tasks
        .filter((task) => lines.some((line) => line.task_ids.includes(task.id)))
        .map((task) => task.sample_id),
    ),
  );
  // Without any known duration the calculation cannot suggest the declared term.
  const suggestsDays = view
    ? view.estimated_days != null
    : lines.some(
        (line) =>
          Number(
            line.source === "EXT"
              ? line.max_days
              : index.get(line.catalog_id)?.max_days,
          ) > 0,
      );

  function invalidate() {
    setView(null);
    attempt.current = null;
    setConfirmed(false);
    setNotice("");
  }
  function changeHeader(key, value) {
    invalidate();
    setHeader((h) => ({ ...h, [key]: value }));
  }
  function changeLine(key, field, value) {
    invalidate();
    setLines((old) =>
      old.map((line) =>
        line.key === key ? { ...line, [field]: value } : line,
      ),
    );
  }
  function changeGroup(group, task, checked) {
    invalidate();
    setLines((old) => {
      const existing = old.find(
        (line) =>
          line.source === "APPROVED" && line.catalog_id === group.catalog_id,
      );
      const ids =
        (task
          ? checked
            ? [...(existing?.task_ids || []), task.id]
            : existing?.task_ids.filter((x) => x !== task.id)
          : groupSelection(group, existing?.task_ids || [], checked)) || [];
      if (!ids.length) return old.filter((line) => line !== existing);
      if (existing)
        return old.map((line) =>
          line === existing ? { ...line, task_ids: ids } : line,
        );
      return [
        ...old,
        editableLine({
          source: "APPROVED",
          catalog_id: group.catalog_id,
          task_ids: ids,
        }),
      ];
    });
  }
  function addCatalog() {
    if (!item) return;
    invalidate();
    const entry = index.get(item);
    const suggestion = view?.service_suggestions[entry.service_code];
    setLines((old) => [
      ...old,
      editableLine({
        source: "CATALOG",
        catalog_id: item,
        quantity: suggestion || 1,
      }),
    ]);
    setItem("");
  }
  async function calculate(e) {
    e.preventDefault();
    if (busy) return;
    setBusy("calculate");
    setView(null);
    attempt.current = null;
    setError("");
    setNotice("");
    setConfirmed(false);
    try {
      const input = quotePayload(prepared, header, lines);
      const { data } = await api.post(url + "/calculate", input);
      setView(data);
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy("");
    }
  }
  async function issue() {
    if (busy || !view || issuing.current) return;
    const retry = attempt.current;
    if (
      replacing &&
      !retry &&
      !window.confirm(
        "Se reemplazará el PDF de la revisión R" +
          prepared.previous_revision +
          ". El archivo anterior dejará de estar disponible. ¿Continuar?",
      )
    )
      return;
    const payload = retry || {
      ...quotePayload(prepared, header, lines),
      calculation_token: view.calculation_token,
      idempotency_key: crypto.randomUUID(),
      exception_confirmed: view.needs_exception && confirmed,
      exception_reason: view.needs_exception ? reason : "",
    };
    attempt.current = payload;
    issuing.current = true;
    setBusy("issue");
    setError("");
    setNotice("");
    try {
      const { data } = replacing
        ? await api.put(
            url +
              "/" +
              prepared.quote_id +
              "/revisions/" +
              prepared.revision_id,
            payload,
          )
        : await api.post(url + "/issue", payload);
      notifySuccess(
        `Cotización ${data.code} · R${data.revision} ${replacing ? "actualizada" : "emitida"}.`,
      );
      navigate(url + "/" + data.quote_id, { replace: true });
    } catch (e) {
      setError(messageOf(e));
      if (e.response?.status === 409) invalidate();
      else if (e.response?.status === 400) attempt.current = null;
      else
        setNotice(
          "Puedes reintentar la misma emisión. Si ya quedó registrada, se recuperará su revisión.",
        );
    } finally {
      issuing.current = false;
      setBusy("");
    }
  }
  const options = catalog
    .filter(
      (entry) =>
        (!linked || entry.service_code) &&
        !lines.some(
          (line) => line.source === "CATALOG" && line.catalog_id === entry.id,
        ),
    )
    .map((entry) => ({
      id: entry.id,
      code: entry.service_code || entry.code,
      name: [entry.name, knownMethod(entry.method)].filter(Boolean).join(" · "),
    }));
  return (
    <>
      <BackLink to={prepared.quote_id ? url + "/" + prepared.quote_id : url}>
        Cotizaciones
      </BackLink>
      <PageHead
        eyebrow="GESTIÓN COMERCIAL"
        title={prepared.quote_code || "Preparar cotización"}
        description={
          linked ? "Solicitud " + prepared.request_code : "Cotización directa"
        }
      />
      <form onSubmit={calculate}>
        <Panels>
          <section className="card form-card">
            <div className="quote-section-head">
              <h2>Datos de la cotización</h2>
              <span>
                {replacing
                  ? "Rev. " + prepared.previous_revision + " · edición"
                  : "Rev. " + (prepared.previous_revision + 1)}
              </span>
            </div>
            <div className="quote-fields">
              {headerFields.map(([k, label, type, limit]) => (
                <Field label={label} key={k} required={k === "customer"}>
                  <input
                    type={type}
                    value={header[k] ?? ""}
                    maxLength={limit}
                    required={k === "issue_date"}
                    disabled={!!busy}
                    onChange={(e) => changeHeader(k, e.target.value)}
                  />
                </Field>
              ))}
              <div>
                <Field label="Vigencia hasta">
                  <input
                    type="date"
                    min={header.issue_date}
                    disabled={!!busy}
                    value={
                      header.valid_until ||
                      (header.issue_date && prepared.validity_days != null
                        ? new Date(
                            Date.parse(header.issue_date) +
                              prepared.validity_days * 86400000,
                          )
                            .toISOString()
                            .slice(0, 10)
                        : view?.valid_until || "")
                    }
                    onChange={(e) =>
                      changeHeader("valid_until", e.target.value || null)
                    }
                  />
                </Field>
                {header.valid_until && (
                  <Button
                    type="button"
                    onClick={() => changeHeader("valid_until", null)}
                  >
                    Usar vigencia automática
                  </Button>
                )}
              </div>
            </div>
          </section>
          {linked && (
            <section className="card form-card">
              <div className="quote-section-head">
                <h2>Ensayos aprobados</h2>
                <span>
                  {samples.size}{" "}
                  {samples.size === 1
                    ? "muestra seleccionada"
                    : "muestras seleccionadas"}
                </span>
              </div>
              <div className="quote-groups">
                {prepared.approved_groups.map((group) => {
                  const line = lines.find(
                    (line) =>
                      line.source === "APPROVED" &&
                      line.catalog_id === group.catalog_id,
                  );
                  return (
                    <details key={group.catalog_id}>
                      <summary>
                        {group.code} · {group.name}{" "}
                        <strong>
                          {line?.task_ids.length || 0}/{group.tasks.length}
                        </strong>
                      </summary>
                      <div className="quote-group-options">
                        <label className="check-label">
                          <input
                            type="checkbox"
                            checked={
                              line?.task_ids.length === group.tasks.length
                            }
                            disabled={!!busy}
                            onChange={(e) =>
                              changeGroup(group, null, e.target.checked)
                            }
                          />{" "}
                          Seleccionar todas
                        </label>
                        {group.tasks.map((task) => (
                          <label className="check-label" key={task.id}>
                            <input
                              type="checkbox"
                              checked={!!line?.task_ids.includes(task.id)}
                              disabled={
                                !!busy ||
                                (task.client_approved &&
                                  !!line?.task_ids.includes(task.id))
                              }
                              onChange={(e) =>
                                changeGroup(group, task, e.target.checked)
                              }
                            />{" "}
                            {[task.sample_borehole, task.sample_code]
                              .filter(Boolean)
                              .join(" · ") || "Muestra sin código"}
                            {task.client_approved && (
                              <small className="approval-note">
                                Aprobado por el cliente
                              </small>
                            )}
                          </label>
                        ))}
                      </div>
                    </details>
                  );
                })}
              </div>
            </section>
          )}
          <section className="card form-card">
            <div className="quote-section-head">
              <h2>Partidas</h2>
              <span>USD</span>
            </div>
            <div className="quote-search">
              <Field
                label={linked ? "Añadir servicio" : "Añadir ensayo o servicio"}
              >
                <SearchSelect
                  options={options}
                  value={item}
                  onChange={setItem}
                  disabled={!!busy}
                  placeholder="Buscar por código, nombre o norma"
                />
              </Field>
              <Button
                onClick={addCatalog}
                disabled={!item || !!busy || lines.length >= 100}
              >
                Añadir al detalle
              </Button>
              {!linked && (
                <Button
                  disabled={!!busy || lines.length >= 100}
                  onClick={() => {
                    invalidate();
                    setLines((old) => [
                      ...old,
                      editableLine({
                        source: "EXT",
                        quantity: 1,
                        description: "",
                        method: "",
                      }),
                    ]);
                  }}
                >
                  Añadir tercerizado (EXT)
                </Button>
              )}
            </div>
            {lines.length ? (
              <div className="table-scroll rounded-table quote-lines">
                <table>
                  <thead>
                    <tr>
                      <th>Ensayo o servicio</th>
                      <th>Cantidad </th>
                      <th>Descuento (%)</th>
                      <th>Precio unitario</th>
                      <th>Importe</th>
                      <th>Acción</th>
                    </tr>
                  </thead>
                  <tbody>
                    {lines.map((line, i) => {
                      const entry =
                        index.get(line.catalog_id) ||
                        prepared.approved_groups.find(
                          (g) => g.catalog_id === line.catalog_id,
                        );
                      const result = view?.lines[i];
                      const accepted =
                        line.source === "APPROVED" &&
                        acceptedIn(
                          prepared.approved_groups.find(
                            (g) => g.catalog_id === line.catalog_id,
                          ),
                          line.task_ids,
                        );
                      return (
                        <tr key={line.key}>
                          <td>
                            {line.source === "EXT" ? (
                              <div className="quote-ext">
                                <strong>EXT · Tercerizado</strong>
                                {[
                                  ["description", "Descripción", "text", 600],
                                  ["method", "Método", "text", 200],
                                  [
                                    "supplier_cost",
                                    "Costo proveedor (USD)",
                                    "number",
                                  ],
                                  ["max_days", "Plazo máximo (días)", "number"],
                                ].map(([key, label, type, max]) => (
                                  <Field key={key} label={label}>
                                    <input
                                      type={type}
                                      maxLength={max}
                                      min={type === "number" ? "0" : undefined}
                                      step={
                                        type === "number" ? "0.01" : undefined
                                      }
                                      value={line[key] ?? ""}
                                      disabled={!!busy}
                                      onChange={(e) =>
                                        changeLine(
                                          line.key,
                                          key,
                                          e.target.value,
                                        )
                                      }
                                    />
                                  </Field>
                                ))}
                              </div>
                            ) : (
                              <>
                                <strong>{entry?.name}</strong>
                                <small className="block">
                                  {[
                                    entry?.service_code || entry?.code,
                                    knownMethod(entry?.method),
                                  ]
                                    .filter(Boolean)
                                    .join(" · ")}
                                </small>
                              </>
                            )}
                          </td>
                          <td>
                            {line.source === "APPROVED" ? (
                              line.task_ids.length
                            ) : (
                              <div className="marked-control">
                                <input
                                  aria-label={"Cantidad partida " + (i + 1)}
                                  type="number"
                                  min={line.source === "EXT" ? "0" : "1"}
                                  max="100000"
                                  step="1"
                                  required={line.source !== "EXT"}
                                  value={line.quantity ?? ""}
                                  disabled={!!busy}
                                  onChange={(e) =>
                                    changeLine(
                                      line.key,
                                      "quantity",
                                      e.target.value,
                                    )
                                  }
                                />
                                {line.source === "CATALOG" && <RequiredMark />}
                              </div>
                            )}
                          </td>
                          <td>
                            <input
                              aria-label={"Descuento partida " + (i + 1)}
                              type="number"
                              min="0"
                              max="100"
                              step="0.01"
                              value={line.discount_pct}
                              disabled={!!busy}
                              onChange={(e) =>
                                changeLine(
                                  line.key,
                                  "discount_pct",
                                  e.target.value,
                                )
                              }
                            />
                          </td>
                          <td>{result ? money(result.unit_price) : "—"}</td>
                          <td>
                            {result ? money(result.amount) : "—"}
                            {result?.warnings.map((warning) => (
                              <strong
                                className="quote-warning block"
                                key={warning}
                              >
                                {warning}
                              </strong>
                            ))}
                          </td>
                          <td>
                            <Button
                              aria-label={"Quitar partida " + (i + 1)}
                              disabled={!!busy || accepted}
                              title={
                                accepted
                                  ? "Incluye ensayos aprobados por el cliente"
                                  : undefined
                              }
                              onClick={() => {
                                invalidate();
                                setLines((old) =>
                                  old.filter((x) => x.key !== line.key),
                                );
                              }}
                            >
                              Quitar
                            </Button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <Empty>Añade al menos una partida.</Empty>
            )}
          </section>
          <section className="card form-card">
            <div className="quote-section-head">
              <h2>Muestras y plazo</h2>
            </div>
            <div className="quote-fields">
              <Field label="N° de muestras" required={!samples.size}>
                <input
                  type="number"
                  min="1"
                  max="1000"
                  step="1"
                  placeholder={
                    linked && samples.size ? String(samples.size) : ""
                  }
                  value={header.sample_count ?? ""}
                  disabled={!!busy}
                  onChange={(e) => changeHeader("sample_count", e.target.value)}
                />
              </Field>
              <Field label="Masa mínima seca por muestra (kg)" required>
                <input
                  type="number"
                  min="0.1"
                  max="100000"
                  step="0.1"
                  value={header.mass_per_sample ?? ""}
                  disabled={!!busy}
                  onChange={(e) =>
                    changeHeader("mass_per_sample", e.target.value)
                  }
                />
              </Field>
              <Field
                label="Plazo declarado al cliente (días hábiles)"
                required={!suggestsDays}
              >
                <input
                  type="number"
                  min="1"
                  max="100000"
                  step="1"
                  placeholder={
                    view?.estimated_days == null
                      ? "Se sugiere al calcular"
                      : String(view.estimated_days)
                  }
                  value={header.declared_days ?? ""}
                  disabled={!!busy}
                  onChange={(e) =>
                    changeHeader("declared_days", e.target.value)
                  }
                />
              </Field>
            </div>
            {view && (
              <dl className="quote-summary">
                <div>
                  <dt>Plazo calculado</dt>
                  <dd>
                    {view.estimated_days == null
                      ? "—"
                      : view.estimated_days + " días hábiles"}
                  </dd>
                </div>
                <div>
                  <dt>Masa total a remitir</dt>
                  <dd>
                    {view.total_mass == null ? "—" : view.total_mass + " kg"}
                  </dd>
                </div>
                <div>
                  <dt>Masa de referencia, suma</dt>
                  <dd>{view.reference_mass_sum ?? "—"} kg</dd>
                </div>
                <div>
                  <dt>Masa de referencia, mayor ensayo</dt>
                  <dd>{view.reference_mass_max ?? "—"} kg</dd>
                </div>
                {Object.entries(view.service_suggestions).map(
                  ([code, count]) =>
                    count != null && (
                      <div key={code}>
                        <dt>
                          {code === "SER-002"
                            ? "Servicios de preparación sugeridos"
                            : "Servicios de eliminación sugeridos"}
                        </dt>
                        <dd>{count}</dd>
                      </div>
                    ),
                )}
              </dl>
            )}
          </section>
          <section className="card form-card">
            <div className="quote-section-head">
              <h2>Totales y emisión</h2>
            </div>
            <ErrorBox>{error}</ErrorBox>
            {notice && <p role="status">{notice}</p>}
            {view && (
              <>
                <dl className="quote-summary">
                  {[
                    ["subtotal_assays", "Subtotal ensayos"],
                    ["subtotal_services", "Subtotal servicios"],
                    ["subtotal", "Subtotal sin IGV"],
                    ["tax", "IGV"],
                    ["total", "Total a pagar"],
                  ].map(([key, label]) => (
                    <div key={key}>
                      <dt>{label}</dt>
                      <dd>{money(view[key])}</dd>
                    </div>
                  ))}
                </dl>
                {!!view.missing.length && (
                  <p className="quote-warning">
                    Falta completar {view.missing.join(", ")}.
                  </p>
                )}
                {view.needs_exception && (
                  <div className="quote-exception">
                    <Field label="Motivo de la excepción de precio" required>
                      <textarea
                        maxLength={2000}
                        value={reason}
                        disabled={!!busy}
                        onChange={(e) => {
                          setReason(e.target.value);
                          attempt.current = null;
                        }}
                      />
                    </Field>
                    <label className="check-label">
                      <input
                        type="checkbox"
                        aria-required
                        checked={confirmed}
                        disabled={!!busy}
                        onChange={(e) => setConfirmed(e.target.checked)}
                      />
                      <span>
                        Confirmo la excepción de descuento o precio piso.
                        <RequiredMark />
                      </span>
                    </label>
                  </div>
                )}
              </>
            )}
            <div className="form-actions">
              <Button
                type="submit"
                busy={busy === "calculate"}
                disabled={!!busy}
              >
                Calcular
              </Button>
              <Button
                variant="primary"
                busy={busy === "issue"}
                disabled={
                  !!busy ||
                  !view ||
                  view.missing.length > 0 ||
                  (view.needs_exception && (!reason.trim() || !confirmed))
                }
                onClick={issue}
              >
                {replacing ? "Guardar y reemplazar PDF" : "Emitir PDF"}
              </Button>
            </div>
          </section>
        </Panels>
      </form>
    </>
  );
}

export default function QuotesPage() {
  return (
    <Routes>
      <Route index element={<History />} />
      <Route path="rules" element={<Rules />} />
      <Route path="new" element={<NewQuote />} />
      <Route path=":id" element={<Detail />} />
      <Route path=":id/revise" element={<Revise />} />
      <Route path=":id/revisions/:did/edit" element={<Revise />} />
    </Routes>
  );
}
