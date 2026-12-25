"use client";

import { useState } from "react";

import { Button } from "@/components/ui/Button";

import { UserProfileModal } from "./UserProfileModal";

/** A user's name that opens their profile. */
export function UserLink({ id, name }: { id: string | null; name: string | null }) {
  const [isOpen, setOpen] = useState(false);
  if (!id) return <>{name ?? "N/A"}</>;
  return (
    <>
      <Button variant="link" onClick={() => setOpen(true)}>
        {name ?? id}
      </Button>
      {isOpen && <UserProfileModal userId={id} onClose={() => setOpen(false)} />}
    </>
  );
}
