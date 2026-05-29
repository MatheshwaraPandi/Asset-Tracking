import { getServerSession } from "next-auth";
import { redirect } from "next/navigation";

import { authOptions } from "@/lib/auth";
import TrackingClient from "./tracking-client";
import SidebarNavigation from "@/components/sidebar-navigation";

export default async function TrackingPage() {
  const session = await getServerSession(authOptions);

  // =========================================================
  // AUTH VALIDATION
  // =========================================================

  if (!session) {
    redirect("/login");
  }

  const accessToken = session.accessToken;

  if (!accessToken) {
    redirect("/login");
  }

  // =========================================================
  // ROLE VALIDATION
  // =========================================================

  const role = session.role ?? "";

  if (!["admin", "hr"].includes(role)) {
    redirect("/dashboard");
  }

  // =========================================================
  // USER DETAILS
  // =========================================================

  const userRole =
    role === "admin" || role === "hr"
      ? role
      : "employee";

  const userName =
    session.user?.name?.trim() ||
    session.user?.email?.trim() ||
    "Operator";

  // =========================================================
  // PAGE
  // =========================================================

  return (
    <div className="flex min-h-screen bg-[color:var(--background)]">
      <SidebarNavigation
        userRole={userRole}
        userName={userName}
      />

      <main className="flex-1 md:ml-64">
        <TrackingClient
          accessToken={accessToken}
          currentRole={role}
          currentUsername={userName}
        />
      </main>
    </div>
  );
}
