import { useSyncExternalStore } from "react";

// Confirmation of a completed action: 3 s plus the 500 ms fade of .success-box.
// It is kept outside the pages so that it survives navigation.
let notice = null,
  timer,
  occurrence = 0;
const listeners = new Set();
function set(value) {
  notice = value;
  listeners.forEach((fn) => fn());
}
const subscribe = (fn) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
export function dismissSuccess() {
  clearTimeout(timer);
  set(null);
}
export function notifySuccess(message) {
  clearTimeout(timer);
  timer = setTimeout(dismissSuccess, 3500);
  set({ message, id: ++occurrence });
}
export const currentSuccess = () => notice;
export const useSuccessNotice = () =>
  useSyncExternalStore(subscribe, currentSuccess);

// Text after saving the request form; status is the one before saving.
export function savedRequestMessage(code, { status, submit, isNew }) {
  if (status === "DRAFT" && !submit) return `Borrador ${code} guardado.`;
  const action =
    status === "DRAFT"
      ? isNew
        ? "creada y enviada al laboratorio"
        : "enviada al laboratorio"
      : status === "OBSERVED" && submit
        ? "actualizada y enviada al laboratorio"
        : "actualizada";
  return `Solicitud ${code} ${action}.`;
}
