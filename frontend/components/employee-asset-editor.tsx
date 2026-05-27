"use client";

import axios from "axios";
import {
  Edit3,
  Eye,
  EyeOff,
  FileText,
  KeyRound,
  MonitorSmartphone,
  Save,
  Upload,
  UserRound,
  Wrench,
} from "lucide-react";
import {
  useEffect,
  useMemo,
  useState,
} from "react";

import { getBackendOrigin, getBackendBaseUrl } from "@/lib/backend-url";
import type { Asset } from "@/lib/asset";
import { formatValue, getAssetDisplayName } from "@/lib/asset";
import { prepareUploadImage } from "@/lib/image-processing";

type EmployeeAssetEditorProps = {
  accessToken: string;
  assets: Asset[];
  onAssetsUpdated?: (assets: Asset[]) => void;
};

type SelfServiceForm = {
  employee_name: string;
  email: string;
  location: string;
  other_devices: string;
  laptop_username: string;
  laptop_password: string;
};

function getSelfServiceForm(asset: Asset): SelfServiceForm {
  return {
    employee_name: asset.employee_name ?? "",
    email: asset.email ?? "",
    location: asset.location ?? "",
    other_devices: asset.other_devices ?? "",
    laptop_username: asset.laptop_username ?? "",
    laptop_password: "",
  };
}

function getImageUrl(path?: string | null) {
  if (!path) return null;

  if (
    path.startsWith("http://") ||
    path.startsWith("https://")
  ) {
    return path;
  }

  return `${getBackendOrigin()}${path}`;
}

export default function EmployeeAssetEditor({
  accessToken,
  assets,
  onAssetsUpdated,
}: EmployeeAssetEditorProps) {
  const [localAssets, setLocalAssets] =
    useState<Asset[]>(assets);

  const [selectedId, setSelectedId] =
    useState<number | null>(
      assets[0]?.id ?? null
    );

  const [form, setForm] =
    useState<SelfServiceForm>(
      getSelfServiceForm(
        assets[0] ?? ({ id: 0 } as Asset)
      )
    );

  const [saving, setSaving] =
    useState(false);

  const [uploading, setUploading] =
    useState(false);

  const [error, setError] =
    useState("");

  const [success, setSuccess] =
    useState("");

  const [showLaptopPassword, setShowLaptopPassword] =
    useState(false);

  const [laptopFrontFile, setLaptopFrontFile] =
    useState<File | null>(null);

  const [laptopRearFile, setLaptopRearFile] =
    useState<File | null>(null);

  const [mouseFile, setMouseFile] =
    useState<File | null>(null);

  const [chargerFile, setChargerFile] =
    useState<File | null>(null);

  useEffect(() => {
    setLocalAssets(assets);

    setSelectedId((current) =>
      current &&
      assets.some(
        (asset) => asset.id === current
      )
        ? current
        : assets[0]?.id ?? null
    );
  }, [assets]);

  const selectedAsset = useMemo(
    () =>
      localAssets.find(
        (asset) => asset.id === selectedId
      ) ??
      localAssets[0] ??
      null,
    [localAssets, selectedId]
  );

  useEffect(() => {
    if (selectedAsset) {
      setForm(
        getSelfServiceForm(selectedAsset)
      );
    }
  }, [selectedAsset]);

  const syncUpdatedAsset = (
    updated: Asset
  ) => {
    const updatedAssets =
      localAssets.map((asset) =>
        asset.id === updated.id
          ? updated
          : asset
      );

    setLocalAssets(updatedAssets);

    onAssetsUpdated?.(updatedAssets);
  };

  const saveAsset = async () => {
    if (!selectedAsset) return;

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      const response =
        await axios.put<Asset>(
          `${getBackendBaseUrl()}/assets/${selectedAsset.id}/self-service`,
          form,
          {
            headers: {
              Authorization: `Bearer ${accessToken}`,
            },
          }
        );

      syncUpdatedAsset(response.data);

      setForm(
        getSelfServiceForm(response.data)
      );

      setSuccess(
        "Your asset details were updated."
      );
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(
          typeof err.response?.data?.detail ===
            "string"
            ? err.response.data.detail
            : "Unable to update asset details."
        );
      } else {
        setError(
          "Unable to update asset details."
        );
      }
    } finally {
      setSaving(false);
    }
  };

  const uploadImages = async () => {
    if (!selectedAsset) return;

    if (
      !laptopFrontFile &&
      !laptopRearFile &&
      !mouseFile &&
      !chargerFile
    ) {
      setError(
        "Select at least one image before uploading."
      );

      return;
    }

    setUploading(true);
    setError("");
    setSuccess("");

    try {
      const tokenResponse =
        await axios.post<{
          upload_token: string;
        }>(
          `${getBackendBaseUrl()}/assets/${selectedAsset.id}/self-service-upload-token`,
          {},
          {
            headers: {
              Authorization: `Bearer ${accessToken}`,
            },
          }
        );

      const formData = new FormData();

      if (laptopFrontFile) {
        formData.append(
          "laptop_front",
          laptopFrontFile
        );
      }

      if (laptopRearFile) {
        formData.append(
          "laptop_rear",
          laptopRearFile
        );
      }

      if (mouseFile) {
        formData.append(
          "mouse",
          mouseFile
        );
      }

      if (chargerFile) {
        formData.append(
          "charger",
          chargerFile
        );
      }

      const uploadResponse =
        await fetch(
          `${getBackendBaseUrl()}/public/upload/${encodeURIComponent(
            tokenResponse.data.upload_token
          )}`,
          {
            method: "POST",
            body: formData,
          }
        );

      if (!uploadResponse.ok) {
        setError("Image upload failed.");
        return;
      }

      const updated =
        (await uploadResponse.json()) as Asset;

      syncUpdatedAsset(updated);

      setLaptopFrontFile(null);
      setLaptopRearFile(null);
      setMouseFile(null);
      setChargerFile(null);

      setSuccess(
        "Your asset images were uploaded."
      );
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(
          typeof err.response?.data?.detail ===
            "string"
            ? err.response.data.detail
            : "Image upload failed."
        );
      } else {
        setError("Image upload failed.");
      }
    } finally {
      setUploading(false);
    }
  };

  if (!selectedAsset) {
    return (
      <div
        className="rounded-3xl border p-8 text-center"
        style={{
          borderColor: "var(--border)",
          background: "var(--panel-muted)",
          color: "var(--text-muted)",
        }}
      >
        No editable asset details are
        available for your account.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section
        className="rounded-[24px] border p-5"
        style={{
          borderColor: "var(--border)",
          background: "var(--panel)",
        }}
      >
        <div className="flex items-center gap-2">
          <Upload
            size={18}
            style={{
              color: "var(--text-soft)",
            }}
          />

          <h4
            className="text-lg font-black"
            style={{
              color: "var(--text-strong)",
            }}
          >
            Asset Images
          </h4>
        </div>

        <p
          className="mt-2 text-sm"
          style={{
            color: "var(--text-muted)",
          }}
        >
          Upload clear photos of your
          assigned assets directly from
          your mobile camera or desktop.
        </p>

        <div className="mt-5 grid gap-4 md:grid-cols-2">
          <UploadField
            label="Laptop Front"
            onChange={setLaptopFrontFile}
            preview={getImageUrl(
              selectedAsset.laptop_front_image
            )}
          />

          <UploadField
            label="Laptop Rear"
            onChange={setLaptopRearFile}
            preview={getImageUrl(
              selectedAsset.laptop_rear_image
            )}
          />

          <UploadField
            label="Mouse"
            onChange={setMouseFile}
            preview={getImageUrl(
              selectedAsset.mouse_image
            )}
          />

          <UploadField
            label="Charger"
            onChange={setChargerFile}
            preview={getImageUrl(
              selectedAsset.charger_image
            )}
          />
        </div>

        <button
          type="button"
          onClick={uploadImages}
          disabled={uploading}
          className="mt-5 inline-flex items-center justify-center gap-2 rounded-2xl bg-sky-500 px-5 py-3 text-sm font-black text-slate-950 transition hover:bg-sky-400 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <Upload size={16} />

          {uploading
            ? "Uploading images..."
            : "Upload asset images"}
        </button>
      </section>
    </div>
  );
}

function UploadField({
  label,
  onChange,
  preview,
}: {
  label: string;
  onChange: (
    file: File | null
  ) => void;
  preview: string | null;
}) {
  const [localPreview, setLocalPreview] =
    useState<string | null>(null);

  useEffect(() => {
    return () => {
      if (localPreview) {
        URL.revokeObjectURL(localPreview);
      }
    };
  }, [localPreview]);

  const handleFileChange = async (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    const file =
      event.target.files?.[0] ?? null;
    event.target.value = "";

    if (file) {
      const processed =
        await prepareUploadImage(file);
      onChange(processed);
      const objectUrl =
        URL.createObjectURL(processed);

      setLocalPreview(objectUrl);
    } else {
      onChange(null);
      setLocalPreview(null);
    }
  };

  const imagePreview =
    localPreview || preview;

  return (
    <label className="space-y-3">
      <span
        className="text-xs font-semibold uppercase tracking-[0.18em]"
        style={{
          color: "var(--text-soft)",
        }}
      >
        {label}
      </span>

      <div
        className="rounded-2xl border p-4"
        style={{
          borderColor: "var(--border)",
          background:
            "var(--panel-muted)",
        }}
      >
        <input
          type="file"
          accept="image/*"
          capture="environment"
          onChange={handleFileChange}
          className="block w-full cursor-pointer rounded-xl border px-3 py-3 text-sm"
          style={{
            borderColor: "var(--border)",
            background:
              "var(--input-bg)",
            color: "var(--input-text)",
          }}
        />

        <p
          className="mt-2 text-[11px]"
          style={{
            color: "var(--text-soft)",
          }}
        >
          Mobile devices will open the
          camera directly. Desktop users
          can choose files normally.
        </p>

        {imagePreview ? (
          <div className="mt-4">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={imagePreview}
              alt={label}
              className="h-48 w-full rounded-2xl border object-contain"
              style={{
                borderColor:
                  "var(--border)",
                background:
                  "var(--panel)",
              }}
            />
          </div>
        ) : (
          <div
            className="mt-4 flex h-40 items-center justify-center rounded-2xl border text-sm"
            style={{
              borderColor:
                "var(--border)",
              background:
                "var(--panel)",
              color:
                "var(--text-soft)",
            }}
          >
            No image selected
          </div>
        )}
      </div>
    </label>
  );
}

function ServiceStat({
  label,
  value,
}: {
  label: string;
  value?: string | null;
}) {
  return (
    <div
      className="rounded-2xl border p-4"
      style={{
        borderColor: "var(--border)",
        background:
          "var(--panel-muted)",
      }}
    >
      <div
        className="text-xs font-semibold uppercase tracking-[0.18em]"
        style={{
          color: "var(--text-soft)",
        }}
      >
        {label}
      </div>

      <div
        className="mt-2 text-sm font-semibold"
        style={{
          color: "var(--text-strong)",
        }}
      >
        {formatValue(value)}
      </div>
    </div>
  );
}

function MetaStat({
  label,
  value,
}: {
  label: string;
  value?: string | null;
}) {
  return (
    <div>
      <div
        className="text-xs font-semibold uppercase tracking-[0.18em]"
        style={{
          color: "var(--text-soft)",
        }}
      >
        {label}
      </div>

      <div
        className="mt-1 font-semibold"
        style={{
          color: "var(--text-strong)",
        }}
      >
        {formatValue(value)}
      </div>
    </div>
  );
}
