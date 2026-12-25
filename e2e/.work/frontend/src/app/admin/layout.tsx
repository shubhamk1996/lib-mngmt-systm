"use client";

import type { ReactNode } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { StatCard } from "@/components/ui/StatCard";

const NAV = [
  { href: "/admin/librarians", icon: "👤", label: "Manage Librarians" },
  { href: "/admin/requests", icon: "📝", label: "Book Requests" },
  { href: "/admin/activity", icon: "🕑", label: "Login Activity" },
  { href: "/admin/analytics", icon: "📊", label: "Analytics" },
];

export default function AdminLayout({ children }: { children: ReactNode }) {
  return (
    <DashboardShell
      role="admin"
      title="Control Center"
      description="Librarians, book requests and library activity at a glance"
      sidebarSubtitle="Admin Portal"
      roleLabel="Administrator"
      items={NAV}
      stats={(s) => (
        <>
          <StatCard icon="📖" value={s.total_books} label="Books in Catalog" />
          <StatCard icon="🎓" tone="ember" value={s.total_users} label="Users" />
          <StatCard icon="👤" tone="forest" value={s.total_librarians} label="Librarians" />
          <StatCard icon="🔁" tone="info" value={s.active_issued} label="Active Borrows" />
        </>
      )}
    >
      {children}
    </DashboardShell>
  );
}
