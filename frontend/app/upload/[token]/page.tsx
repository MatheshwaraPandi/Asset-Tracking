"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import { Camera, Image as ImageIcon, UploadCloud } from "lucide-react";

import { getBackendBaseUrl } from "@/lib/backend-url";
import { prepareUploadImage } from "@/lib/image-processing";

type UploadInfo = {
  id: number;
  employee_name?: string | null;
  employee_id?: string | null;
  serial_number?: string | null;
  laptop_front_image?: string | null;
  laptop_rear_image?: string | null;
  mouse_image?: string | null;
  charger_image?: string | null;
};

function v(value: unknown) {
  if (value === null || value === undefined || value === "") return "-";
  return String(value);
}

export default function UploadPage() {
  const params = useParams<{ token: string }>();
  const token = params.token;

  const [info, setInfo] = useState<UploadInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [laptopFront, setLaptopFront] = useState<File | null>(null);
  const [laptopRear, setLaptopRear] = useState<File | null>(null);
  const [mouse, setMouse] = useState<File | null>(null);
  const [charger, setCharger] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [autoUpload, setAutoUpload] = useState(true);
  const [uploadingField, setUploadingField] = useState<null | "laptop_front" | "laptop_rear" | "mouse" | "charger">(null);

  const anySelected = useMemo(
    () => Boolean(laptopFront || laptopRear || mouse || charger),
    [laptopFront, laptopRear, mouse, charger]
  );

  useEffect(() => {
    if (!token) return;

    const run = async () => {
      setLoading(true);
      setError("");
      try {
        const res = await fetch(
          `${getBackendBaseUrl()}/api/public/upload/${encodeURIComponent(token)}`,
          { cache: "no-store" }
        );

        if (!res.ok) {
          setError("Upload link is invalid or expired.");
          setInfo(null);
          return;
        }

        setInfo((await res.json()) as UploadInfo);
      } catch {
        setError("Failed to load upload details.");
      } finally {
        setLoading(false);
      }
    };

    run();
  }, [token]);

  const uploadField = async (
    field: "laptop_front" | "laptop_rear" | "mouse" | "charger",
    file: File
  ) => {
    if (!token) return;
    setUploading(true);
    setUploadingField(field);
    setError("");
    setSuccess("");

    try {
      const form = new FormData();
      form.append(field, file);

      const res = await fetch(
        `${getBackendBaseUrl()}/api/public/upload/${encodeURIComponent(token)}`,
        {
          method: "POST",
          body: form,
        }
      );

      if (!res.ok) {
        const text = await res.text();
        setError(text || "Upload failed.");
        return;
      }

      const updated = (await res.json()) as UploadInfo;
      setInfo((prev) => (prev ? { ...prev, ...updated } : updated));
      setSuccess("Uploaded successfully.");
    } catch {
      setError("Upload failed. Please try again.");
    } finally {
      setUploading(false);
      setUploadingField(null);
    }
  };

  const processImage = async (file: File) =>
    prepareUploadImage(file, {
      maxBytes: 2 * 1024 * 1024, // 2MB (industry-typical for mobile uploads)
      maxDimension: 1600, // good balance for asset photos
    });

  const handleUpload = async () => {
    if (!token) return;
    if (!anySelected) {
      setError("Please select at least one image.");
      return;
    }

    setUploading(true);
    setError("");
    setSuccess("");

    try {
      const form = new FormData();
      if (laptopFront) form.append("laptop_front", laptopFront);
      if (laptopRear) form.append("laptop_rear", laptopRear);
      if (mouse) form.append("mouse", mouse);
      if (charger) form.append("charger", charger);

      const res = await fetch(
        `${getBackendBaseUrl()}/api/public/upload/${encodeURIComponent(token)}`,
        {
          method: "POST",
          body: form,
        }
      );

      if (!res.ok) {
        const text = await res.text();
        setError(text || "Upload failed.");
        return;
      }

      const updated = (await res.json()) as UploadInfo;
      setInfo((prev) => (prev ? { ...prev, ...updated } : updated));
      setSuccess("Uploaded successfully. You can close this page.");

      setLaptopFront(null);
      setLaptopRear(null);
      setMouse(null);
      setCharger(null);
    } catch {
      setError("Upload failed. Please try again.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <main className="min-h-screen px-4 py-10">
      <div className="mx-auto max-w-2xl space-y-6">
        <header className="rounded-2xl border border-slate-800 bg-slate-950/30 p-6">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-sky-300">
            Employee Upload
          </p>
          <h1 className="mt-3 text-2xl font-black">Upload Asset Images</h1>
          <p className="mt-2 text-sm text-slate-300">
            Upload photos of the laptop and accessories. Only PNG/JPG supported.
          </p>
        </header>

        {loading ? (
          <div className="rounded-2xl border border-slate-800 bg-slate-950/30 p-6 text-slate-300">
            Loading...
          </div>
        ) : null}

        {error ? (
          <div className="rounded-2xl border border-rose-800/60 bg-rose-950/30 p-4 text-sm text-rose-200">
            {error}
          </div>
        ) : null}

        {success ? (
          <div className="rounded-2xl border border-emerald-800/60 bg-emerald-950/30 p-4 text-sm text-emerald-200">
            {success}
          </div>
        ) : null}

        {info ? (
          <section className="rounded-2xl border border-slate-800 bg-slate-950/30 p-6">
            <div className="grid gap-2 text-sm text-slate-200">
              <div>
                <span className="text-slate-400">Asset ID:</span> {v(info.id)}
              </div>
              <div>
                <span className="text-slate-400">Employee:</span> {v(info.employee_name)} ({v(info.employee_id)})
              </div>
              <div>
                <span className="text-slate-400">Serial:</span> {v(info.serial_number)}
              </div>
            </div>

            <div className="mt-6 flex flex-col gap-3 rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-slate-200">
              <label className="flex items-center gap-3">
                <input
                  type="checkbox"
                  checked={autoUpload}
                  onChange={(e) => setAutoUpload(e.target.checked)}
                  className="h-4 w-4"
                />
                <span className="font-semibold">Auto-upload after camera capture</span>
              </label>
              <p className="text-xs text-slate-400">
                Use “Take photo” on mobile to capture with the camera and upload instantly.
              </p>
            </div>

            <div className="mt-4 grid gap-4">
              <ImageInputCard
                title="Laptop front view"
                selectedName={laptopFront?.name ?? ""}
                disabled={uploading}
                busy={uploadingField === "laptop_front"}
                onPick={async (file, source) => {
                  const processed = await processImage(file);
                  setLaptopFront(processed);
                  if (autoUpload && source === "camera") {
                    await uploadField("laptop_front", processed);
                    setLaptopFront(null);
                  }
                }}
              />

              <ImageInputCard
                title="Laptop rear view"
                selectedName={laptopRear?.name ?? ""}
                disabled={uploading}
                busy={uploadingField === "laptop_rear"}
                onPick={async (file, source) => {
                  const processed = await processImage(file);
                  setLaptopRear(processed);
                  if (autoUpload && source === "camera") {
                    await uploadField("laptop_rear", processed);
                    setLaptopRear(null);
                  }
                }}
              />

              <ImageInputCard
                title="Mouse image"
                selectedName={mouse?.name ?? ""}
                disabled={uploading}
                busy={uploadingField === "mouse"}
                onPick={async (file, source) => {
                  const processed = await processImage(file);
                  setMouse(processed);
                  if (autoUpload && source === "camera") {
                    await uploadField("mouse", processed);
                    setMouse(null);
                  }
                }}
              />

              <ImageInputCard
                title="Laptop charger image"
                selectedName={charger?.name ?? ""}
                disabled={uploading}
                busy={uploadingField === "charger"}
                onPick={async (file, source) => {
                  const processed = await processImage(file);
                  setCharger(processed);
                  if (autoUpload && source === "camera") {
                    await uploadField("charger", processed);
                    setCharger(null);
                  }
                }}
              />
            </div>

            <button
              onClick={handleUpload}
              disabled={uploading}
              className="mt-6 inline-flex w-full items-center justify-center rounded-xl bg-sky-600 px-4 py-3 text-sm font-black text-white hover:bg-sky-500 disabled:opacity-60"
            >
              <UploadCloud className="mr-2" size={18} />
              {uploading ? "Uploading..." : "Upload selected images"}
            </button>

            <p className="mt-3 text-xs text-slate-400">
              Tip: you can upload again later using the same link to replace images.
            </p>
          </section>
        ) : null}
      </div>
    </main>
  );
}

function ImageInputCard({
  title,
  selectedName,
  disabled,
  busy,
  onPick,
}: {
  title: string;
  selectedName: string;
  disabled: boolean;
  busy: boolean;
  onPick: (file: File, source: "camera" | "file") => Promise<void> | void;
}) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
      <div className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">{title}</div>
      <div className="mt-2 text-xs text-slate-300">
        {busy ? "Uploading..." : selectedName ? `Selected: ${selectedName}` : "No image selected yet."}
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-white/10 bg-black/20 px-4 py-2 text-sm font-semibold hover:bg-black/30">
          <Camera size={16} />
          Take photo
          <input
            disabled={disabled}
            type="file"
            accept="image/*"
            capture="environment"
            className="sr-only"
            onChange={async (e) => {
              const file = e.target.files?.[0] ?? null;
              e.target.value = "";
              if (!file) return;
              await onPick(file, "camera");
            }}
          />
        </label>

        <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-white/10 bg-black/20 px-4 py-2 text-sm font-semibold hover:bg-black/30">
          <ImageIcon size={16} />
          Choose file
          <input
            disabled={disabled}
            type="file"
            accept="image/*"
            className="sr-only"
            onChange={async (e) => {
              const file = e.target.files?.[0] ?? null;
              e.target.value = "";
              if (!file) return;
              await onPick(file, "file");
            }}
          />
        </label>
      </div>
    </div>
  );
}
