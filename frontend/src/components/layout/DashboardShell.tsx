"use client";

import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useEffect, useState } from "react";

import { FlashProvider } from "@/components/ui/Flash";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/format";
import type { CurrentUser, Role, Stats } from "@/types/library";

import { type NavItem, Sidebar } from "./Sidebar";

interface Props {
  role: Role;
  title: string;
  description: string;
  sidebarSubtitle: string;
  roleLabel: string;
  items: NavItem[];
  stats?: (stats: Stats) => ReactNode;
  children: ReactNode;
}

/** Shared frame for both portals, including the role check. */
export function DashboardShell(props: Props) {
  const router = useRouter();
  const [photoError, setPhotoError] = useState("");
  const pathname = usePathname();
  // Each page is headed by its own menu name.
  const heading = props.items.find((item) => item.href === pathname)?.label ?? props.title;
  const { data: user, error } = useApi<CurrentUser>("/auth/me");
  const allowed = user?.role === props.role;
  const { data: stats } = useApi<Stats>(allowed && props.stats ? "/stats" : null);

  useEffect(() => {
    if (error || (user && !allowed)) router.replace("/");
  }, [error, user, allowed, router]);

  if (!user || !allowed) return null;

  async function logout() {
    await api.post("/auth/logout");
    router.replace("/");
  }

  return (
    <div className="app-shell">
      <Sidebar
        subtitle={props.sidebarSubtitle}
        roleLabel={props.roleLabel}
        userName={user.name}
        photoUrl={user.photo_url}
        items={props.items}
        onLogout={logout}
      />
      <main className="main">
        <div className="topbar">
          <div className="topbar-title">
            <h2>{heading}</h2>
            <p>{props.description}</p>
          </div>
          <div className="topbar-actions">
            {props.role === "admin" && (
              <label className="date-pill" style={{ cursor: "pointer" }}>
              Change admin photo
              <input type="file" accept="image/png,image/jpeg" style={{ display: "none" }} onChange={async (event) => {
                const file = event.target.files?.[0];
                if (!file) return;
                const form = new FormData();
                form.set("photo", file);
                try {
                  await api.put("/auth/admin-photo", form);
                  window.location.reload();
                } catch (error) {
                  setPhotoError(errorMessage(error));
                }
              }} />
            </label>
          )}
          {photoError && <span role="alert" style={{ color: "#b91c1c" }}>{photoError}</span>}
          <span className="date-pill">
            {new Date().toLocaleDateString("en-IN", {
              weekday: "short",
              year: "numeric",
              month: "short",
              day: "numeric",
            })}
          </span>
          </div>
        </div>
        <FlashProvider>
          {stats && props.stats && <div className="stats-grid">{props.stats(stats)}</div>}
          {props.children}
        </FlashProvider>
      </main>
    </div>
  );
}
