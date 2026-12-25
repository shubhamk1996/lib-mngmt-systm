"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";

export interface NavItem {
  href: string;
  icon: string;
  label: string;
}

interface Props {
  subtitle: string;
  roleLabel: string;
  userName: string;
  photoUrl: string | null;
  items: NavItem[];
  onLogout: () => void;
}

export function Sidebar({ subtitle, roleLabel, userName, photoUrl, items, onLogout }: Props) {
  const pathname = usePathname();
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">
          <Image src="/logo.jpg" alt="AutoStack logo" width={38} height={38} />
        </div>
        <div className="brand-text">
          <h1>AutoStack</h1>
          <span>{subtitle}</span>
        </div>
      </div>
      <nav className="nav-list">
        {items.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={`nav-item ${pathname === item.href ? "active" : ""}`}
          >
            <span className="nav-icon">{item.icon}</span> {item.label}
          </Link>
        ))}
      </nav>
      <div className="sidebar-foot">
        <div className="user-chip">
          {photoUrl ? (
            // Private file behind the session cookie, so next/image cannot fetch it.
            // eslint-disable-next-line @next/next/no-img-element
            <img className="user-avatar avatar-img" src={photoUrl} alt="" />
          ) : (
            <div className="user-avatar">{userName.charAt(0).toUpperCase()}</div>
          )}
          <div className="user-meta">
            <p>{userName}</p>
            <span>{roleLabel}</span>
          </div>
        </div>
        <button type="button" className="logout-link" onClick={onLogout}>
          ➤ Logout
        </button>
      </div>
    </aside>
  );
}
