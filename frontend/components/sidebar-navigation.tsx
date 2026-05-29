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
  X,
} from "lucide-react";
import { signOut } from "next-auth/react";
import { useState } from "react";

import { orgConfig } from "@/lib/org";

interface SidebarNavigationProps {
  userRole: "admin" | "hr" | "employee";
  userName: string;
}

export default function SidebarNavigation({
  userRole,
  userName,
}: SidebarNavigationProps) {
  const pathname = usePathname();

  const [isOpen, setIsOpen] =
    useState(false);

  const isAdmin =
    userRole === "admin" ||
    userRole === "hr";

  const toggleOpen = () => {
    setIsOpen((prev) => !prev);
  };

  const close = () => {
    setIsOpen(false);
  };

  const navigationItems = [
    {
      label: "Dashboard",
      href: "/dashboard",
      icon: BarChart3,
      description: isAdmin
        ? "Overview"
        : "My assets",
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

  const isActive = (href: string) => {
    return pathname === href;
  };

  const handleLogout = async () => {
    await signOut({
      redirect: true,
      callbackUrl: "/login",
    });
  };

  return (
    <>
      {/* ===================================================== */}
      {/* MOBILE MENU BUTTON */}
      {/* ===================================================== */}

      <button
        onClick={toggleOpen}
        className="
          fixed
          left-4
          top-4
          z-50
          rounded-xl
          border
          p-2
          shadow-lg
          backdrop-blur-xl
          transition-all
          md:hidden
        "
        style={{
          borderColor: "var(--border)",
          background: "var(--panel)",
          color: "var(--text-strong)",
        }}
      >
        {isOpen ? (
          <X size={20} />
        ) : (
          <Menu size={20} />
        )}
      </button>

      {/* ===================================================== */}
      {/* SIDEBAR */}
      {/* ===================================================== */}

      <aside
        className={`
          fixed
          left-0
          top-0
          z-40
          flex
          h-screen
          w-64
          flex-col
          border-r
          backdrop-blur-2xl
          transition-transform
          duration-300
          ease-in-out
          md:translate-x-0
          ${
            isOpen
              ? "translate-x-0"
              : "-translate-x-full"
          }
        `}
        style={{
          borderColor: "var(--border)",
          background:
            "var(--surface, var(--panel))",
        }}
      >
        {/* ===================================================== */}
        {/* HEADER */}
        {/* ===================================================== */}

        <div
          className="border-b p-6"
          style={{
            borderColor: "var(--border)",
          }}
        >
          <div className="flex items-center gap-3">
            <div
              className="
                flex
                h-11
                w-11
                items-center
                justify-center
                rounded-2xl
                text-sm
                font-black
                shadow-lg
              "
              style={{
                background: "var(--accent)",
                color: "white",
              }}
            >
              {orgConfig.shortName
                .charAt(0)
                .toUpperCase()}
            </div>

            <div className="min-w-0 flex-1">
              <h2
                className="
                  truncate
                  text-sm
                  font-black
                "
                style={{
                  color:
                    "var(--text-strong)",
                }}
              >
                {orgConfig.name}
              </h2>

              <p
                className="mt-0.5 text-xs"
                style={{
                  color: "var(--text-soft)",
                }}
              >
                Asset Management
              </p>
            </div>
          </div>
        </div>

        {/* ===================================================== */}
        {/* USER INFO */}
        {/* ===================================================== */}

        <div
          className="border-b px-4 py-4"
          style={{
            borderColor: "var(--border)",
          }}
        >
          <div
            className="
              rounded-2xl
              border
              p-4
              shadow-sm
            "
            style={{
              borderColor: "var(--border)",
              background:
                "var(--panel-muted)",
            }}
          >
            <p
              className="text-xs"
              style={{
                color: "var(--text-soft)",
              }}
            >
              Logged in as
            </p>

            <p
              className="
                mt-1
                truncate
                text-sm
                font-bold
              "
              style={{
                color:
                  "var(--text-strong)",
              }}
            >
              {userName}
            </p>

            <div
              className="
                mt-3
                flex
                items-center
                gap-2
                rounded-xl
                px-3
                py-2
              "
              style={{
                background:
                  "var(--button-idle-hover-bg)",
              }}
            >
              <div className="h-2 w-2 rounded-full bg-emerald-400" />

              <span
                className="
                  text-xs
                  font-medium
                  capitalize
                "
                style={{
                  color:
                    "var(--text-muted)",
                }}
              >
                {userRole === "admin"
                  ? "Default Admin"
                  : userRole === "hr"
                  ? "HR Admin"
                  : "Employee"}
              </span>
            </div>
          </div>
        </div>

        {/* ===================================================== */}
        {/* NAVIGATION */}
        {/* ===================================================== */}

        <nav className="flex-1 space-y-2 overflow-y-auto px-3 py-4">
          {navigationItems
            .filter((item) => item.show)
            .map((item) => {
              const Icon = item.icon;

              const active =
                item.href
                  ? isActive(item.href)
                  : false;

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={close}
                  className="
                    group
                    flex
                    items-center
                    gap-3
                    rounded-2xl
                    border
                    px-4
                    py-3
                    text-sm
                    transition-all
                    duration-200
                  "
                  style={
                    active
                      ? {
                          background:
                            "var(--accent-soft)",
                          border:
                            "1px solid var(--accent)",
                          color:
                            "var(--text-strong)",
                        }
                      : {
                          border:
                            "1px solid transparent",
                          color:
                            "var(--text-muted)",
                        }
                  }
                >
                  <Icon
                    size={18}
                    className="
                      shrink-0
                      transition-transform
                      duration-200
                      group-hover:scale-110
                    "
                  />

                  <div className="min-w-0 flex-1">
                    <div
                      className="
                        truncate
                        font-semibold
                      "
                    >
                      {item.label}
                    </div>

                    <div
                      className="
                        mt-0.5
                        truncate
                        text-xs
                      "
                      style={{
                        color:
                          "var(--text-soft)",
                      }}
                    >
                      {item.description}
                    </div>
                  </div>
                </Link>
              );
            })}
        </nav>

        {/* ===================================================== */}
        {/* FOOTER */}
        {/* ===================================================== */}

        <div
          className="border-t p-4"
          style={{
            borderColor: "var(--border)",
          }}
        >
          <button
            onClick={handleLogout}
            className="
              flex
              w-full
              items-center
              gap-3
              rounded-2xl
              px-4
              py-3
              text-sm
              font-bold
              transition-all
              hover:bg-red-500/10
            "
            style={{
              color: "#ef4444",
            }}
          >
            <LogOut size={18} />

            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* ===================================================== */}
      {/* MOBILE OVERLAY */}
      {/* ===================================================== */}

      {isOpen && (
        <div
          className="
            fixed
            inset-0
            z-30
            bg-black/50
            backdrop-blur-sm
            md:hidden
          "
          onClick={close}
        />
      )}
    </>
  );
}
