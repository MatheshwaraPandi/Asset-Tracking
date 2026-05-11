export function getBackendBaseUrl(): string {
  if (typeof window !== "undefined") {
    return "https://asset-mgmt.sgtstaging.com/api";
  }

  return "http://asset_rmm_backend:8000/api";
}
