import useErrorNotice from "../hooks/useErrorNotice";
import NumericInput from "../components/NumericInput";
import DepthInput from "../components/DepthInput";
import AssayPicker from "../components/AssayPicker";
import {
  PhotoFields,
  emptyPhotos,
  syncPhotos,
} from "../components/RequestPhotos";
import { getEditor, forgetEditor } from "../services/editorSession";
import { knownMethod } from "../services/assaySelection";
import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Plus,
  Copy,
  Trash2,
  Check,
  CheckCheck,
  FileDown,
  FileSpreadsheet,
} from "lucide-react";
import { api, messageOf, postDownload } from "../services/api";
import { notifySuccess, savedRequestMessage } from "../services/notices";
import {
  PageHead,
  BackLink,
  Button,
  Field,
  Empty,
  ErrorBox,
  Loading,
  RequiredMark,
} from "../components/ui";
import {
  ChainAttachment,
  CustodyForm,
  CustodySummary,
} from "../components/RequestCustody";
import {
  applicantDefaults,
  applicantValues,
  custodyValues,
  missingCustody,
  projectLabel,
  selectProject,
} from "../services/custody";
import ProjectSelect from "../components/ProjectSelect";
import { useAuth } from "../context/AuthContext";
import {
  blankSample,
  prepareSample,
  sampleErrors,
  draftRows,
  hasSampleData,
} from "../services/samples";

const columns = [
  ["borehole", "Calicata / sondaje"],
  ["client_code", "Muestra"],
  ["depth_from", "Prof. inicial (m)"],
  ["depth_to", "Prof. final (m)"],
  ["material", "Tipo de muestra"],
  ["sampled_date", "Fecha muestreo"],
  ["sampled_time", "Hora (Lima)"],
  ["quantity", "Recipientes"],
  ["weight", "Peso (kg)"],
  ["easting", "Coordenadas Este"],
  ["northing", "Coordenadas Norte"],
];
const requiredColumns = ["client_code", "material"];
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
// Drag the right edge of a header to resize its column; double click restores it.
function ColumnResizer({ name, onResize, onReset }) {
  function start(e) {
    e.preventDefault();
    e.stopPropagation();
    const handle = e.currentTarget;
    const startX = e.clientX;
    const startWidth = handle.parentElement.getBoundingClientRect().width;
    handle.setPointerCapture(e.pointerId);
    document.body.classList.add("resizing-columns");
    const move = (event) => onResize(startWidth + event.clientX - startX);
    const end = () => {
      handle.removeEventListener("pointermove", move);
      handle.removeEventListener("pointerup", end);
      handle.removeEventListener("pointercancel", end);
      document.body.classList.remove("resizing-columns");
    };
    handle.addEventListener("pointermove", move);
    handle.addEventListener("pointerup", end);
    handle.addEventListener("pointercancel", end);
  }
  return (
    <span
      className="col-resizer"
      role="separator"
      aria-orientation="vertical"
      aria-label={"Ajustar ancho de " + name}
      title="Arrastra para ajustar el ancho. Doble clic para restablecerlo."
      tabIndex={0}
      onPointerDown={start}
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => {
        e.stopPropagation();
        onReset();
      }}
      onKeyDown={(e) => {
        if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
        e.preventDefault();
        const width =
          e.currentTarget.parentElement.getBoundingClientRect().width;
        onResize(width + (e.key === "ArrowRight" ? 10 : -10));
      }}
    />
  );
}
const minimumWidth = (key) =>
  key === "row" ? 36 : ["notes", "description"].includes(key) ? 190 : 60;
function photoSummary(photos, existing, samples) {
  const mode =
    photos.mode ??
    (existing[0]?.sample_id ? "samples" : existing.length ? "global" : "none");
  const included = (key) =>
    photos.files[key] ||
    (!photos.removed.includes(key) &&
      existing.some((f) => (f.sample_id || "global") === key));
  if (mode === "global" && included("global")) return "1 global";
  const count =
    mode === "samples"
      ? samples.filter((s) => included(s.id || s.row_key)).length
      : 0;
  return count
    ? count === 1
      ? "1 muestra con foto"
      : count + " muestras con foto"
    : "Sin fotos";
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
  const [custody, setCustody] = useState(editor.custody || null);
  const [savedChain, setSavedChain] = useState(null);
  const [uploadingChain, setUploadingChain] = useState(false);
  const [projectName, setProjectName] = useState(editor.projectName || "");
  const [originSuggested, setOriginSuggested] = useState(false);
  useEffect(() => {
    const routePath = window.location.pathname;
    return () => {
      if (window.location.pathname !== routePath) forgetEditor(editor);
    };
  }, [editor]);
  const [ready, setReady] = useState(false),
    [reviewedTasks, setReviewedTasks] = useState([]),
    [denied, setDenied] = useState(false),
    [catalog, setCatalog] = useState([]),
    [form, setForm] = useState({
      ...applicantDefaults(user),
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
    [exporting, setExporting] = useState(""),
    [code, setCode] = useState(""),
    [picker, setPicker] = useState(null),
    [widths, setWidths] = useState({}),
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
          editor.code = d.code;
          setCode(d.code || "");
          setStatus(d.status);
          setInternal(d.is_internal);
          editor.savedChain = d.custody_file ?? null;
          setSavedChain(editor.savedChain);
          setProjectName(editor.projectName ?? d.project_name ?? "");
          const f = { ...custodyValues(d), ...applicantValues(d, user) };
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
                "description",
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
  }, [editor, id, setError, user]);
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
    if (!ready || denied) return;
    editor.form = form;
    editor.photos = photos;
    editor.custody = custody;
    editor.projectName = projectName;
    editor.step = step;
    if (!editor.lastForm) editor.lastForm = form;
    if (
      status !== "DRAFT" ||
      busy ||
      (form === editor.lastForm &&
        !custody &&
        (!photos.mode || editor.lastPhotos === photos))
    )
      return;
    setSaveNotice("Cambios pendientes");
    const timer = setTimeout(() => saveRef.current(false, true), 2000);
    return () => clearTimeout(timer);
  }, [
    form,
    photos,
    custody,
    projectName,
    step,
    ready,
    status,
    busy,
    editor,
    denied,
  ]);
  function update(i, k, v) {
    setForm((f) => ({
      ...f,
      samples: f.samples.map((s, j) => (j === i ? { ...s, [k]: v } : s)),
    }));
  }
  function change(k, v) {
    if (["district", "province", "department"].includes(k))
      setOriginSuggested(false);
    setForm((f) => ({ ...f, [k]: v }));
  }
  const hasApproved = (sample) =>
    !!sample.id && reviewedTasks.some((t) => t.sample_id === sample.id);
  const errors = form.samples.map((s) => sampleErrors(s, form.samples));
  const pending = form.samples.filter((s) => !s.assay_ids.length).length;
  const [cellNotice, setCellNotice] = useErrorNotice();
  // The first marked cell may be outside the visible part of the table.
  useEffect(() => {
    if (cellNotice)
      document
        .querySelector('.sample-matrix [aria-invalid="true"]')
        ?.scrollIntoView({ block: "center", inline: "center" });
  }, [cellNotice]);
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
    const missing = missingCustody(form);
    if (!draft && missing.length) {
      setError(
        "Completa los datos de la cadena antes de enviar: " +
          missing.join(", ") +
          ".",
      );
      setStep(0);
      return;
    }
    const samples = form.samples.filter(hasSampleData);
    const incomplete = samples.some(
      (s) => Object.keys(sampleErrors(s, samples, { required: !draft })).length,
    );
    if (incomplete && !automatic) {
      setSaveNotice("Cambios pendientes");
      setShowErrors(true);
      setError("Revisa los valores de las muestras antes de guardar.");
      setCellNotice("Revisa las celdas");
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
        editor.code = data.code;
        setCode(data.code || "");
        editor.ids = new Set(data.samples.map((s) => s.id));
        editor.lastForm = incomplete ? { ...form, samples: safeSamples } : form;
      }
      if (editor.closed) return;
      if (custody && custody !== editor.syncedChain) {
        const { file } = custody;
        if (file || editor.savedChain) {
          setUploadingChain(true);
          setSaveNotice(
            file ? "Guardando cadena de custodia…" : "Retirando cadena…",
          );
          try {
            const path = "/requests/" + editor.rid + "/custody";
            const headers = { "X-Request-Version": String(editor.version) };
            const { data } = file
              ? await api.put(path, file, {
                  headers: { ...headers, "Content-Type": file.type },
                })
              : await api.delete(path, { headers });
            editor.version = data.version;
            editor.savedChain = data.custody_file;
            setSavedChain(data.custody_file);
          } finally {
            setUploadingChain(false);
          }
        }
        editor.syncedChain = custody;
        if (editor.custody === custody) editor.custody = null;
        setCustody((current) => (current === custody ? null : current));
      }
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
        notifySuccess(
          savedRequestMessage(editor.code, { status, submit, isNew: !id }),
        );
        navigate("/requests/" + editor.rid);
      } else
        setSaveNotice(
          !incomplete &&
            editor.form === form &&
            editor.photos === photos &&
            !editor.custody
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
  function resizeColumn(key, value) {
    setWidths((w) => ({
      ...w,
      [key]: Math.round(Math.min(600, Math.max(minimumWidth(key), value))),
    }));
  }
  function resetColumn(key) {
    setWidths((w) => {
      const next = { ...w };
      delete next[key];
      return next;
    });
  }
  // Inline widths override the stylesheet; frozen columns follow the widths before them.
  function colStyle(key, index) {
    const style = widths[key]
      ? { width: widths[key], minWidth: widths[key] }
      : {};
    if (index === 1 && widths.row) style.left = widths.row;
    if (index === 2 && (widths.row || widths.borehole))
      style.left = (widths.row || 44) + (widths.borehole || 150);
    return style;
  }
  const resizer = (key, name) => (
    <ColumnResizer
      name={name}
      onResize={(value) => resizeColumn(key, value)}
      onReset={() => resetColumn(key)}
    />
  );
  function removeColumn(aid) {
    const name = catalog.find((a) => a.id === aid)?.name || "este ensayo";
    if (
      status !== "DRAFT" &&
      form.samples.some((s) => s.id && s.assay_ids.includes(aid)) &&
      !window.confirm(`¿Quitar la columna y retirar ${name} de las muestras?`)
    )
      return;
    setForm((f) => ({
      ...f,
      assay_columns: f.assay_columns.filter((a) => a !== aid),
      samples: f.samples.map((s) =>
        s.assay_ids.includes(aid)
          ? { ...s, assay_ids: s.assay_ids.filter((a) => a !== aid) }
          : s,
      ),
    }));
  }
  async function exportMatrix(kind) {
    setExporting(kind);
    setError("");
    try {
      await postDownload(
        "/sample-matrix/" + kind,
        {
          code,
          ...custodyValues(form),
          draft: status === "DRAFT",
          notes: form.notes,
          target_date: form.target_date || null,
          estimated_arrival_date: form.estimated_arrival_date || null,
          project: internal
            ? projectLabel(form.project_id, projectName)
            : "Cliente externo",
          district: form.district,
          province: form.province,
          department: form.department,
          assay_columns: form.assay_columns,
          samples: form.samples.filter(hasSampleData).map((s) => ({
            ...Object.fromEntries(
              [...columns.map(([k]) => k), "description", "notes"].map((k) => [
                k,
                String(s[k] ?? ""),
              ]),
            ),
            assay_ids: s.assay_ids.filter((a) =>
              form.assay_columns.includes(a),
            ),
          })),
        },
        `muestras-${code || "borrador"}.${kind}`,
        kind === "pdf"
          ? "application/pdf"
          : "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      );
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setExporting("");
    }
  }
  if (!ready) return <Loading>Cargando solicitud y catálogo…</Loading>;
  if (denied)
    return (
      <>
        <BackLink to={`/requests/${id}`}>Volver</BackLink>
        <ErrorBox>{error}</ErrorBox>
        <Empty>
          La solicitud no se puede editar. Vuelve a la ficha para consultarla.
        </Empty>
      </>
    );
  return (
    <>
      <BackLink to={id ? `/requests/${id}` : "/requests"}>Volver</BackLink>
      <PageHead
        eyebrow="SOLICITUD DE SERVICIO"
        title={id ? "Editar solicitud" : "Nueva solicitud"}
        description="Registra las muestras que enviarás. Puedes definir sus ensayos después."
      />
      <div className="steps request-steps">
        {[
          "Datos del solicitante y del servicio",
          "Muestras y ensayos",
          "Cadena y fotografías",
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
            <CustodyForm form={form} change={change} />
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
                  label={projectLabel(form.project_id, projectName)}
                  onChange={(code, project) => {
                    setProjectName(project?.name || "");
                    const origin = project?.origin;
                    const replace = originSuggested && form.project_id !== code;
                    const base = replace
                      ? { ...form, district: "", province: "", department: "" }
                      : form;
                    const untouched = ![
                      base.district,
                      base.province,
                      base.department,
                    ].some((v) => v.trim());
                    setOriginSuggested(
                      !!origin && (untouched || originSuggested),
                    );
                    setForm(selectProject(base, code, origin));
                  }}
                />
              ) : null}
              <Field label="Fecha objetivo entrega resultados">
                <input
                  type="date"
                  value={form.target_date}
                  onChange={(e) => change("target_date", e.target.value)}
                />
              </Field>
              <Field label="Fecha estimada arribo muestra">
                <input
                  type="date"
                  value={form.estimated_arrival_date}
                  onChange={(e) =>
                    change("estimated_arrival_date", e.target.value)
                  }
                />
              </Field>
            </div>
            <h3 className="origin-label">Procedencia de las muestras</h3>
            {originSuggested && (
              <p className="muted" role="status">
                Ubicación sugerida según tus envíos de este proyecto. Verifica
                los tres campos.
              </p>
            )}
            <div className="form-grid origin-grid">
              {[
                ["district", "Distrito"],
                ["province", "Provincia"],
                ["department", "Departamento"],
              ].map(([k, l]) => (
                <Field key={k} label={l}>
                  <input
                    required
                    maxLength={100}
                    value={form[k]}
                    onChange={(e) => change(k, e.target.value)}
                  />
                </Field>
              ))}
            </div>
            <Field label="Indicaciones generales">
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
                <Button
                  busy={exporting === "pdf"}
                  disabled={!!exporting}
                  onClick={() => exportMatrix("pdf")}
                >
                  <FileDown size={16} />
                  Exportar PDF
                </Button>
                <Button
                  busy={exporting === "xlsx"}
                  disabled={!!exporting}
                  onClick={() => exportMatrix("xlsx")}
                >
                  <FileSpreadsheet size={16} />
                  Exportar Excel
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
              declarados y los ensayos aprobados no se pueden retirar.
            </p>
            <div className="table-scroll sample-matrix">
              <table>
                <thead>
                  <tr>
                    <th style={colStyle("row", 0)}>
                      Fila
                      {resizer("row", "Fila")}
                    </th>
                    {columns.map(([k, l], index) => (
                      <th key={k} style={colStyle(k, index + 1)}>
                        {l}
                        {requiredColumns.includes(k) && <RequiredMark />}
                        {resizer(k, l)}
                      </th>
                    ))}
                    {form.assay_columns.map((aid) => {
                      const assay = catalog.find((a) => a.id === aid);
                      const method = knownMethod(assay?.method);
                      return (
                        <th
                          key={aid}
                          className="assay-column"
                          style={colStyle("assay:" + aid)}
                        >
                          <span className="assay-name" title={assay?.name}>
                            {assay?.name}
                          </span>
                          {method && (
                            <small className="assay-method" title={method}>
                              {method}
                            </small>
                          )}
                          <span className="assay-tools">
                            <button
                              type="button"
                              className="icon-btn"
                              title="Asignar a todas"
                              aria-label={
                                "Asignar " +
                                (assay?.name || "ensayo") +
                                " a todas las muestras"
                              }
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
                              <CheckCheck size={14} />
                            </button>
                            <button
                              type="button"
                              className="icon-btn"
                              title="Quitar columna"
                              aria-label={
                                "Quitar columna " + (assay?.name || "ensayo")
                              }
                              disabled={reviewedTasks.some(
                                (t) => t.assay_id === aid,
                              )}
                              onClick={() => removeColumn(aid)}
                            >
                              <Trash2 size={14} />
                            </button>
                          </span>
                          {resizer("assay:" + aid, assay?.name || "ensayo")}
                        </th>
                      );
                    })}
                    <th style={colStyle("description")}>
                      Descripción de la muestra
                      {resizer("description", "Descripción de la muestra")}
                    </th>
                    <th style={colStyle("notes")}>
                      Observaciones de campo
                      {resizer("notes", "Observaciones de campo")}
                    </th>
                    <th style={colStyle("actions")}>
                      Acciones
                      {resizer("actions", "Acciones")}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {form.samples.map((s, i) => (
                    <tr key={s.id || s.row_key}>
                      <td style={colStyle("row", 0)}>
                        <small className="block">{i + 1}</small>
                      </td>
                      {columns.map(([k, l], index) => (
                        <td key={k} style={colStyle(k, index + 1)}>
                          <SampleValueInput
                            kind={k}
                            aria-label={l + " · fila " + (i + 1)}
                            aria-invalid={showErrors && !!errors[i][k]}
                            readOnly={!!s.received_at}
                            required={requiredColumns.includes(k)}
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
                        <td
                          key={aid}
                          className="assay-cell"
                          style={colStyle("assay:" + aid)}
                        >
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
                            title={
                              reviewedTasks.some(
                                (t) =>
                                  t.sample_id === s.id && t.assay_id === aid,
                              )
                                ? "Ensayo aprobado: no se puede retirar"
                                : undefined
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
                          aria-label={
                            "Descripción de la muestra · fila " + (i + 1)
                          }
                          readOnly={!!s.received_at}
                          maxLength={3000}
                          value={s.description}
                          onChange={(e) =>
                            update(i, "description", e.target.value)
                          }
                        />
                      </td>
                      <td>
                        <textarea
                          aria-label={
                            "Observaciones de campo · fila " + (i + 1)
                          }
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
                            title={
                              s.received_at
                                ? "Muestra recibida: no se puede eliminar"
                                : hasApproved(s)
                                  ? "Tiene ensayos aprobados: no se puede eliminar"
                                  : "Eliminar muestra"
                            }
                            aria-label={"Eliminar muestra fila " + (i + 1)}
                            disabled={
                              !!s.received_at ||
                              hasApproved(s) ||
                              form.samples.length === 1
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
                        {s.received_at ? (
                          <small>Recibida</small>
                        ) : (
                          hasApproved(s) && <small>Con ensayos aprobados</small>
                        )}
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
                    <td colSpan={3}>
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
                Continuar a cadena y fotografías
              </Button>
            </div>
          </>
        ) : step === 2 ? (
          <>
            <fieldset className="chain-controls" disabled={uploadingChain}>
              <ChainAttachment
                rid={editor.rid}
                saved={savedChain}
                pending={custody}
                change={setCustody}
                retrying={retrySave && status === "DRAFT"}
                retry={() => save(false, true)}
              />
            </fieldset>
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
            <CustodySummary
              data={{
                ...form,
                project_id: internal ? form.project_id : "",
                project_name: projectName,
              }}
              rid={editor.rid}
              saved={savedChain}
              pending={custody}
              review
            />
            <div className="review-summary">
              <p>
                Fotografías de las muestras:{" "}
                {photoSummary(photos, existingPhotos, form.samples)}
              </p>
              <strong>
                {form.samples.length}{" "}
                {form.samples.length === 1 ? "muestra" : "muestras"}
              </strong>{" "}
              · {form.samples.reduce((n, s) => n + s.assay_ids.length, 0)}{" "}
              ensayos
              <p>
                {pending
                  ? `${pending} muestras quedarán pendientes de definir ensayos. El laboratorio podrá registrar su recepción.`
                  : "El área comercial revisará los ensayos y te enviará la cotización por aprobar."}
              </p>
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Calicata / sondaje</th>
                    <th>Muestra</th>
                    <th>Tipo</th>
                    <th>Descripción de la muestra</th>
                    <th>Observaciones de campo</th>
                    <th>Ensayos solicitados</th>
                  </tr>
                </thead>
                <tbody>
                  {form.samples.map((s) => (
                    <tr key={s.id || s.row_key}>
                      <td>{s.borehole || "—"}</td>
                      <td>{s.client_code}</td>
                      <td>{s.material}</td>
                      <td className="comment-text">{s.description || "—"}</td>
                      <td className="comment-text">{s.notes || "—"}</td>
                      <td>
                        {s.assay_ids
                          .map(
                            (aid) =>
                              catalog.find((a) => a.id === aid)?.name ||
                              "Ensayo registrado",
                          )
                          .join(", ") || "Pendientes de definir"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="form-actions">
              <Button onClick={() => setStep(2)}>
                Volver a cadena y fotografías
              </Button>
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
    </>
  );
}
