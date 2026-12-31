import { useState } from "react";
import { Check, Circle, KeyRound } from "lucide-react";
import useErrorNotice from "../hooks/useErrorNotice";
import { api, messageOf } from "../services/api";
import { notifySuccess } from "../services/notices";
import { passwordRules, validPassword } from "../services/passwords";
import { useAuth } from "../context/AuthContext";
import { Button, ErrorBox, Field } from "../components/ui";

export default function ChangePassword() {
  const { user, accept, logout } = useAuth();
  const [password, setPassword] = useState(""),
    [confirm, setConfirm] = useState(""),
    [visible, setVisible] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useErrorNotice();
  const rules = [
    ...passwordRules.map(([label, test]) => [label, test(password)]),
    ["Ambas contraseñas coinciden", !!password && password === confirm],
  ];
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/auth/password", { password });
      accept(data);
      notifySuccess("Contraseña cambiada.");
    } catch (e) {
      setError(messageOf(e));
      setBusy(false);
    }
  }
  return (
    <div className="login-page">
      <section className="login-story">
        <img src="/logo.png" alt="Lara Consulting" />
        <span className="eyebrow">LABORATORIO LURÍN</span>
        <h1>
          Tu cuenta,
          <br />
          tu contraseña.
        </h1>
        <p>
          La contraseña que recibiste es temporal. Elige una que solo tú
          conozcas para empezar a usar el laboratorio.
        </p>
        <KeyRound size={130} strokeWidth={1} />
      </section>
      <section className="login-panel">
        <form onSubmit={submit} className="login-form">
          <h2>Elige tu contraseña</h2>
          <p className="muted">{user.name}</p>
          <input
            type="email"
            autoComplete="username"
            value={user.email}
            readOnly
            hidden
          />
          <ErrorBox>{error}</ErrorBox>
          {[
            ["Nueva contraseña", password, setPassword],
            ["Repetir contraseña", confirm, setConfirm],
          ].map(([label, value, change]) => (
            <Field label={label} key={label}>
              <input
                type={visible ? "text" : "password"}
                autoComplete="new-password"
                required
                maxLength={128}
                value={value}
                onChange={(e) => change(e.target.value)}
              />
            </Field>
          ))}
          <label className="check-label">
            <input
              type="checkbox"
              checked={visible}
              onChange={(e) => setVisible(e.target.checked)}
            />
            Mostrar contraseña
          </label>
          <ul className="password-rules" aria-label="Requisitos">
            {rules.map(([label, met]) => (
              <li key={label} className={met ? "met" : undefined}>
                {met ? <Check size={15} /> : <Circle size={15} />}
                {label}
                <span className="sr-only">
                  {met ? "cumplido" : "pendiente"}
                </span>
              </li>
            ))}
          </ul>
          <p className="muted">
            Usa una frase larga que no emplees en otros sitios, distinta de la
            contraseña temporal y sin tu nombre ni el de la empresa.
          </p>
          <Button
            variant="primary full"
            busy={busy}
            disabled={!validPassword(password) || password !== confirm}
          >
            Guardar y continuar
          </Button>
          <button type="button" className="link-button" onClick={logout}>
            Cerrar sesión
          </button>
        </form>
      </section>
    </div>
  );
}
