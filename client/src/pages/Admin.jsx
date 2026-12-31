import useErrorNotice from "../hooks/useErrorNotice";
import { useEffect, useState, useCallback } from "react";
import { Plus, Users, Building2, TestTubes } from "lucide-react";
import { api, messageOf } from "../services/api";
import { notifySuccess } from "../services/notices";
import { useSearchParams } from "react-router-dom";
import SearchSelect from "../components/SearchSelect";
import { filterAdminRows } from "../services/admin";
import { generatePassword } from "../services/passwords";
import { formatMoney } from "../services/assaySelection";
import { sortRows } from "../services/sorting";
import { useUrlSort } from "../hooks/useSort";
import {
  PageHead,
  Loading,
  Button,
  Field,
  Modal,
  ErrorBox,
  Badge,
  SortHeader,
  labels,
} from "../components/ui";
const connectionDate = new Intl.DateTimeFormat("es-PE", {
  dateStyle: "short",
  timeStyle: "short",
  hourCycle: "h23",
  timeZone: "America/Lima",
});

const adminColumns = {
  name: { value: (x) => x.name },
  detail: { value: (x) => x.email || x.method || x.tax_id },
  kind: {
    value: (x) =>
      x.roles
        ? x.roles.map((r) => labels[r]).join(" · ")
        : x.category || (x.is_internal ? "Empresa interna" : "Empresa externa"),
  },
  price: { value: (x) => x.price, type: "number" },
  min_days: { value: (x) => x.min_days, type: "number" },
  max_days: { value: (x) => x.max_days, type: "number" },
  mass: { value: (x) => x.reference_mass_kg, type: "number" },
  floor: { value: (x) => x.floor_price, type: "number" },
  connection: { value: (x) => x.last_connected_at, type: "date" },
  active: { value: (x) => (x.active ? "Habilitado" : "Deshabilitado") },
};

// The administrator hands over this temporary password; the person replaces it on first access.
function TemporaryPassword({ value, change }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }
  return (
    <div className="temporary-password">
      <Field label="Contraseña temporal">
        <input
          readOnly
          autoComplete="off"
          spellCheck={false}
          value={value}
          onFocus={(e) => e.target.select()}
        />
      </Field>
      <div className="actions">
        <Button
          type="button"
          onClick={() => {
            setCopied(false);
            change(generatePassword());
          }}
        >
          Generar otra
        </Button>
        <Button type="button" onClick={copy}>
          {copied ? "Copiada" : "Copiar"}
        </Button>
      </div>
      <p className="muted">
        Cópiala antes de guardar: no volverá a mostrarse. Entrégala a la persona
        por un medio seguro; al ingresar deberá elegir su propia contraseña.
      </p>
    </div>
  );
}

export default function Admin({ catalogOnly = false }) {
  const [params, setParams] = useSearchParams();
  const tab = catalogOnly
    ? "catalog"
    : ["users", "organizations", "catalog"].includes(params.get("tab"))
      ? params.get("tab")
      : "users";
  const [filterEpoch, setFilterEpoch] = useState(0);
  const [sort, setSort] = useUrlSort();
  const [data, setData] = useState(null),
    [modal, setModal] = useState(""),
    [form, setForm] = useState({}),
    [error, setError] = useErrorNotice(),
    [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const refresh = useCallback(() => {
    setLoading(true);
    return api
      .get("/management/data")
      .then((r) => setData(r.data))
      .catch((e) => setError(messageOf(e)))
      .finally(() => setLoading(false));
  }, [setError]);
  useEffect(() => {
    refresh();
  }, [refresh]);
  function open(type, item = {}) {
    setError("");
    setModal(type);
    setForm(
      type === "users"
        ? {
            name: "",
            email: "",
            phone: "",
            job_title: "",
            password: item.id ? "" : generatePassword(),
            organization_id: "",
            roles: ["CLIENT"],
            active: true,
            ...item,
          }
        : type === "organizations"
          ? { name: "", tax_id: "", active: true, is_internal: false, ...item }
          : type === "password"
            ? { password: generatePassword(), ...item }
            : {
                code: "",
                name: "",
                method: "",
                category: "Geotecnia",
                price: "",
                active: true,
                ...item,
              },
    );
  }
  function change(k, v) {
    setForm({ ...form, [k]: v });
  }
  async function save(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      let payload;
      if (modal === "password") {
        await api.post(`/management/users/${form.id}/password`, {
          password: form.password,
        });
      } else {
        const keys =
          modal === "users"
            ? [
                "name",
                "email",
                "phone",
                "job_title",
                "organization_id",
                "roles",
                ...(form.id ? ["active"] : ["password"]),
              ]
            : modal === "organizations"
              ? ["name", "tax_id", "active", "is_internal"]
              : [
                  "code",
                  "name",
                  "method",
                  "category",
                  "price",
                  "active",
                  "min_days",
                  "max_days",
                  "reference_mass_kg",
                  "floor_price",
                  "service_code",
                ];
        payload = Object.fromEntries(keys.map((k) => [k, form[k]]));
        if (modal === "users") {
          payload.organization_id ||= null;
          payload.phone ||= null;
        }
        if (modal === "catalog")
          for (const key of [
            "min_days",
            "max_days",
            "reference_mass_kg",
            "floor_price",
            "service_code",
          ])
            payload[key] ||= null;
        const editing = !!form.id;
        await api[editing ? "put" : "post"](
          `/management/${modal}${editing ? "/" + form.id : ""}`,
          payload,
        );
      }
      notifySuccess(
        modal === "password"
          ? "Contraseña restablecida."
          : `${{ users: "Usuario", organizations: "Empresa", catalog: "Ensayo" }[modal]}: ${form.id ? "cambios guardados" : "registro creado"}.`,
      );
      setModal("");
      await refresh();
    } catch (e) {
      setError(e.response ? messageOf(e) : e.message);
    } finally {
      setBusy(false);
    }
  }
  function field(k, l, { type = "text", required = false, max = 200 } = {}) {
    return (
      <Field label={l}>
        <input
          type={type}
          required={required}
          maxLength={max}
          value={form[k] || ""}
          onChange={(e) => change(k, e.target.value)}
        />
      </Field>
    );
  }
  if (!data)
    return (
      <>
        <ErrorBox>{error}</ErrorBox>
        {loading ? (
          <Loading>Cargando administración…</Loading>
        ) : (
          <Button onClick={refresh}>Reintentar consulta</Button>
        )}
      </>
    );
  const filtered = sortRows(
    filterAdminRows(data[tab], Object.fromEntries(params), tab),
    sort,
    adminColumns,
  );
  function filter(key, value) {
    const next = new URLSearchParams(params);
    value ? next.set(key, value) : next.delete(key);
    setParams(next, { replace: true });
  }
  return (
    <>
      <PageHead
        eyebrow="CONFIGURACIÓN DEL LABORATORIO"
        title={catalogOnly ? "Catálogo de ensayos" : "Administración"}
        description={
          catalogOnly
            ? "Crea y actualiza los ensayos que se pueden solicitar y cotizar."
            : "Gestiona empresas, personas y permisos de acceso."
        }
      >
        <Button variant="primary" onClick={() => open(tab)}>
          <Plus size={17} />
          {tab === "users"
            ? "Crear usuario"
            : catalogOnly
              ? "Crear ensayo"
              : "Agregar registro"}
        </Button>
      </PageHead>
      <ErrorBox>{error}</ErrorBox>
      {!catalogOnly && (
        <div className="tabs">
          {[
            ["users", "Usuarios", Users],
            ["organizations", "Empresas", Building2],
            ["catalog", "Catálogo", TestTubes],
          ].map(([k, l, Icon]) => (
            <button
              key={k}
              className={tab === k ? "active" : ""}
              onClick={() => {
                setParams({ tab: k }, { replace: true });
                setFilterEpoch((n) => n + 1);
              }}
            >
              <Icon size={16} />
              {l}
            </button>
          ))}
        </div>
      )}
      <div className="listing-layout">
        <aside className="card form-card filters-panel">
          <details open>
            <summary>Filtros</summary>
            <div className="filter-actions">
              <Button
                onClick={() => {
                  setParams({ tab }, { replace: true });
                  setFilterEpoch((n) => n + 1);
                }}
              >
                Borrar filtros
              </Button>
            </div>
            <div className="form-grid" key={filterEpoch}>
              <Field label="Buscar por nombre">
                <input
                  value={params.get("name") || ""}
                  onChange={(e) => filter("name", e.target.value)}
                  placeholder="Nombre"
                />
              </Field>
              {tab === "users" && (
                <>
                  <Field label="Empresa">
                    <SearchSelect
                      value={params.get("organization") || ""}
                      onChange={(v) => filter("organization", v)}
                      options={data.organizations}
                    />
                  </Field>
                  <Field label="Rol">
                    <SearchSelect
                      multiple
                      value={params.get("role") || ""}
                      onChange={(v) => filter("role", v)}
                      options={[
                        "ADMIN",
                        "MANAGER",
                        "TECH",
                        "CLIENT",
                        "QUOTER",
                      ].map((id) => ({ id, name: labels[id] }))}
                    />
                  </Field>
                </>
              )}
              {tab === "catalog" && (
                <Field label="Categoría">
                  <SearchSelect
                    value={params.get("category") || ""}
                    onChange={(v) => filter("category", v)}
                    options={[...new Set(data.catalog.map((a) => a.category))]
                      .sort()
                      .map((name) => ({ id: name, name }))}
                  />
                </Field>
              )}
              <Field label="Estado">
                <SearchSelect
                  value={params.get("active") || ""}
                  onChange={(v) => filter("active", v)}
                  options={[
                    { id: "true", name: "Habilitado" },
                    { id: "false", name: "Deshabilitado" },
                  ]}
                />
              </Field>
            </div>
          </details>
        </aside>
        <section className="card admin-table results-panel" aria-busy={loading}>
          {loading && <Loading>Actualizando registros…</Loading>}
          <div className="table-scroll">
            <table
              className={tab === "catalog" ? "admin-catalog-table" : undefined}
            >
              <thead>
                <tr>
                  <SortHeader column="name" sort={sort} onSort={setSort}>
                    Nombre
                  </SortHeader>
                  <SortHeader column="detail" sort={sort} onSort={setSort}>
                    {tab === "users"
                      ? "Correo / teléfono / empresa"
                      : tab === "catalog"
                        ? "Método"
                        : "Identificación tributaria"}
                  </SortHeader>
                  <SortHeader column="kind" sort={sort} onSort={setSort}>
                    {tab === "users"
                      ? "Permisos"
                      : tab === "organizations"
                        ? "Tipo Empresa"
                        : "Categoría"}
                  </SortHeader>
                  {tab === "catalog" &&
                    [
                      ["price", "Precio (USD)"],
                      ["min_days", "Plazo mínimo (días hábiles)"],
                      ["max_days", "Plazo máximo (días hábiles)"],
                      ["mass", "Masa de referencia (kg)"],
                      ["floor", "Precio piso (USD)"],
                    ].map(([key, label]) => (
                      <SortHeader
                        key={key}
                        column={key}
                        className="catalog-number"
                        sort={sort}
                        onSort={setSort}
                      >
                        {label}
                      </SortHeader>
                    ))}
                  {tab === "users" && (
                    <SortHeader
                      column="connection"
                      sort={sort}
                      onSort={setSort}
                    >
                      Última conexión
                    </SortHeader>
                  )}
                  <SortHeader column="active" sort={sort} onSort={setSort}>
                    Estado
                  </SortHeader>
                  <th />
                </tr>
              </thead>
              <tbody>
                {!filtered.length && (
                  <tr>
                    <td
                      colSpan={tab === "catalog" ? 10 : tab === "users" ? 6 : 5}
                    >
                      No hay registros con estos filtros.
                    </td>
                  </tr>
                )}
                {filtered.map((x) => (
                  <tr key={x.id}>
                    <td>
                      <b>{x.name}</b>
                      {tab === "catalog" && (
                        <small className="block">{x.code}</small>
                      )}
                    </td>
                    <td>
                      {x.email || x.method || x.tax_id || "—"}
                      {x.phone && <small className="block">{x.phone}</small>}
                      {tab === "users" && (
                        <small className="block">
                          {data.organizations.find(
                            (o) => o.id === x.organization_id,
                          )?.name || "Sin empresa"}
                        </small>
                      )}
                    </td>
                    <td>
                      {x.roles
                        ? x.roles.map((r) => labels[r]).join(" · ")
                        : tab === "organizations"
                          ? x.is_internal
                            ? "Empresa interna"
                            : "Empresa externa"
                          : x.category}
                    </td>
                    {tab === "catalog" && (
                      <>
                        <td className="catalog-number money-value">
                          {formatMoney(x.price)}
                        </td>
                        <td className="catalog-number">{x.min_days ?? "—"}</td>
                        <td className="catalog-number">{x.max_days ?? "—"}</td>
                        <td className="catalog-number">
                          {x.reference_mass_kg ?? "—"}
                        </td>
                        <td className="catalog-number money-value">
                          {x.floor_price == null
                            ? "—"
                            : formatMoney(x.floor_price)}
                        </td>
                      </>
                    )}
                    {tab === "users" && (
                      <td>
                        {x.last_connected_at ? (
                          <time dateTime={x.last_connected_at}>
                            {connectionDate.format(
                              new Date(x.last_connected_at),
                            )}
                          </time>
                        ) : (
                          "Sin registro"
                        )}
                      </td>
                    )}
                    <td>
                      <Badge state={x.active ? "OK" : "CANCELLED"}>
                        {x.active ? "Habilitado" : "Deshabilitado"}
                      </Badge>
                    </td>
                    <td>
                      <div className="actions">
                        <Button onClick={() => open(tab, x)}>Editar</Button>
                        {tab === "users" && (
                          <Button
                            onClick={() => open("password", { id: x.id })}
                          >
                            Restablecer contraseña
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
      {modal && (
        <Modal
          title={
            modal === "password"
              ? "Restablecer contraseña"
              : (form.id ? "Editar " : "Crear ") +
                (modal === "users"
                  ? "usuario"
                  : modal === "organizations"
                    ? "empresa"
                    : "ensayo")
          }
          onClose={() => setModal("")}
        >
          <form className="modal-body" onSubmit={save}>
            {modal !== "password" &&
              field("name", "Nombre *", { required: true })}
            {modal === "users" && (
              <>
                {field("email", "Correo electrónico *", {
                  type: "email",
                  required: true,
                })}
                {field("phone", "Teléfono (opcional)", {
                  type: "tel",
                  max: 30,
                })}
                {field("job_title", "Cargo (opcional)", { max: 150 })}
                <Field label="Empresa">
                  <select
                    value={form.organization_id || ""}
                    required={form.roles.includes("CLIENT")}
                    onChange={(e) => change("organization_id", e.target.value)}
                  >
                    <option value="">Sin empresa</option>
                    {data.organizations
                      .filter((o) => o.active || o.id === form.organization_id)
                      .map((o) => (
                        <option key={o.id} value={o.id}>
                          {o.name}
                          {o.is_internal ? " · Interna" : ""}
                        </option>
                      ))}
                  </select>
                </Field>
                <fieldset className="roles-field">
                  <legend>Roles</legend>
                  {["CLIENT", "TECH", "MANAGER", "ADMIN", "QUOTER"].map((r) => (
                    <label className="check-label" key={r}>
                      <input
                        type="checkbox"
                        checked={form.roles.includes(r)}
                        onChange={(e) =>
                          change(
                            "roles",
                            e.target.checked
                              ? [...form.roles, r]
                              : form.roles.filter((v) => v !== r),
                          )
                        }
                      />
                      {labels[r]}
                    </label>
                  ))}
                </fieldset>
              </>
            )}
            {((modal === "users" && !form.id) || modal === "password") && (
              <TemporaryPassword
                value={form.password}
                change={(value) => change("password", value)}
              />
            )}
            {modal === "organizations" && (
              <>
                {field("tax_id", "RUC o identificación tributaria (opcional)", {
                  max: 30,
                })}
                <label className="check-label">
                  <input
                    type="checkbox"
                    checked={form.is_internal}
                    onChange={(e) => change("is_internal", e.target.checked)}
                  />
                  Es la empresa interna
                </label>
                <p className="muted">
                  Solo puede haber una empresa interna. Sus clientes seleccionan
                  proyectos de AppControlHH; las demás empresas usan solicitudes
                  externas.
                </p>
              </>
            )}
            {modal === "catalog" && (
              <>
                {field("code", "Código *", { required: true, max: 30 })}
                {field("method", "Método (opcional)")}
                {field("category", "Categoría *", { required: true, max: 100 })}
                <Field label="Precio (USD) *">
                  <input
                    type="number"
                    step="0.01"
                    min="0.01"
                    required
                    value={form.price}
                    onChange={(e) => change("price", e.target.value)}
                  />
                </Field>
                <h3>Datos para cotizaciones</h3>
                {[
                  ["min_days", "Plazo mínimo (días hábiles)", "0.1"],
                  ["max_days", "Plazo máximo (días hábiles)", "0.1"],
                  ["reference_mass_kg", "Masa de referencia < 1″ (kg)", "0.01"],
                  ["floor_price", "Precio piso (USD)", "0.01"],
                ].map(([key, label, min]) => (
                  <Field key={key} label={label}>
                    <input
                      type="number"
                      min={min}
                      step="0.01"
                      value={form[key] ?? ""}
                      onChange={(e) => change(key, e.target.value)}
                    />
                  </Field>
                ))}
                <Field label="Clasificación comercial">
                  <select
                    value={form.service_code ?? ""}
                    onChange={(e) => change("service_code", e.target.value)}
                  >
                    <option value="">Ensayo</option>
                    <option value="SER-001">SER-001 · Apertura de tubos</option>
                    <option value="SER-002">SER-002 · Preparación</option>
                    <option value="SER-003">SER-003 · Salud y seguridad</option>
                    <option value="SER-004">SER-004 · Eliminación</option>
                  </select>
                </Field>
              </>
            )}
            {(modal === "organizations" ||
              modal === "catalog" ||
              (modal === "users" && form.id)) && (
              <label className="check-label">
                <input
                  type="checkbox"
                  checked={form.active}
                  onChange={(e) => change("active", e.target.checked)}
                />
                {modal === "users"
                  ? "Cuenta habilitada"
                  : "Registro habilitado"}
              </label>
            )}
            <div className="form-actions">
              <Button onClick={() => setModal("")} type="button">
                Cancelar
              </Button>
              <Button
                variant="primary"
                busy={busy}
                disabled={modal === "users" && !form.roles.length}
              >
                {modal === "password"
                  ? "Restablecer contraseña"
                  : "Guardar registro"}
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
