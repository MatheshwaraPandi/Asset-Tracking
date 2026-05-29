import AccordionSection from "@/components/accordion-section";
import { getServerSession } from "next-auth";
import { redirect } from "next/navigation";

import { authOptions } from "@/lib/auth";
import { getBackendBaseUrl } from "@/lib/backend-url";
import type { Asset } from "@/lib/asset";
import { resolveAssetImageUrl } from "@/lib/asset";
import { formatValue, getAssetDisplayName, getServiceStatusLabel } from "@/lib/asset";

type PageProps = {
  params: Promise<{ id: string }>;
};

// =========================================================
// FIXED API CALL
// =========================================================
async function getAsset(id: string, accessToken: string): Promise<Asset | null> {
  const response = await fetch(
    `${getBackendBaseUrl()}/api/assets/${encodeURIComponent(id)}`,
    {
      cache: "no-store",
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  if (!response.ok) return null;

  return (await response.json()) as Asset;
}

function imgUrl(path: string | null | undefined) {
  return resolveAssetImageUrl(path) ?? null;
}

export default async function AssetPage(props: PageProps) {
  const { id } = await props.params;

  const session = await getServerSession(authOptions);

  if (!session?.accessToken) {
    redirect("/login");
  }

  const asset = await getAsset(id, session.accessToken);

  if (!asset) {
    return (
      <main className="min-h-screen px-4 py-10">
        <div className="mx-auto max-w-3xl rounded-2xl border border-slate-800 bg-slate-950/30 p-6">
          <h1 className="text-2xl font-black">Asset not found</h1>
          <p className="mt-2 text-slate-300">
            This asset is unavailable or you do not have access.
          </p>
        </div>
      </main>
    );
  }

  const laptopFront = imgUrl(asset.laptop_front_image);
  const laptopRear = imgUrl(asset.laptop_rear_image);
  const mouseImg = imgUrl(asset.mouse_image);
  const chargerImg = imgUrl(asset.charger_image);
  const invoiceUrl = imgUrl(asset.service_invoice_path);

  const isAuthenticated = Boolean(session?.accessToken);

  return (
    <main className="min-h-screen px-4 py-10">
      <div className="mx-auto max-w-3xl space-y-6">
        <header className="rounded-2xl border border-slate-800 bg-slate-950/30 p-6">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-sky-300">
            Employee Asset Details
          </p>
          <h1 className="mt-3 text-3xl font-black text-white">
            {getAssetDisplayName(asset)}
          </h1>
          <p className="mt-2 text-sm text-slate-300">
            {isAuthenticated
              ? "Secure authenticated asset details for your assigned device."
              : "Public preview only. Sign in to access your assigned asset securely."}
          </p>
        </header>

        <AccordionSection
          title="Employee & Assignment"
          subtitle="Employee ownership, location, and assignment details"
          defaultOpen
        >
          <div className="grid gap-4 md:grid-cols-2">
            <AssetField label="Name" value={asset.employee_name} />
            <AssetField label="Employee ID" value={asset.employee_id} />
            <AssetField label="Email" value={asset.email} />
            <AssetField label="Department" value={asset.department} />
            <AssetField label="Location" value={asset.location} />
            <AssetField label="Assignment Status" value={asset.assignment_status} />
            <AssetField label="Asset Status" value={asset.asset_status} />
          </div>
        </AccordionSection>

        <AccordionSection title="Asset Images" subtitle="Uploaded photos" defaultOpen={false}>
          <div className="grid gap-4 sm:grid-cols-2">
            <ImagePreview title="Laptop Front" src={laptopFront} />
            <ImagePreview title="Laptop Rear" src={laptopRear} />
            <ImagePreview title="Mouse" src={mouseImg} />
            <ImagePreview title="Charger" src={chargerImg} />
          </div>
        </AccordionSection>
      </div>
    </main>
  );
}

// =========================================================
// COMPONENTS
// =========================================================
function AssetField({
  label,
  value,
}: {
  label: string;
  value: string | null | undefined;
}) {
  return (
    <div className="rounded-3xl border border-white/10 bg-slate-950/75 p-5">
      <div className="text-sm text-slate-400">{label}</div>
      <div className="mt-2 text-lg font-semibold text-white">
        {formatValue(value)}
      </div>
    </div>
  );
}

function ImagePreview({ title, src }: { title: string; src: string | null }) {
  return (
    <div className="rounded-3xl border border-white/10 bg-slate-950/75 p-4">
      <div className="text-sm text-slate-400">{title}</div>

      {src ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          alt={title}
          src={src}
          className="mt-3 h-64 w-full rounded-3xl bg-slate-900/60 object-contain"
        />
      ) : (
        <div className="mt-3 flex h-64 items-center justify-center rounded-3xl border border-dashed border-white/10 bg-slate-900/60 text-sm text-slate-500">
          Not uploaded
        </div>
      )}
    </div>
  );
}
