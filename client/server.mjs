import express from "express";
import compression from "compression";
import helmet from "helmet";
import http from "node:http";
import https from "node:https";
import { rateLimit } from "express-rate-limit";
import { createProxyMiddleware } from "http-proxy-middleware";
import path from "node:path";
import { fileURLToPath } from "node:url";
const target = process.env.API_TARGET;
if (
  !target ||
  (process.env.NODE_ENV === "production" &&
    (!target.startsWith("https://") || !process.env.FUNCTION_PROXY_KEY))
)
  throw new Error("Configure API_TARGET and server-side FUNCTION_PROXY_KEY");
const targetUrl = new URL(target);
if (
  !["http:", "https:"].includes(targetUrl.protocol) ||
  targetUrl.username ||
  targetUrl.password ||
  targetUrl.pathname !== "/" ||
  targetUrl.search ||
  targetUrl.hash
)
  throw new Error("API_TARGET must be an origin without credentials or path");
// Reuse TLS connections to Functions instead of a new handshake per API call;
// idle sockets close before the platform drops them.
const agent = new (targetUrl.protocol === "https:" ? https : http).Agent({
  keepAlive: true,
  maxSockets: 50,
  timeout: 30000,
});
const app = express();
app.disable("x-powered-by");
app.set("trust proxy", 1);
app.use(
  helmet({
    contentSecurityPolicy: {
      directives: {
        defaultSrc: ["'self'"],
        scriptSrc: ["'self'"],
        styleSrc: ["'self'", "'unsafe-inline'"],
        imgSrc: ["'self'", "data:", "blob:"],
        connectSrc: ["'self'"],
        objectSrc: ["'none'"],
        frameAncestors: ["'none'"],
      },
    },
    referrerPolicy: { policy: "no-referrer" },
  }),
);
app.use(compression());
app.get("/healthz", (_req, res) =>
  res.set("Cache-Control", "no-store").json({ ok: true }),
);
app.use(
  "/api",
  rateLimit({
    windowMs: 60 * 1000,
    limit: 300,
    standardHeaders: "draft-8",
    legacyHeaders: false,
    message: {
      error: "Demasiadas solicitudes. Intenta nuevamente en unos momentos.",
    },
  }),
);
app.use(
  "/api/auth",
  rateLimit({
    windowMs: 15 * 60 * 1000,
    limit: 60,
    standardHeaders: "draft-8",
    legacyHeaders: false,
    message: { error: "Demasiados intentos. Espera unos minutos." },
  }),
);
app.use(
  createProxyMiddleware({
    pathFilter: "/api",
    target,
    agent,
    changeOrigin: true,
    proxyTimeout: 60000,
    on: {
      proxyRes(proxyRes, req) {
        if (req.proxyStarted !== undefined) {
          const timings = proxyRes.headers["server-timing"];
          proxyRes.headers["server-timing"] =
            (timings ? timings + ", " : "") +
            "proxy;dur=" +
            (performance.now() - req.proxyStarted).toFixed(1);
        }
      },
      proxyReq(proxyReq, req) {
        if (req.method === "GET" && req.url.split("?")[0] === "/api/requests")
          req.proxyStarted = performance.now();
        proxyReq.removeHeader("x-functions-key");
        proxyReq.setHeader(
          "x-functions-key",
          process.env.FUNCTION_PROXY_KEY || "",
        );
      },
      error(_err, _req, res) {
        res.writeHead(502, { "Content-Type": "application/json" });
        res.end(
          JSON.stringify({
            error: "El servicio no está disponible temporalmente.",
          }),
        );
      },
    },
  }),
);
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "dist");
// Vite names build assets by content hash, so they never change in place.
app.use(
  "/assets",
  express.static(path.join(root, "assets"), {
    index: false,
    immutable: true,
    maxAge: "1y",
  }),
);
app.use(express.static(root, { index: false, maxAge: "1h" }));
app.get("/{*path}", (_req, res) => {
  res.set("Cache-Control", "no-store");
  res.sendFile(path.join(root, "index.html"));
});
app.listen(Number(process.env.PORT || 8080), "0.0.0.0");
