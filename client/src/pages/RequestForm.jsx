import useErrorNotice from "../hooks/useErrorNotice";
import AssaysEditor from "../components/AssaysEditor";
import NumericInput from "../components/NumericInput";
import DepthInput from "../components/DepthInput";
import AssayPicker from "../components/AssayPicker";
import {
  PhotoFields,
  emptyPhotos,
  syncPhotos,
} from "../components/RequestPhotos";
import { getEditor, forgetEditor } from "../services/editorSession";
import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import {
  Plus,
  Copy,
  Trash2,
  ClipboardPaste,
  ArrowLeft,
  Check,
} from "lucide-react";
import { api, messageOf } from "../services/api";
import {
  PageHead,
  Button,
  Field,
  ErrorBox,
  Modal,
  Loading,
} from "../components/ui";
import ProjectSelect from "../components/ProjectSelect";
import { useAuth } from "../context/AuthContext";
import {
  blankSample,
  parseSamples,
  prepareSample,
  sampleErrors,
  draftRows,
  hasSampleData,
} from "../services/samples";

const columns = [
  ["borehole", "Calicata / sondaje"],
  ["client_code", "Muestra *"],
  ["depth_from", "Prof. inicial (m)"],
  ["depth_to", "Prof. final (m)"],
  ["material", "Tipo de muestra *"],
  ["sampled_date", "Fecha muestreo"],
  ["sampled_time", "Hora (Lima)"],
  ["quantity", "Recipientes"],
  ["weight", "Peso (kg)"],
  ["easting", "Coordenadas Este"],
  ["northing", "Coordenadas Norte"],
];
const numbers = [
  "depth_from",
  "depth_to",
  "quantity",
  "weight",
  "easting",
  "northing",
];
function SampleValueInput({ kind, ...props }) {
  if (kind === "material")
    return (
      <select
        aria-label={props["aria-label"]}
        aria-invalid={props["aria-invalid"]}
        value={props.value}
        disabled={props.readOnly}
        onChange={props.onChange}
      >
        <option value="">Seleccionar</option>
        {props.value && !["Suelo", "Relave"].includes(props.value) && (
          <option disabled>{props.value}</option>
        )}
        <option>Suelo</option>
        <option>Relave</option>
      </select>
    );
  if (["depth_from", "depth_to"].includes(kind))
    return <DepthInput {...props} />;
  return ["quantity", "weight"].includes(kind) ? (
    <NumericInput
      {...props}
      integer={kind === "quantity"}
      increment={kind === "quantity" ? 1 : 0.1}
    />
  ) : (
    <input {...props} />
  );
}
export default function RequestForm() {
  const { id } = useParams();
  return <RequestFormEditor key={id || "new"} id={id} />;
}
function RequestFormEditor({ id }) {
  const navigate = useNavigate(),
    { user } = useAuth();
  const [editor] = useState(() => getEditor(user.id, id || "new"));
  const [saveNotice, setSaveNotice] = useState("");
  const [retrySave, setRetrySave] = useState(false);
  const [photos, setPhotos] = useState(editor.photos || emptyPhotos);
  const [existingPhotos, setExistingPhotos] = useState([]);
  const saveRef = useRef(null);
  useEffect(() => {
    const routePath = window.location.pathname;
    return () => {
      if (window.location.pathname !== routePath) forgetEditor(editor);
    };
  }, [editor]);
  const [ready, setReady] = useState(false),
    [assaysRequest, setAssaysRequest] = useState(null),
    [reviewedTasks, setReviewedTasks] = useState([]),
    [denied, setDenied] = useState(false),
    [catalog, setCatalog] = useState([]),
    [form, setForm] = useState({
      assay_columns: [],
      project_id: "",
      notes: "",
      target_date: "",
      estimated_arrival_date: "",
      district: "",
      province: "",
      department: "",
      samples: [blankSample()],
    }),
    [status, setStatus] = useState("DRAFT"),
    [internal, setInternal] = useState(user.is_internal),
    [step, setStep] = useState(editor.step || 0),
    [error, setError] = useErrorNotice(),
    [busy, setBusy] = useState(false),
    [paste, setPaste] = useState(false),
    [text, setText] = useState(""),
    [picker, setPicker] = useState(null),
    [showErrors, setShowErrors] = useState(false);
  useEffect(() => {
    Promise.all([
      api.get("/catalog"),
      id || editor.rid
        ? api.get("/requests/" + (id || editor.rid))
        : Promise.resolve(null),
    ])
      .then(([c, r]) => {
        setCatalog(c.data);
        if (r?.data.can_edit_assays) {
          setCatalog(c.data);
          setAssaysRequest(r.data);
          return;
        }
        if (r) {
          const d = r.data;
          setReviewedTasks(d.tasks.filter((t) => !t.can_withdraw));
          if (!d.can_edit) {
            setDenied(true);
            setError("Esta solicitud ya no admite edición.");
            return;
          }
          editor.version ??= d.version;
          editor.rid = d.id;
          editor.ids ??= new Set(d.samples.map((s) => s.id));
          setStatus(d.status);
          setInternal(d.is_internal);
          const f = {};
          for (const k of [
            "project_id",
            "notes",
            "target_date",
            "estimated_arrival_date",
            "district",
            "province",
            "department",
          ])
            f[k] = d[k] ?? "";
          f.assay_columns = d.assay_columns || [
            ...new Set(d.samples.flatMap((s) => s.assay_ids)),
          ];
          f.samples = d.samples.map((s) => ({
            ...blankSample(),
            ...Object.fromEntries(
              [
                "id",
                "sampled_date",
                "sampled_time",
                "client_code",
                "borehole",
                "material",
                "depth_from",
                "depth_to",
                "quantity",
                "weight",
                "easting",
                "northing",
                "notes",
                "assay_ids",
                "received_at",
              ].map((k) => [k, s[k] ?? (k === "assay_ids" ? [] : "")]),
            ),
          }));
          if (!f.samples.length) f.samples = [blankSample()];
          editor.lastForm ??= f;
          setForm(editor.form || f);
        } else if (editor.form) setForm(editor.form);
      })
      .catch((e) => {
        setError(messageOf(e));
        if (id) setDenied(true);
      })
      .finally(() => setReady(true));
  }, [editor, id, setError]);
  useEffect(() => {
    if (step !== 2 || !editor.rid) return;
    let live = true;
    api
      .get("/requests/" + editor.rid + "/photos")
      .then(({ data }) => {
        if (live)
          setExistingPhotos(
            data
              .filter((p) => !p.operacion)
              .map((p) => ({
                ...p,
                url: "/api/requests/" + editor.rid + "/photos/" + p.id,
              })),
          );
      })
      .catch((e) => setError(messageOf(e)));
    return () => {
      live = false;
    };
  }, [step, editor, setError]);
  useEffect(() => {
    if (!ready || denied || assaysRequest) return;
    editor.form = form;
    editor.photos = photos;
    editor.step = step;
    if (!editor.lastForm) editor.lastForm = form;
    if (
      status !== "DRAFT" ||
      busy ||
      (form === editor.lastForm &&
        (!photos.mode || editor.lastPhotos === photos))
    )
      return;
    setSaveNotice("Cambios pendientes");
    const timer = setTimeout(() => saveRef.current(false, true), 2000);
    return () => clearTimeout(timer);
  }, [form, photos, step, ready, status, busy, editor, denied, assaysRequest]);
  function update(i, k, v) {
    setForm((f) => ({
      ...f,
      samples: f.samples.map((s, j) => (j === i ? { ...s, [k]: v } : s)),
    }));
  }
  function change(k, v) {
    setForm((f) => ({ ...f, [k]: v }));
  }
  const errors = form.samples.map((s) => sampleErrors(s, form.samples));
  const pending = form.samples.filter((s) => !s.assay_ids.length).length;
  const [cellNotice, setCellNotice] = useErrorNotice();
  function next(e) {
    e.preventDefault();
    if (internal && !form.project_id) {
      setError("Selecciona un proyecto disponible.");
      return;
    }
    setError("");
    setStep(1);
  }
  function review() {
    setShowErrors(true);
    if (errors.some((e) => Object.keys(e).length)) {
      setError("Revisa las celdas marcadas antes de continuar.");
      setCellNotice("Revisa las celdas");
      return;
    }
    setError("");
    setStep(2);
  }
  async function save(submit = false, automatic = false) {
    if (!automatic && editor.manual) return;
    const draft = status === "DRAFT" && !submit;
    const samples = form.samples.filter(hasSampleData);
    const incomplete = samples.some(
      (s) => Object.keys(sampleErrors(s, samples, { required: !draft })).length,
    );
    if (incomplete && !automatic) {
      setSaveNotice("Cambios pendientes");
      setShowErrors(true);
      setError("Revisa los valores de las muestras antes de guardar.");
      return;
    }
    if (!automatic) {
      editor.manual = true;
      setBusy(true);
      setError("");
    }
    const perform = async () => {
      if (editor.closed) return;
      setRetrySave(false);
      setSaveNotice("Guardando…");
      const safeSamples = incomplete
        ? draftRows(samples, editor.lastForm?.samples).filter(hasSampleData)
        : samples;
      if (editor.lastForm !== form || !editor.rid || status !== "DRAFT") {
        const payload = {
          ...form,
          project_id: form.project_id || null,
          target_date: form.target_date || null,
          estimated_arrival_date: form.estimated_arrival_date || null,
          samples: safeSamples.map((s) => {
            const row = prepareSample(s);
            if (editor.ids?.has(s.row_key)) {
              row.id = s.row_key;
              delete row.row_key;
            }
            return row;
          }),
          ...(editor.rid
            ? { version: editor.version }
            : { draft_key: editor.key }),
        };
        let { data } = await api[editor.rid ? "put" : "post"](
          editor.rid ? "/requests/" + editor.rid : "/requests",
          payload,
        );
        if (data.creation_replayed) {
          const known = new Set(data.samples.map((s) => s.id));
          const retrySamples = payload.samples.map((row) => {
            if (!known.has(row.row_key)) return row;
            const { row_key, ...rest } = row;
            return { ...rest, id: row_key };
          });
          data = (
            await api.put("/requests/" + data.id, {
              ...payload,
              samples: retrySamples,
              version: 1,
            })
          ).data;
        }
        editor.rid = data.id;
        editor.version = data.version;
        editor.ids = new Set(data.samples.map((s) => s.id));
        editor.lastForm = incomplete ? { ...form, samples: safeSamples } : form;
      }
      if (editor.closed) return;
      if (photos.mode && (editor.lastPhotos !== photos || !automatic)) {
        await syncPhotos(
          editor.rid,
          photos,
          null,
          [...editor.ids],
          setSaveNotice,
        );
        editor.lastPhotos = photos;
      }
      if (!automatic) {
        if (submit && ["DRAFT", "OBSERVED"].includes(status))
          await api.post("/requests/" + editor.rid + "/actions", {
            version: editor.version,
            action: "submit",
          });
        editor.closed = true;
        forgetEditor(editor);
        navigate("/requests/" + editor.rid);
      } else
        setSaveNotice(
          !incomplete && editor.form === form && editor.photos === photos
            ? "Guardado"
            : "Cambios pendientes",
        );
    };
    const writing = editor.writing.catch(() => {}).then(perform);
    editor.writing = writing;
    try {
      await writing;
    } catch (e) {
      setRetrySave(true);
      setSaveNotice("Cambios pendientes");
      setError(e.response ? messageOf(e) : e.message);
    } finally {
      if (!automatic) {
        editor.manual = false;
        setBusy(false);
      }
    }
  }
  saveRef.current = save;
  function setAssay(aid, checked, indices) {
    if (
      checked &&
      indices.some(
        (i) =>
          !form.samples[i].assay_ids.includes(aid) &&
          form.samples[i].assay_ids.length >= 40,
      )
    ) {
      setError("Máximo 40 ensayos por muestra.");
      return;
    }
    setForm((f) => ({
      ...f,
      samples: f.samples.map((s, i) =>
        indices.includes(i) &&
        !reviewedTasks.some((t) => t.sample_id === s.id && t.assay_id === aid)
          ? {
              ...s,
              assay_ids: checked
                ? [...new Set([...s.assay_ids, aid])]
                : s.assay_ids.filter((a) => a !== aid),
            }
          : s,
      ),
    }));
  }
  if (!ready) return <Loading>Cargando solicitud y catálogo…</Loading>;
  if (assaysRequest)
    return <AssaysEditor request={assaysRequest} catalog={catalog} />;
  if (denied)
    return (
      <>
        <Link to={`/requests/${id}`} className="back-link">
          Volver
        </Link>
        <ErrorBox>{error}</ErrorBox>
      </>
    );
  return (
    <>
      <Link to={id ? `/requests/${id}` : "/requests"} className="back-link">
        <ArrowLeft size={16} />
        Volver
      </Link>
      <PageHead
        eyebrow="SOLICITUD DE SERVICIO"
        title={id ? "Editar solicitud" : "Nueva solicitud"}
        description="Registra las muestras que enviarás. Puedes definir sus ensayos después."
      />
      <div className="steps request-steps">
        {[
          "Datos del servicio",
          "Muestras y ensayos",
          "Fotografías",
          "Revisar y enviar",
        ].map((n, i) => (
          <button
            key={n}
            onClick={() => i < step && setStep(i)}
            className={i <= step ? "active" : ""}
          >
            <span>{i < step ? <Check size={16} /> : i + 1}</span>
            {n}
          </button>
        ))}
      </div>
      <ErrorBox>{error}</ErrorBox>
      {saveNotice && (
        <p role="status">
          {saveNotice}{" "}
          {retrySave && status === "DRAFT" && (
            <Button disabled={busy} onClick={() => save(false, true)}>
              Reintentar guardado
            </Button>
          )}
        </p>
      )}
      <fieldset disabled={busy} className="card form-card request-form">
        {step === 0 ? (
          <form onSubmit={next}>
            <div className="service-heading">
              <h2>Datos del servicio</h2>
              {!internal && (
                <span className="external-service">
                  Solicitud de cliente externo
                </span>
              )}
            </div>
            <div className="form-grid">
              {internal ? (
                <ProjectSelect
                  value={form.project_id}
                  disabled={!!id && status !== "DRAFT"}
                  onChange={(v) => change("project_id", v)}
                />
              ) : null}
              <Field label="Fecha objetivo entrega resultados (opcional)">
                <input
                  type="date"
                  value={form.target_date}
                  onChange={(e) => change("target_date", e.target.value)}
                />
              </Field>
              <Field label="Fecha estimada arribo muestra (opcional)">
                <input
                  type="date"
                  value={form.estimated_arrival_date}
                  onChange={(e) =>
                    change("estimated_arrival_date", e.target.value)
                  }
                />
              </Field>
              {[
                ["district", "Distrito"],
                ["province", "Provincia"],
                ["department", "Departamento"],
              ].map(([k, l]) => (
                <Field key={k} label={l + " *"}>
                  <input
                    required
                    maxLength={100}
                    value={form[k]}
                    onChange={(e) => change(k, e.target.value)}
                  />
                </Field>
              ))}
            </div>
            <Field label="Indicaciones generales (opcional)">
              <textarea
                maxLength={5000}
                value={form.notes}
                onChange={(e) => change("notes", e.target.value)}
              />
            </Field>
            <div className="form-actions">
              {status === "DRAFT" && (
                <Button type="button" busy={busy} onClick={() => save(false)}>
                  Guardar borrador
                </Button>
              )}
              <Button variant="primary">Continuar con las muestras</Button>
            </div>
          </form>
        ) : step === 1 ? (
          <>
            <div className="card-title">
              <h2>Muestras y ensayos</h2>
              <div className="actions">
                <Button onClick={() => setPaste(true)}>
                  <ClipboardPaste size={16} />
                  Pegar Excel
                </Button>
                <Button onClick={() => setPicker(true)}>Añadir ensayo</Button>
                <Button
                  disabled={form.samples.length >= 200}
                  onClick={() =>
                    setForm({
                      ...form,
                      samples: [...form.samples, blankSample()],
                    })
                  }
                >
                  <Plus size={16} />
                  Añadir muestra
                </Button>
              </div>
            </div>
            <p className="muted">
              Una fila por muestra. Añade los ensayos conocidos; puedes
              definirlos después. Las muestras recibidas conservan sus datos
              declarados.
            </p>
            <div className="table-scroll sample-matrix">
              <table>
                <thead>
                  <tr>
                    <th>Fila</th>
                    {columns.map(([k, l]) => (
                      <th key={k}>{l}</th>
                    ))}
                    {form.assay_columns.map((aid) => (
                      <th key={aid} className="assay-column">
                        <span>{catalog.find((a) => a.id === aid)?.name}</span>
                        <button
                          type="button"
                          className="btn"
                          disabled={
                            !catalog.some(
                              (a) => a.id === aid && a.active !== false,
                            )
                          }
                          onClick={() =>
                            setAssay(
                              aid,
                              true,
                              form.samples.map((_, i) => i),
                            )
                          }
                        >
                          Asignar a todas
                        </button>
                      </th>
                    ))}
                    <th>Observaciones</th>
                    <th>Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {form.samples.map((s, i) => (
                    <tr key={s.id || s.row_key}>
                      <td>
                        <small className="block">{i + 1}</small>
                      </td>
                      {columns.map(([k, l]) => (
                        <td key={k}>
                          <SampleValueInput
                            kind={k}
                            aria-label={l + " · fila " + (i + 1)}
                            aria-invalid={showErrors && !!errors[i][k]}
                            readOnly={!!s.received_at}
                            required={["client_code", "material"].includes(k)}
                            type={
                              k === "sampled_date"
                                ? "date"
                                : k === "sampled_time"
                                  ? "time"
                                  : numbers.includes(k)
                                    ? "number"
                                    : "text"
                            }
                            step={k === "quantity" ? "1" : "any"}
                            min={
                              numbers.includes(k)
                                ? k === "quantity"
                                  ? "1"
                                  : k === "weight"
                                    ? "0.1"
                                    : "0"
                                : undefined
                            }
                            maxLength={k === "client_code" ? undefined : 100}
                            value={s[k]}
                            onChange={(e) => update(i, k, e.target.value)}
                          />
                          {cellNotice && errors[i][k] && (
                            <ErrorBox inline>
                              {{ ...cellNotice, message: errors[i][k] }}
                            </ErrorBox>
                          )}
                        </td>
                      ))}
                      {form.assay_columns.map((aid) => (
                        <td key={aid}>
                          <input
                            type="checkbox"
                            aria-label={
                              ([s.borehole, s.client_code]
                                .filter(Boolean)
                                .join(" · ") || "Fila " + (i + 1)) +
                              " · " +
                              catalog.find((a) => a.id === aid)?.name
                            }
                            disabled={
                              (!catalog.some(
                                (a) => a.id === aid && a.active !== false,
                              ) &&
                                !s.assay_ids.includes(aid)) ||
                              reviewedTasks.some(
                                (t) =>
                                  t.sample_id === s.id && t.assay_id === aid,
                              )
                            }
                            checked={s.assay_ids.includes(aid)}
                            onChange={(e) => {
                              const checked = e.target.checked;
                              if (
                                !checked &&
                                s.id &&
                                status !== "DRAFT" &&
                                !window.confirm(
                                  "¿Retirar este ensayo de la selección?",
                                )
                              )
                                return;
                              setAssay(aid, checked, [i]);
                            }}
                          />
                        </td>
                      ))}
                      <td>
                        <textarea
                          aria-label={"Observaciones · fila " + (i + 1)}
                          readOnly={!!s.received_at}
                          maxLength={3000}
                          value={s.notes}
                          onChange={(e) => update(i, "notes", e.target.value)}
                        />
                      </td>
                      <td>
                        <div className="actions">
                          <button
                            className="icon-btn"
                            title="Duplicar muestra"
                            disabled={form.samples.length >= 200}
                            onClick={() =>
                              setForm({
                                ...form,
                                samples: [
                                  ...form.samples,
                                  {
                                    ...s,
                                    id: undefined,
                                    row_key: crypto.randomUUID(),
                                    received_at: null,
                                    client_code: s.client_code + "-copia",
                                  },
                                ],
                              })
                            }
                          >
                            <Copy size={16} />
                          </button>
                          <button
                            className="icon-btn"
                            title="Eliminar muestra"
                            disabled={
                              !!s.received_at || form.samples.length === 1
                            }
                            onClick={() => {
                              setForm({
                                ...form,
                                samples: form.samples.filter((_, j) => j !== i),
                              });
                            }}
                          >
                            <Trash2 size={16} />
                          </button>
                        </div>
                        {s.received_at && <small>Recibida</small>}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr>
                    <th colSpan={columns.length + 1}>Ensayos por tipo</th>
                    {form.assay_columns.map((aid) => (
                      <td key={aid}>
                        {
                          form.samples.filter((s) => s.assay_ids.includes(aid))
                            .length
                        }
                      </td>
                    ))}
                    <td colSpan={2}>
                      Total:{" "}
                      {form.samples.reduce(
                        (sum, s) => sum + s.assay_ids.length,
                        0,
                      )}
                    </td>
                  </tr>
                </tfoot>
              </table>
            </div>
            <div className="form-actions">
              <Button onClick={() => setStep(0)}>Atrás</Button>
              {status === "DRAFT" && (
                <Button busy={busy} onClick={() => save(false)}>
                  Guardar borrador
                </Button>
              )}
              <Button variant="primary" onClick={review}>
                Continuar a fotografías
              </Button>
            </div>
          </>
        ) : step === 2 ? (
          <>
            <PhotoFields
              value={photos}
              change={setPhotos}
              existing={existingPhotos}
              samples={form.samples.filter(hasSampleData).map((s, i) => ({
                id: s.id || s.row_key,
                name: s.client_code || "Muestra " + (i + 1),
                borehole: s.borehole,
              }))}
            />
            <div className="form-actions">
              <Button onClick={() => setStep(1)}>Atrás</Button>
              {status === "DRAFT" && (
                <Button busy={busy} onClick={() => save(false)}>
                  Guardar borrador
                </Button>
              )}
              <Button variant="primary" onClick={() => setStep(3)}>
                Revisar y enviar
              </Button>
            </div>
          </>
        ) : (
          <>
            <h2>Revisa tu solicitud</h2>
            <div className="review-summary">
              <p>
                {internal ? form.project_id : "Cliente externo"} ·{" "}
                {form.district}, {form.province}, {form.department}
              </p>
              <strong>{form.samples.length} muestras</strong> ·{" "}
              {form.samples.reduce((n, s) => n + s.assay_ids.length, 0)} ensayos
              <p>
                {pending
                  ? `${pending} muestras quedarán pendientes de definir ensayos. El laboratorio podrá registrar su recepción.`
                  : "El laboratorio revisará los ensayos antes de aprobar."}
              </p>
            </div>
            <div className="form-actions">
              <Button onClick={() => setStep(2)}>Volver a fotografías</Button>
              {status === "DRAFT" && (
                <Button busy={busy} onClick={() => save(false)}>
                  Guardar borrador
                </Button>
              )}
              <Button variant="primary" busy={busy} onClick={() => save(true)}>
                {["DRAFT", "OBSERVED"].includes(status)
                  ? "Enviar al laboratorio"
                  : pending
                    ? "Guardar cambios"
                    : "Guardar y enviar a revisión"}
              </Button>
            </div>
          </>
        )}
      </fieldset>
      {picker && (
        <AssayPicker
          catalog={catalog}
          existing={form.assay_columns}
          onClose={() => setPicker(null)}
          onApply={(ids) =>
            change("assay_columns", [
              ...new Set([...form.assay_columns, ...ids]),
            ])
          }
        />
      )}
      {paste && (
        <Modal
          title="Pegar muestras desde Excel"
          onClose={() => setPaste(false)}
        >
          <div className="modal-body">
            <p>Copia filas sin encabezados, en este orden:</p>
            <p>
              Calicata / sondaje · Muestra · Prof. inicial · Prof. final · Tipo
              · Recipientes · Peso (kg) · Observaciones · Coordenadas Este ·
              Coordenadas Norte · Fecha muestreo (AAAA-MM-DD) · Hora de Lima
              (HH:MM)
            </p>
            <textarea
              rows={8}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Celdas separadas por tabulaciones"
            />
            <Button
              variant="primary"
              disabled={!text.trim()}
              onClick={() => {
                const rows = parseSamples(text);
                const current = form.samples.filter(hasSampleData);
                if (current.length + rows.length > 200) {
                  setError("Máximo 200 muestras por solicitud.");
                  return;
                }
                setForm({ ...form, samples: [...current, ...rows] });
                setPaste(false);
              }}
            >
              Incorporar filas
            </Button>
          </div>
        </Modal>
      )}
    </>
  );
}
