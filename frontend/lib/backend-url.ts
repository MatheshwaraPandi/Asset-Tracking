export function getBackendBaseUrl(): string {
  const browserUrl =
    process.env.NEXT_PUBLIC_BACKEND_API_URL ??
    "https://asset-mgmt.sgtstaging.com/api";

  const serverUrl =
    process.env.BACKEND_API_URL ??
    process.env.NEXT_PUBLIC_BACKEND_API_URL ??
    "http://asset_rmm_backend:8000/api";

  return typeof window !== "undefined" ? browserUrl : serverUrl;
}

export function getBackendOrigin(): string {
  const base = getBackendBaseUrl().trim();
  if (!base) return "";
  const withoutTrailing = base.endsWith("/") ? base.slice(0, -1) : base;
  return withoutTrailing.endsWith("/api") ? withoutTrailing.slice(0, -4) : withoutTrailing;
}
