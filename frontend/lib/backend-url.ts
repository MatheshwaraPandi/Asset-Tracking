export function getBackendBaseUrl(): string {
  const browserUrl =
    process.env.NEXT_PUBLIC_BACKEND_API_URL ??
    "https://asset-mgmt.sgtstaging.com";

  const serverUrl =
    process.env.BACKEND_API_URL ??
    process.env.NEXT_PUBLIC_BACKEND_API_URL ??
    "http://asset_rmm_backend:8000";

  const rawUrl = typeof window !== "undefined" ? browserUrl : serverUrl;

  return rawUrl.replace(/\/api\/?$/, "").replace(/\/$/, "");
}

export function getBackendOrigin(): string {
  try {
    const base = getBackendBaseUrl();
    return new URL(base).origin;
  } catch {
    return "";
  }
}
