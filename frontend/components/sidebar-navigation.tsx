"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  BookOpen,
  Package,
  Users,
  Wrench,
  LogOut,
  Menu,
  X
} from "lucide-react";
import { signOut } from "next-auth/react";
import { useState } from "react";
import { orgConfig } from "@/lib/org";

interface SidebarNavigationProps {
  userRole: "admin" | "hr" | "employee";
  userName: string;
}

export default function SidebarNavigation({ userRole, userName }: SidebarNavigationProps) {
  const pathname = usePathname();
  const [isOpen, setIsOpen] = useState(false);

  const isAdmin = userRole === "admin" || userRole === "hr";
  const toggleOpen = () => setIsOpen((prev) => !prev);
  const close = () => setIsOpen(false);

  const navigationItems = [
    {
      label: "Dashboard",
      href: "/dashboard",
      icon: BarChart3,
      description: isAdmin ? "Overview" : "My assets",
      show: true,
    },
    {
      label: "Assets",
      href: "/assets",
      icon: Users,
      description: "Assignees & details",
      show: isAdmin,
    },
    {
      label: "Asset Management",
      href: "/admin",
      icon: Package,
      description: "Employee assignments",
      show: isAdmin,
    },
    {
      label: "Device Inventory",
      href: "/device-dashboard",
      icon: BookOpen,
      description: "Components & spares",
      show: isAdmin,
    },
    {
      label: "Service Tracking",
      href: "/tracking",
      icon: Wrench,
      description: "Repairs & returns",
      show: isAdmin,
    },
  ];

  const isActive = (href: string) => pathname === href;

  const handleLogout = async () => {
    await signOut({ redirect: true, callbackUrl: "/login" });
  };

  return (
    <>
      {/* Mobile Menu Button */}
      <button
        onClick={toggleOpen}
        className="hrms-btn fixed top-4 left-4 z-50 p-2 md:hidden"
      >
        {isOpen ? <X size={20} /> : <Menu size={20} />}
      </button>

      {/* Sidebar */}
      <aside
        className={`fixed left-0 top-0 h-screen w-64 transform transition-transform duration-300 ease-in-out md:translate-x-0 z-40 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        } rounded-r-[32px] border-r backdrop-blur-xl flex flex-col`}
        style={{ borderColor: "var(--border)", background: "var(--surface)" }}
      >
        {/* Header */}
        <div className="border-b p-6" style={{ borderColor: "var(--border)" }}>
            <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl flex items-center justify-center font-bold text-white" style={{ background: "var(--accent)" }}>
              {orgConfig.shortName.charAt(0)}
            </div>
            <div className="flex-1 min-w-0">
              <h2 className="text-sm font-bold truncate" style={{ color: "var(--text-strong)" }}>{orgConfig.name}</h2>
              <p className="text-xs" style={{ color: "var(--text-soft)" }}>Asset Management</p>
            </div>
          </div>
        </div>

        {/* User Info */}
        <div className="border-b px-4 py-4" style={{ borderColor: "var(--border)" }}>
          <div className="rounded-lg p-3 border" style={{ borderColor: "var(--border)", background: "var(--panel-muted)" }}>
            <p className="text-xs" style={{ color: "var(--text-soft)" }}>Logged in as</p>
            <p className="text-sm font-semibold truncate mt-1" style={{ color: "var(--text-strong)" }}>{userName}</p>
            <div className="mt-2 flex items-center gap-1 rounded px-2 py-1" style={{ background: "var(--button-idle-hover-bg)" }}>
              <div className="h-2 w-2 rounded-full bg-emerald-400"></div>
              <span className="text-xs capitalize" style={{ color: "var(--text-muted)" }}>
                {userRole === "admin" ? "Default Admin" : userRole === "hr" ? "HR Admin" : "Employee"}
              </span>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-2">
          {navigationItems
            .filter((item) => item.show)
            .map((item, index) => {
              const Icon = item.icon;
              const isCurrentActive = item.href ? isActive(item.href) : false;

              return (
                <Link
                  key={index}
                  href={item.href || "#"}
                  onClick={close}
                  className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition-all"
                  style={
                    isCurrentActive
                      ? { background: "var(--accent-soft)", color: "var(--text-strong)", border: "1px solid var(--accent)" }
                      : { color: "var(--text-muted)" }
                  }
                >
                  <Icon size={18} />
                  <div className="min-w-0 flex-1">
                    <div className="font-semibold truncate">{item.label}</div>
                    <div className="text-xs mt-0.5 truncate" style={{ color: "var(--text-soft)" }}>{item.description}</div>
                  </div>
                </Link>
              );
            })}
        </nav>

        {/* Footer */}
        <div className="border-t p-4 space-y-2" style={{ borderColor: "var(--border)" }}>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-semibold transition-colors"
            style={{ color: "#e11d48" }}
          >
            <LogOut size={18} />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Overlay for mobile */}
       {isOpen && (
         <div
           className="fixed inset-0 bg-black/40 backdrop-blur-sm z-30 md:hidden"
           onClick={close}
         />
       )}
     </>
   );
 }
