"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";

import { TextField } from "@/components/ui/FormField";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/format";
import { HOME } from "@/lib/options";
import type { CurrentUser, Role } from "@/types/library";

// Pages that turn over before the login form appears.
const LEAVES = ["📖 Read", "💡 Discover", "✍️ Share", "🏆 Compete"];

const ROLES: { value: Role; label: string }[] = [
  { value: "user", label: "User" },
  { value: "librarian", label: "Librarian" },
  { value: "admin", label: "Admin" },
];

/** The login form inside an opening book. */
export function LoginBook() {
  const router = useRouter();
  const [isOpen, setOpen] = useState(false);
  const [error, setError] = useState("");
  // A session lasts 14 days, so a signed-in visitor skips the form.
  const { data: session } = useApi<CurrentUser>("/auth/me");

  useEffect(() => {
    if (session) router.replace(HOME[session.role]);
  }, [session, router]);

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    try {
      const user = await api.post<CurrentUser>(
        "/auth/login",
        Object.fromEntries(new FormData(event.currentTarget)),
      );
      router.push(HOME[user.role]);
    } catch (failure) {
      setError(errorMessage(failure));
    }
  }

  return (
    <div className="login-body" onClick={() => setOpen(false)}>
      <div className="scene">
        <div className={`book ${isOpen ? "open" : ""}`} onClick={(event) => event.stopPropagation()}>
          <div
            className="cover front"
            role="button"
            tabIndex={isOpen ? -1 : 0}
            aria-label="Open the login book"
            onClick={() => setOpen(true)}
            onKeyDown={(event) => (event.key === "Enter" || event.key === " ") && setOpen(true)}
          >
            <div className="cover-design">
              <div className="embossed-border" />
              <div className="title-area">
                <span className="sub-title">WELCOME TO</span>
                <h1>AUTOSTACK</h1>
                <span className="tagline">SMART LIBRARY MANAGEMENT SYSTEM</span>
              </div>
              <div className="emblem">
                <div className="label-plate">
                  <Image src="/logo.jpg" alt="" width={52} height={52} />
                </div>
              </div>
              <p className="click-hint">Click the cover to unlock</p>
            </div>
          </div>

          {LEAVES.map((text, index) => (
            <div key={text} className={`leaf leaf-${index + 1}`} aria-hidden="true">
              <span>{text}</span>
            </div>
          ))}

          <div className="page inside" inert={!isOpen}>
            <div className="form-container">
              <h2>Portal Authentication</h2>
              <p className="subtitle">Students and staff sign in on the User tab</p>
              <form onSubmit={login}>
                {error && <p className="login-error">{error}</p>}
                <div className="role-selector">
                  <label className="field-label">Login as</label>
                  <div className="radio-options">
                    {ROLES.map((role, index) => (
                      <label key={role.value} className="radio-card">
                        <input type="radio" name="role" value={role.value} defaultChecked={!index} />
                        <span className="card-btn">{role.label}</span>
                      </label>
                    ))}
                  </div>
                </div>
                <TextField label="User ID / Email" name="username" autoComplete="username" required />
                <TextField
                  label="Password"
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  required
                />
                <button type="submit" className="submit-btn">
                  Authenticate &amp; Open
                </button>
              </form>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
