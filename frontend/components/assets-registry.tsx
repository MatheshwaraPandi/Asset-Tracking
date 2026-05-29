"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { Download, Search } from "lucide-react";

import type { Asset } from "@/lib/asset";
import { formatValue, getAssetDisplayName, isInServiceStatus } from "@/lib/asset";

type ServiceFilter = "all" | "in_service" | "not_in_service";
type AssignmentFilter = "all" | "assigned" | "unassigned";

function toCsvValue(value: unknown) {
  if (value === null || value === undefined) return "";
  const text = String(value);

  if (text.includes('"') || text.includes(",") || text.includes("\n")) {
    return `"${text.replaceAll('"', '""')}"`;
  }

  return text;
}

function downloadCsv(filename: string, rows: Record<string, unknown>[]) {
  if (rows.length === 0) return;

  const headers = Object.keys(rows[0] ?? {});

  const csv = [
    headers.map(toCsvValue).join(","),
    ...rows.map((row) =>
      headers.map((header) => toCsvValue(row[header])).join(",")
    ),
  ].join("\n");

  const blob = new Blob([csv], {
    type: "text/csv;charset=utf-8",
  });

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();

  URL.revokeObjectURL(url);
}

function Badge({
  label,
  tone,
}: {
  label: string;
  tone: "emerald" | "amber" | "slate" | "sky";
}) {
  const styles =
    tone === "emerald"
      ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-200 border-emerald-500/20"
      : tone === "amber"
      ? "bg-amber-500/10 text-amber-700 dark:text-amber-200 border-amber-500/20"
      : tone === "sky"
      ? "bg-sky-500/10 text-sky-700 dark:text-sky-200 border-sky-500/20"
      : "bg-slate-500/10 text-slate-700 dark:text-slate-200 border-slate-500/20";

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-semibold ${styles}`}
    >
      {label}
    </span>
  );
}

export default function AssetsRegistry({
  assets,
}: {
  assets: Asset[];
}) {
  const [query, setQuery] = useState("");
  const [serviceFilter, setServiceFilter] =
    useState<ServiceFilter>("all");
  const [assignmentFilter, setAssignmentFilter] =
    useState<AssignmentFilter>("all");

  const normalizedQuery = query.trim().toLowerCase();

  const filtered = useMemo(() => {
    return assets
      .filter((asset) => {
        const matchesQuery =
          normalizedQuery.length === 0 ||
          [
            asset.employee_name,
            asset.employee_id,
            asset.email,
            asset.department,
            asset.location,
            asset.laptop_no,
            asset.serial_number,
            asset.hostname,
            asset.brand,
            asset.model,
            asset.service_status,
          ]
            .filter(Boolean)
            .some((value) =>
              String(value).toLowerCase().includes(normalizedQuery)
            );

        if (!matchesQuery) return false;

        const isAssigned = Boolean(
          asset.employee_name ||
            asset.employee_id ||
            asset.email
        );

        if (assignmentFilter === "assigned" && !isAssigned)
          return false;

        if (assignmentFilter === "unassigned" && isAssigned)
          return false;

        const inService = isInServiceStatus(
          asset.service_status
        );

        if (serviceFilter === "in_service" && !inService)
          return false;

        if (serviceFilter === "not_in_service" && inService)
          return false;

        return true;
      })
      .sort((a, b) => {
        const aDate = a.last_updated
          ? new Date(a.last_updated).getTime()
          : 0;

        const bDate = b.last_updated
          ? new Date(b.last_updated).getTime()
          : 0;

        return bDate - aDate;
      });
  }, [
    assets,
    assignmentFilter,
    normalizedQuery,
    serviceFilter,
  ]);

  const counts = useMemo(() => {
    const assigned = assets.filter(
      (asset) =>
        asset.employee_name ||
        asset.employee_id ||
        asset.email
    ).length;

    const inService = assets.filter((asset) =>
      isInServiceStatus(asset.service_status)
    ).length;

    const invoices = assets.filter(
      (asset) => asset.service_invoice_path
    ).length;

    return {
      assigned,
      inService,
      invoices,
    };
  }, [assets]);

  const handleExport = () => {
    const rows = filtered.map((asset) => ({
      id: asset.id,
      employee_name: asset.employee_name ?? "",
      employee_id: asset.employee_id ?? "",
      email: asset.email ?? "",
      department: asset.department ?? "",
      location: asset.location ?? "",
      assignment_status: asset.assignment_status ?? "",
      asset_status: asset.asset_status ?? "",
      laptop_no: asset.laptop_no ?? "",
      serial_number: asset.serial_number ?? "",
      hostname: asset.hostname ?? "",
      service_status: asset.service_status ?? "",
      service_vendor: asset.service_vendor ?? "",
      invoice_uploaded: asset.service_invoice_path
        ? "yes"
        : "no",
      last_updated: asset.last_updated ?? "",
    }));

    downloadCsv(
      `assets-${new Date().toISOString().slice(0, 10)}.csv`,
      rows
    );
  };

  return (
    <section className="hrms-card p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <h2
            className="text-xl font-black"
            style={{ color: "var(--text-strong)" }}
          >
            All Assets
          </h2>

          <p
            className="mt-1 text-sm"
            style={{ color: "var(--text-muted)" }}
          >
            {assets.length} total · {counts.assigned} assigned ·{" "}
            {counts.inService} in service ·{" "}
            {counts.invoices} invoices
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative">
            <Search
              size={16}
              className="absolute left-3 top-1/2 -translate-y-1/2"
              style={{ color: "var(--text-soft)" }}
            />

            <input
              value={query}
              onChange={(event) =>
                setQuery(event.target.value)
              }
              placeholder="Search employee, laptop, serial, hostname…"
              className="h-11 w-full min-w-[280px] rounded-2xl border pl-10 pr-4 text-sm outline-none"
              style={{
                borderColor: "var(--border)",
                background: "var(--panel-muted)",
                color: "var(--text-strong)",
              }}
            />
          </div>

          <select
            value={assignmentFilter}
            onChange={(event) =>
              setAssignmentFilter(
                event.target.value as AssignmentFilter
              )
            }
            className="h-11 rounded-2xl border px-3 text-sm outline-none"
            style={{
              borderColor: "var(--border)",
              background: "var(--panel-muted)",
              color: "var(--text-strong)",
            }}
          >
            <option value="all">All assignments</option>
            <option value="assigned">Assigned</option>
            <option value="unassigned">Unassigned</option>
          </select>

          <select
            value={serviceFilter}
            onChange={(event) =>
              setServiceFilter(
                event.target.value as ServiceFilter
              )
            }
            className="h-11 rounded-2xl border px-3 text-sm outline-none"
            style={{
              borderColor: "var(--border)",
              background: "var(--panel-muted)",
              color: "var(--text-strong)",
            }}
          >
            <option value="all">All service</option>
            <option value="in_service">In service</option>
            <option value="not_in_service">
              Not in service
            </option>
          </select>

          <button
            onClick={handleExport}
            className="hrms-btn inline-flex h-11 items-center gap-2 rounded-2xl px-4 text-sm font-semibold"
          >
            <Download size={16} />
            Export CSV
          </button>
        </div>
      </div>

      <div className="mt-5 overflow-x-auto rounded-3xl border [border-color:var(--border)] bg-[color:var(--surface)]">
        <table className="w-full min-w-[1060px] text-left text-sm">
          <thead
            style={{
              background: "var(--panel-muted)",
              color: "var(--text-muted)",
            }}
          >
            <tr>
              <th className="p-4">Assignee</th>
              <th className="p-4">Department</th>
              <th className="p-4">Device</th>
              <th className="p-4">Serial</th>
              <th className="p-4">Status</th>
              <th className="p-4">Service</th>
              <th className="p-4">Invoice</th>
              <th className="p-4">Open</th>
            </tr>
          </thead>

          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td
                  className="p-8 text-center text-sm"
                  colSpan={8}
                  style={{ color: "var(--text-soft)" }}
                >
                  No assets match your search / filters.
                </td>
              </tr>
            ) : (
              filtered.map((asset) => {
                const assigned = Boolean(
                  asset.employee_name ||
                    asset.employee_id ||
                    asset.email
                );

                const serviceTone = isInServiceStatus(
                  asset.service_status
                )
                  ? "amber"
                  : "emerald";

                return (
                  <tr
                    key={asset.id}
                    className="border-t hover:bg-[color:var(--panel-muted)]"
                    style={{
                      borderColor: "var(--border)",
                    }}
                  >
                    <td className="p-4">
                      <div
                        className="font-semibold"
                        style={{
                          color: "var(--text-strong)",
                        }}
                      >
                        {getAssetDisplayName(asset)}
                      </div>

                      <div
                        className="mt-1 text-xs"
                        style={{
                          color: "var(--text-soft)",
                        }}
                      >
                        {formatValue(asset.employee_id)} ·{" "}
                        {formatValue(asset.email)}
                      </div>
                    </td>

                    <td
                      className="p-4"
                      style={{
                        color: "var(--text-muted)",
                      }}
                    >
                      {formatValue(asset.department)}

                      <div
                        className="mt-1 text-xs"
                        style={{
                          color: "var(--text-soft)",
                        }}
                      >
                        {formatValue(asset.location)}
                      </div>
                    </td>

                    <td
                      className="p-4"
                      style={{
                        color: "var(--text-muted)",
                      }}
                    >
                      <div
                        className="font-semibold"
                        style={{
                          color: "var(--text-strong)",
                        }}
                      >
                        {formatValue(asset.laptop_no)}
                      </div>

                      <div
                        className="mt-1 text-xs"
                        style={{
                          color: "var(--text-soft)",
                        }}
                      >
                        {formatValue(asset.hostname)}
                      </div>
                    </td>

                    <td className="p-4 font-mono text-sky-600 dark:text-sky-300">
                      {formatValue(asset.serial_number)}
                    </td>

                    <td className="p-4">
                      <div className="flex flex-wrap gap-2">
                        <Badge
                          label={
                            assigned
                              ? "Assigned"
                              : "Unassigned"
                          }
                          tone={
                            assigned
                              ? "emerald"
                              : "slate"
                          }
                        />

                        <Badge
                          label={String(
                            formatValue(asset.asset_status)
                          )}
                          tone="sky"
                        />
                      </div>
                    </td>

                    <td className="p-4">
                      <Badge
                        label={String(
                          formatValue(asset.service_status)
                        )}
                        tone={serviceTone}
                      />
                    </td>

                    <td
                      className="p-4"
                      style={{
                        color: "var(--text-muted)",
                      }}
                    >
                      {asset.service_invoice_path
                        ? "Uploaded"
                        : "-"}
                    </td>

                    <td className="p-4">
                      <Link
                        href={`/asset/${asset.id}`}
                        className="block underline underline-offset-4"
                        style={{
                          color: "var(--accent)",
                        }}
                      >
                        Asset Card
                      </Link>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
