import { useSyncExternalStore } from "react";
let pending = 0;
const listeners = new Set();
const notify = () => listeners.forEach((fn) => fn());
const subscribe = (fn) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
export const useNetworkBusy = () =>
  useSyncExternalStore(subscribe, () => pending > 0);
function done(config) {
  if (config?._tracked) {
    config._tracked = false;
    pending = Math.max(0, pending - 1);
    notify();
  }
}
import axios from "axios";
let csrf = "";
export function setCsrf(value) {
  clearReads();
  csrf = value || "";
}
export const api = axios.create({
  baseURL: "/api",
  withCredentials: true,
  timeout: 60000,
});
api.interceptors.request.use((config) => {
  config._tracked = true;
  pending += 1;
  notify();
  if (config.method !== "get" && csrf) config.headers["X-CSRF-Token"] = csrf;
  return config;
});
api.interceptors.response.use(
  (r) => {
    done(r.config);
    if (r.config.method !== "get") clearReads();
    return r;
  },
  (error) => {
    done(error.config);
    if (
      error.response?.status === 401 &&
      !error.config?.url?.startsWith("/auth/login")
    )
      window.dispatchEvent(new Event("session-expired"));
    return Promise.reject(error);
  },
);
export const messageOf = (e) =>
  e.response?.data?.error ||
  "No fue posible conectar con el laboratorio. Inténtalo nuevamente.";
// Without a type the file keeps the format sent by the server, which also gives its extension.
export async function fetchPdf(
  path,
  name,
  preview = false,
  type = "application/pdf",
) {
  const popup = preview ? window.open("about:blank", "_blank") : null;
  if (popup) popup.opener = null;
  try {
    const { data } = await api.get(path, { responseType: "blob" });
    const url = URL.createObjectURL(type ? new Blob([data], { type }) : data);
    if (popup) popup.location.href = url;
    else {
      const a = document.createElement("a");
      a.href = url;
      a.download = type ? name : name + "." + data.type.split("/")[1];
      a.click();
    }
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  } catch (error) {
    if (popup) popup.close();
    throw error;
  }
}
export async function postDownload(path, payload, name, type) {
  let data;
  try {
    ({ data } = await api.post(path, payload, { responseType: "blob" }));
  } catch (error) {
    // Blob responses hide the JSON error message expected by messageOf.
    if (error.response?.data instanceof Blob)
      try {
        error.response.data = JSON.parse(await error.response.data.text());
      } catch {
        error.response.data = {};
      }
    throw error;
  }
  const url = URL.createObjectURL(new Blob([data], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
export function download(id, name, preview = false) {
  return fetchPdf(`/reports/${id}/download`, name, preview);
}

const reads = new Map();
const pendingReads = new Map();
let generation = 0;
function clearReads() {
  generation++;
  reads.clear();
  pendingReads.clear();
}
const cacheable =
  /^\/(requests|projects|catalog|technicians|work|reports|filter-options|quotes)(\?|$)/;
const get = api.get.bind(api);
function readKey(path, config) {
  return path + "|" + JSON.stringify(config?.params || {});
}
export function peekRead(path) {
  return reads.get(readKey(path))?.response.data;
}
api.get = (path, config) => {
  if (!cacheable.test(path) || config?.signal || config?.responseType)
    return get(path, config);
  const key = readKey(path, config),
    entry = reads.get(key);
  if (entry && Date.now() - entry.at < 30000)
    return Promise.resolve(entry.response);
  if (pendingReads.has(key)) return pendingReads.get(key);
  const epoch = generation;
  const request = get(path, config)
    .then((response) => {
      if (epoch === generation) {
        if (reads.size >= 100) reads.delete(reads.keys().next().value);
        reads.set(key, { response, at: Date.now() });
      }
      return response;
    })
    .finally(() => {
      if (pendingReads.get(key) === request) pendingReads.delete(key);
    });
  pendingReads.set(key, request);
  return request;
};
