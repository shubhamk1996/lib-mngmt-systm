"use client";

import type { ReactNode } from "react";

import { DashboardShell } from "@/components/layout/DashboardShell";

const NAV = [
  { href: "/user/activity", icon: "📘", label: "My Activity" },
  { href: "/user/library", icon: "🌐", label: "E-Library" },
  { href: "/user/newspapers", icon: "📰", label: "Newspapers" },
  { href: "/user/contests", icon: "🏆", label: "Contests" },
  { href: "/user/feed", icon: "💬", label: "Library Feed" },
];

export default function UserLayout({ children }: { children: ReactNode }) {
  return (
    <DashboardShell
      role="user"
      title="My Library"
      description="Your books, due dates, fines and reading"
      sidebarSubtitle="Member Portal"
      roleLabel="Member"
      items={NAV}
    >
      {children}
    </DashboardShell>
  );
}
