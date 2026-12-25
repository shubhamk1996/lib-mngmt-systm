"use client";

import type { ReactNode } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";
import { StatCard } from "@/components/ui/StatCard";
import { rupees } from "@/lib/format";

const NAV = [
  { href: "/librarian/circulation", icon: "⚡", label: "Circulation Desk" },
  { href: "/librarian/books", icon: "📚", label: "Book Storage" },
  { href: "/librarian/users", icon: "🎓", label: "User Directory" },
  { href: "/librarian/issued", icon: "📤", label: "Active Issued Books" },
  { href: "/librarian/requests", icon: "📝", label: "Book Requests" },
  { href: "/librarian/payments", icon: "💳", label: "Fine Payments" },
  { href: "/librarian/newspapers", icon: "📰", label: "Newspapers" },
  { href: "/librarian/contests", icon: "🏆", label: "Contests" },
  { href: "/librarian/feed", icon: "💬", label: "Library Feed" },
  { href: "/librarian/analytics", icon: "📊", label: "Analytics" },
];

export default function LibrarianLayout({ children }: { children: ReactNode }) {
  return (
    <DashboardShell
      role="librarian"
      title="Circulation Desk"
      description="Issue, return, and track every book that leaves the shelf"
      sidebarSubtitle="Librarian Desk"
      roleLabel="Librarian"
      items={NAV}
      stats={(s) => (
        <>
          <StatCard icon="📖" value={s.total_books} label="Titles in Catalog" />
          <StatCard icon="📤" tone="info" value={s.active_issued} label="Currently Issued" />
          <StatCard icon="⏳" tone="ember" value={s.overdue_count} label="Overdue Books" />
          <StatCard
            icon="₹"
            tone="forest"
            value={rupees(s.total_fine_collected)}
            label="Fines Collected"
          />
        </>
      )}
    >
      {children}
    </DashboardShell>
  );
}
