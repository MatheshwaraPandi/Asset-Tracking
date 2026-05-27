"use client";

import { Asset } from "@/lib/asset";
import { useState } from "react";
import { ChevronDown, Power, PowerOff } from "lucide-react";

interface EmployeeGroupedInventoryProps {
  assets: Asset[];
  onAssetSelect: (asset: Asset) => void;
  selectedAssetId: number | null;
  onAssetStatusToggle: (
    assetId: number,
    isActive: boolean,
    inactiveReason?: { inactive_reason: string; inactive_reason_detail?: string }
  ) => Promise<void>;
  isTogglingStatus: boolean;
}

const INACTIVE_REASON_OPTIONS = [
  "Relieved",
  "Resigned",
  "Terminated",
  "On Leave",
  "Transferred",
  "Inactive - Temporary",
  "Asset Returned",
  "Asset Lost/Stolen",
  "Asset Damaged",
  "Other",
] as const;

export default function EmployeeGroupedInventory({
  assets,
  onAssetSelect,
  selectedAssetId,
  onAssetStatusToggle,
  isTogglingStatus,
}: EmployeeGroupedInventoryProps) {
  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(new Set());
  const [pendingInactive, setPendingInactive] = useState<null | { assetId: number; label: string }>(null);
  const [inactiveReason, setInactiveReason] = useState<(typeof INACTIVE_REASON_OPTIONS)[number]>("Relieved");
  const [inactiveReasonDetail, setInactiveReasonDetail] = useState("");

  const isAssetActive = (value: unknown) => {
    if (value === false) return false;
    if (value === true) return true;
    if (value === 0) return false;
    if (value === 1) return true;
    if (typeof value === "string") {
      const normalized = value.trim().toLowerCase();
      if (normalized === "false" || normalized === "0" || normalized === "inactive") return false;
      if (normalized === "true" || normalized === "1" || normalized === "active") return true;
    }
    return value !== false;
  };

  // Group assets by employee
  const groupedAssets = assets.reduce(
    (acc, asset) => {
      const employeeName = asset.employee_name || "Unassigned";
      const employeeId = asset.employee_id || "N/A";
      const groupKey = `${employeeName}|${employeeId}`;

      if (!acc[groupKey]) {
        acc[groupKey] = {
          name: employeeName,
          id: employeeId,
          assets: [],
          department: asset.department || "N/A",
        };
      }

      acc[groupKey].assets.push(asset);
      return acc;
    },
    {} as Record<
      string,
      {
        name: string;
        id: string;
        assets: Asset[];
        department: string;
      }
    >
  );

  const toggleGroup = (groupKey: string) => {
    const newExpanded = new Set(expandedGroups);
    if (newExpanded.has(groupKey)) {
      newExpanded.delete(groupKey);
    } else {
      newExpanded.add(groupKey);
    }
    setExpandedGroups(newExpanded);
  };

  const sortedGroups = Object.entries(groupedAssets).sort(([, a], [, b]) =>
    a.name.localeCompare(b.name)
  );

  return (
    <div className="space-y-2">
      {sortedGroups.map(([groupKey, group]) => {
        const isExpanded = expandedGroups.has(groupKey);
        const activeCount = group.assets.filter((asset) => isAssetActive(asset.is_active)).length;
        const inactiveCount = group.assets.length - activeCount;

        return (
          <div key={groupKey} className="rounded-2xl border border-white/10 bg-white/5 overflow-hidden">
            {/* Group Header */}
            <button
              onClick={() => toggleGroup(groupKey)}
              className="w-full flex items-center justify-between gap-4 p-4 hover:bg-white/10 transition-colors"
            >
              <div className="flex items-center gap-3 flex-1 min-w-0">
                <ChevronDown
                  size={18}
                  className={`transition-transform flex-shrink-0 ${
                    isExpanded ? "rotate-180" : ""
                  }`}
                />
                <div className="text-left min-w-0 flex-1">
                  <div className="text-base font-bold text-[color:var(--text-strong)] truncate">
                    {group.name}
                  </div>
                  <div className="text-xs text-slate-400 mt-0.5">
                    ID: {group.id} | Dept: {group.department}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2 text-xs text-slate-300 flex-shrink-0">
                <span className="bg-emerald-500/20 text-emerald-100 px-2.5 py-1 rounded-full">
                  Active: {activeCount}
                </span>
                {inactiveCount > 0 && (
                  <span className="bg-slate-500/20 text-slate-100 px-2.5 py-1 rounded-full">
                    Inactive: {inactiveCount}
                  </span>
                )}
              </div>
            </button>

            {/* Group Content */}
            {isExpanded && (
              <div className="border-t border-white/10 space-y-2 p-3 bg-black/20">
                {group.assets.map((asset) => {
                  const isSelected = selectedAssetId === asset.id;
                  const isActive = isAssetActive(asset.is_active);

                  return (
                    <div
                      key={asset.id}
                      className={`flex items-start justify-between gap-3 p-3 rounded-xl border transition-all ${
                        isSelected
                          ? "border-sky-400/50 bg-sky-500/10"
                          : "border-white/10 bg-white/5 hover:border-sky-300/40 hover:bg-white/10"
                      }`}
                    >
                      <button
                        onClick={() => onAssetSelect(asset)}
                        className="flex-1 text-left min-w-0"
                      >
                        <div className="text-sm font-semibold text-[color:var(--text-strong)] truncate">
                          {asset.laptop_no || `Asset #${asset.id}`}
                        </div>
                        <div className="text-xs text-slate-400 mt-1">
                          SN: {asset.serial_number || "N/A"}
                        </div>
                        <div className="text-xs text-slate-400 mt-0.5">
                          {asset.brand} {asset.model}
                        </div>
                      </button>

                      {/* Status Toggle */}
                      <button
                        onClick={async (e) => {
                          e.stopPropagation();
                          if (isActive) {
                            setPendingInactive({
                              assetId: asset.id,
                              label: asset.laptop_no || asset.serial_number || `Asset #${asset.id}`,
                            });
                            setInactiveReason("Relieved");
                            setInactiveReasonDetail("");
                            return;
                          }
                          await onAssetStatusToggle(asset.id, !isActive);
                        }}
                        disabled={isTogglingStatus}
                        className={`flex-shrink-0 p-2 rounded-lg transition-colors ${
                          isActive
                            ? "bg-emerald-500/20 text-emerald-100 hover:bg-emerald-500/30"
                            : "bg-slate-500/20 text-slate-100 hover:bg-slate-500/30"
                        } disabled:opacity-60`}
                        title={isActive ? "Active - Click to deactivate" : "Inactive - Click to activate"}
                      >
                        {isActive ? (
                          <Power size={16} />
                        ) : (
                          <PowerOff size={16} />
                        )}
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        );
      })}

      {pendingInactive ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 px-4">
          <div className="w-full max-w-md rounded-2xl border border-white/10 bg-slate-950 p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">
                  Deactivate asset
                </div>
            <div className="mt-2 text-lg font-black text-[color:var(--text-strong)]">{pendingInactive.label}</div>
                <p className="mt-2 text-sm text-slate-300">
                  Select a reason for marking this asset inactive.
                </p>
              </div>
            </div>

            <div className="mt-5 space-y-3">
              <label className="block space-y-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">Reason</span>
                <select
                  value={inactiveReason}
                  onChange={(e) =>
                    setInactiveReason(e.target.value as (typeof INACTIVE_REASON_OPTIONS)[number])
                  }
                  className="hrms-input px-4 py-3 text-sm"
                >
                  {INACTIVE_REASON_OPTIONS.map((reason) => (
                    <option key={reason} value={reason}>
                      {reason}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block space-y-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Notes (optional)
                </span>
                <textarea
                  value={inactiveReasonDetail}
                  onChange={(e) => setInactiveReasonDetail(e.target.value)}
                  placeholder="Add any additional context (ticket number, remarks...)"
                  rows={3}
                  className="hrms-input px-4 py-3 text-sm"
                />
              </label>
            </div>

            <div className="mt-6 flex flex-col gap-2 sm:flex-row sm:justify-end">
              <button
                type="button"
                onClick={() => setPendingInactive(null)}
                className="inline-flex items-center justify-center rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-sm font-semibold hover:bg-white/10"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={isTogglingStatus}
                onClick={async () => {
                  await onAssetStatusToggle(pendingInactive.assetId, false, {
                    inactive_reason: inactiveReason,
                    inactive_reason_detail: inactiveReasonDetail.trim() || undefined,
                  });
                  setPendingInactive(null);
                }}
                className="inline-flex items-center justify-center rounded-xl bg-rose-600 px-4 py-3 text-sm font-semibold text-white hover:bg-rose-500 disabled:opacity-60"
              >
                Deactivate
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
