"use client";

import { type FormEvent, useState } from "react";

import { Button } from "@/components/ui/Button";
import { Combobox } from "@/components/ui/Combobox";
import { useFlash } from "@/components/ui/Flash";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/format";
import type { Message, Option } from "@/types/library";

export function IssueForm() {
  const flash = useFlash();
  const [user, setUser] = useState<Option | null>(null);
  const [book, setBook] = useState<Option | null>(null);
  const [isBusy, setBusy] = useState(false);

  async function issue(event: FormEvent) {
    event.preventDefault();
    if (!user || !book) return;
    setBusy(true);
    try {
      const body = { user_id: user.value, book_id: book.value };
      flash((await api.post<Message>("/loans/issue", body)).message);
      setUser(null);
      setBook(null);
    } catch (error) {
      flash(errorMessage(error), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card issue-card">
      <h3>⚡ Quick Book Issue</h3>
      <form onSubmit={issue}>
        <Combobox
          label="Student / Staff Name"
          placeholder="Search by name, ID or PRN"
          source="/users/options"
          selected={user}
          onSelect={setUser}
        />
        <Combobox
          label="Book ID / ISBN"
          placeholder="Search by ID, ISBN or title"
          source="/books/options"
          selected={book}
          onSelect={setBook}
        />
        <Button type="submit" variant="issue" disabled={isBusy || !user || !book}>
          Issue Book
        </Button>
      </form>
    </div>
  );
}
