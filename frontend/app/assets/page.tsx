import { getServerSession } from "next-auth";
import { redirect } from "next/navigation";

import SidebarNavigation from "@/components/sidebar-navigation";
import AssetsRegistry from "@/components/assets-registry";
import { authOptions } from "@/lib/auth";
import type { Asset } from "@/lib/asset";
import { getBackendBaseUrl } from "@/lib/backend-url";
import { orgConfig } from "@/lib/org";

async function getAssets(accessToken: string): Promise<Asset[]> {
  const response = await fetch(`${getBackendBaseUrl()}/api/assets`, {
    cache: "no-store",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });

  if (!response.ok) {
    return [];
  }

  return (await response.json()) as Asset[];
}

export default async function AssetsPage() {
  const session = await getServerSession(authOptions);
  if (!session?.accessToken) {
    redirect("/login");
  }

  if (session.role === "employee") {
    redirect("/dashboard");
  }

  const assets = await getAssets(session.accessToken);
  const displayName = session.user?.name || session.user?.email || "Operator";

  return (
    <div className="flex min-h-screen">
      <SidebarNavigation userRole={session.role as "admin" | "hr" | "employee"} userName={displayName} />
      <main className="flex-1 md:ml-64 bg-transparent px-4 py-8">
        <div className="mx-auto max-w-7xl space-y-6">
          <section className="hrms-card p-8">
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-emerald-700 dark:text-emerald-200">
              {orgConfig.name}
            </p>
            <div className="mt-4">
              <h1 className="text-4xl font-black" style={{ color: "var(--text-strong)" }}>
                Asset Register
              </h1>
              <p className="mt-3 max-w-3xl text-sm leading-6" style={{ color: "var(--text-muted)" }}>
                Search and review all assets, assignees, service status, and identifiers. Open an asset card for the full history and attachments.
              </p>
            </div>
          </section>

          <AssetsRegistry assets={assets} />
        </div>
      </main>
    </div>
  );
}

