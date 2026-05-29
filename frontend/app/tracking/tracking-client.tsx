"use client";

import axios from "axios";
import type { ReactNode } from "react";
import { useEffect, useMemo, useState } from "react";

import {
  ArrowRightLeft,
  Boxes,
  CalendarClock,
  RefreshCw,
  Save,
} from "lucide-react";

import { getBackendBaseUrl } from "@/lib/backend-url";

import type {
  Asset,
  AssetTracking,
} from "@/lib/asset";

import {
  formatValue,
  getAssetDisplayName,
} from "@/lib/asset";

import { orgConfig } from "@/lib/org";

type TrackingClientProps = {
  accessToken: string;
  currentRole: string;
  currentUsername: string;
};

const assetStatusOptions = [
  "In Use",
  "Spare",
  "Discarded",
];

const assignmentStatusOptions = [
  "Assigned",
  "Unassigned",
  "Reassigned",
];

export default function TrackingClient({
  accessToken,
}: TrackingClientProps) {
  const [assets, setAssets] = useState<Asset[]>([]);

  const [tracking, setTracking] =
    useState<AssetTracking | null>(null);

  const [selectedId, setSelectedId] =
    useState<number | null>(null);

  const [query, setQuery] = useState("");

  const [loadingAssets, setLoadingAssets] =
    useState(true);

  const [loadingTracking, setLoadingTracking] =
    useState(false);

  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");

  const [success, setSuccess] = useState("");

  const [assetStatus, setAssetStatus] =
    useState("In Use");

  const [assetStatusDate, setAssetStatusDate] =
    useState("");

  const [assignmentStatus, setAssignmentStatus] =
    useState("Assigned");

  const [
    assignmentStatusDate,
    setAssignmentStatusDate,
  ] = useState("");

  const fetchAssets = async () => {
    setLoadingAssets(true);
    setError("");

    try {
      const res = await axios.get<Asset[]>(
        `${getBackendBaseUrl()}/api/assets`,
        {
          headers: {
            Authorization: `Bearer ${accessToken}`,
          },
        }
      );

      setAssets(res.data);

      setSelectedId(
        (current) =>
          current ?? res.data?.[0]?.id ?? null
      );
    } catch (err) {
      console.error(err);

      setError("Failed to load assets.");
    } finally {
      setLoadingAssets(false);
    }
  };

  const fetchTracking = async (
    assetId: number
  ) => {
    setLoadingTracking(true);
    setError("");

    try {
      const res =
        await axios.get<AssetTracking>(
          `${getBackendBaseUrl()}/api/assets/${assetId}/tracking`,
          {
            headers: {
              Authorization: `Bearer ${accessToken}`,
            },
          }
        );

      const data = res.data;

      setTracking(data);

      setAssetStatus(
        data?.asset?.asset_status ??
          "In Use"
      );

      setAssetStatusDate(
        data?.asset?.asset_status_date ??
          ""
      );

      setAssignmentStatus(
        data?.asset?.assignment_status ??
          "Assigned"
      );

      setAssignmentStatusDate(
        data?.asset?.assignment_status_date ??
          ""
      );
    } catch (err) {
      console.error(err);

      setTracking(null);

      setError(
        "Failed to load asset tracking."
      );
    } finally {
      setLoadingTracking(false);
    }
  };

  useEffect(() => {
    fetchAssets();
  }, []);

  useEffect(() => {
    if (selectedId) {
      fetchTracking(selectedId);
    }
  }, [selectedId]);

  const filteredAssets = useMemo(() => {
    const q = query.trim().toLowerCase();

    if (!q) return assets;

    return assets.filter((asset) =>
      [
        asset.employee_name,
        asset.employee_id,
        asset.email,
        asset.serial_number,
        asset.laptop_no,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase()
        .includes(q)
    );
  }, [assets, query]);

  const stats = useMemo(() => {
    return {
      total: assets.length,

      inUse: assets.filter(
        (asset) =>
          (asset.asset_status ??
            "In Use") === "In Use"
      ).length,

      spare: assets.filter(
        (asset) =>
          asset.asset_status === "Spare"
      ).length,

      reassigned: assets.filter(
        (asset) =>
          asset.assignment_status ===
          "Reassigned"
      ).length,
    };
  }, [assets]);

  const saveTracking = async () => {
    if (!selectedId) return;

    setSaving(true);

    setError("");

    setSuccess("");

    try {
      await axios.put(
        `${getBackendBaseUrl()}/api/assets/${selectedId}/tracking`,
        {
          asset_status: assetStatus,
          asset_status_date:
            assetStatusDate,

          assignment_status:
            assignmentStatus,

          assignment_status_date:
            assignmentStatusDate,
        },
        {
          headers: {
            Authorization: `Bearer ${accessToken}`,
          },
        }
      );

      await fetchTracking(selectedId);

      await fetchAssets();

      setSuccess(
        "Tracking details updated."
      );
    } catch (err) {
      console.error(err);

      setError(
        "Failed to save tracking details."
      );
    } finally {
      setSaving(false);
    }
  };

  const selectedAsset =
    tracking?.asset ??
    assets.find(
      (asset) => asset.id === selectedId
    ) ??
    null;

  return (
    <main
      className="min-h-screen px-4 py-8"
      style={{
        color: "var(--text-strong)",
      }}
    >
      <div className="mx-auto max-w-7xl space-y-6">
        <section className="hrms-card p-8">
          <p
            className="text-xs font-semibold uppercase tracking-[0.32em]"
            style={{
              color: "var(--text-soft)",
            }}
          >
            {orgConfig.name}
          </p>

          <div className="mt-4 flex items-center justify-between">
            <h1 className="text-4xl font-black">
              Asset Tracking Center
            </h1>

            <button
              onClick={fetchAssets}
              disabled={loadingAssets}
              className="hrms-btn inline-flex items-center gap-2 px-5 py-3"
            >
              <RefreshCw size={16} />

              Refresh
            </button>
          </div>

          <div className="mt-6 grid gap-4 md:grid-cols-4">
            <MetricCard
              label="Total Assets"
              value={stats.total}
              icon={<Boxes size={16} />}
            />

            <MetricCard
              label="In Use"
              value={stats.inUse}
              icon={
                <CalendarClock size={16} />
              }
            />

            <MetricCard
              label="Spare"
              value={stats.spare}
              icon={<RefreshCw size={16} />}
            />

            <MetricCard
              label="Reassigned"
              value={stats.reassigned}
              icon={
                <ArrowRightLeft size={16} />
              }
            />
          </div>
        </section>

        {error && (
          <div className="rounded-xl bg-red-500/10 p-4 text-red-500">
            {error}
          </div>
        )}

        {success && (
          <div className="rounded-xl bg-green-500/10 p-4 text-green-500">
            {success}
          </div>
        )}

        <div className="grid gap-6 xl:grid-cols-[0.9fr,1.1fr]">
          <aside className="hrms-panel p-5">
            <input
              type="text"
              value={query}
              onChange={(e) =>
                setQuery(e.target.value)
              }
              placeholder="Search assets"
              className="hrms-input px-4 py-3"
            />

            <div className="mt-4 space-y-3">
              {filteredAssets.map((asset) => (
                <button
                  key={asset.id}
                  onClick={() =>
                    setSelectedId(asset.id)
                  }
                  className="w-full rounded-xl border p-4 text-left"
                >
                  <div className="font-semibold">
                    {getAssetDisplayName(
                      asset
                    )}
                  </div>

                  <div className="text-sm opacity-70">
                    {formatValue(
                      asset.employee_id
                    )}
                  </div>
                </button>
              ))}
            </div>
          </aside>

          <section className="hrms-card p-6">
            {selectedAsset ? (
              <>
                <h2 className="text-2xl font-black">
                  {
                    getAssetDisplayName(
                      selectedAsset
                    )
                  }
                </h2>

                <div className="mt-6 grid gap-4 md:grid-cols-2">
                  <FieldBlock label="Asset Status">
                    <select
                      value={assetStatus}
                      onChange={(e) =>
                        setAssetStatus(
                          e.target.value
                        )
                      }
                      className="hrms-input px-4 py-3"
                    >
                      {assetStatusOptions.map(
                        (option) => (
                          <option
                            key={option}
                            value={option}
                          >
                            {option}
                          </option>
                        )
                      )}
                    </select>
                  </FieldBlock>

                  <FieldBlock label="Status Date">
                    <input
                      type="date"
                      value={assetStatusDate}
                      onChange={(e) =>
                        setAssetStatusDate(
                          e.target.value
                        )
                      }
                      className="hrms-input px-4 py-3"
                    />
                  </FieldBlock>

                  <FieldBlock label="Assignment Status">
                    <select
                      value={assignmentStatus}
                      onChange={(e) =>
                        setAssignmentStatus(
                          e.target.value
                        )
                      }
                      className="hrms-input px-4 py-3"
                    >
                      {assignmentStatusOptions.map(
                        (option) => (
                          <option
                            key={option}
                            value={option}
                          >
                            {option}
                          </option>
                        )
                      )}
                    </select>
                  </FieldBlock>

                  <FieldBlock label="Assignment Date">
                    <input
                      type="date"
                      value={
                        assignmentStatusDate
                      }
                      onChange={(e) =>
                        setAssignmentStatusDate(
                          e.target.value
                        )
                      }
                      className="hrms-input px-4 py-3"
                    />
                  </FieldBlock>
                </div>

                <button
                  onClick={saveTracking}
                  disabled={
                    saving || loadingTracking
                  }
                  className="mt-6 hrms-btn hrms-btn-primary inline-flex items-center gap-2 px-4 py-3"
                >
                  <Save size={16} />

                  {saving
                    ? "Saving..."
                    : "Save Tracking"}
                </button>
              </>
            ) : (
              <div>No asset selected.</div>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}

function MetricCard({
  label,
  value,
  icon,
}: {
  label: string;
  value: number;
  icon: ReactNode;
}) {
  return (
    <div className="hrms-panel p-4">
      <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.18em]">
        {icon}
        {label}
      </div>

      <div className="mt-3 text-3xl font-black">
        {value}
      </div>
    </div>
  );
}

function FieldBlock({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <label className="space-y-2">
      <span className="text-xs font-semibold uppercase tracking-[0.18em]">
        {label}
      </span>

      {children}
    </label>
  );
}
