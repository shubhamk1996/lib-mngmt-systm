"use client";

import { type FormEvent, useState } from "react";

import { Button } from "@/components/ui/Button";
import { useFlash } from "@/components/ui/Flash";
import { FormField, TextField } from "@/components/ui/FormField";
import { Modal } from "@/components/ui/Modal";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/format";
import type { Contest, Message, Question } from "@/types/library";

interface Props {
  contest?: Contest;
  questions?: Question[];
  onClose: () => void;
}

const blank = (): Question => ({ text: "", options: ["", "", "", ""], answer: 0 });

export function ContestForm({ contest, questions, onClose }: Props) {
  const flash = useFlash();
  const [items, setItems] = useState<Question[]>(questions ?? [blank()]);
  const [error, setError] = useState("");
  const [isBusy, setBusy] = useState(false);

  const change = (index: number, patch: Partial<Question>) =>
    setItems((list) => list.map((q, i) => (i === index ? { ...q, ...patch } : q)));

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isBusy) return;
    setBusy(true);
    setError("");
    const body = { ...Object.fromEntries(new FormData(event.currentTarget)), questions: items };
    try {
      const result = contest
        ? await api.put<Message>(`/contests/${contest.id}`, body)
        : await api.post<Message>("/contests", body);
      flash(result.message);
      onClose();
    } catch (failure) {
      setError(errorMessage(failure));
      setBusy(false);
    }
  }

  return (
    <Modal wide title={contest ? "Edit Contest" : "New Contest"} icon="🏆" onClose={onClose}>
      <form onSubmit={save}>
        <div className="modal-scroll">
        <FormField name="title" label="Title" defaultValue={contest?.title} />
        <FormField
          name="description"
          label="Description"
          optional
          defaultValue={contest?.description ?? ""}
        />
        <FormField name="prize" label="Prize for Winner" defaultValue={contest?.prize} />
        <FormField
          name="starts_at"
          label="Starts"
          type="datetime-local"
          defaultValue={contest?.starts_at.slice(0, 16)}
        />
        <FormField
          name="ends_at"
          label="Ends"
          type="datetime-local"
          defaultValue={contest?.ends_at.slice(0, 16)}
        />
        {items.map((question, i) => (
          <fieldset key={i} className="quiz-question">
            <legend>Question {i + 1} (select the correct option)</legend>
            <TextField
              label="Question"
              value={question.text}
              onChange={(e) => change(i, { text: e.target.value })}
              required
            />
            {question.options.map((option, n) => (
              <div key={n} className="quiz-option">
                <input
                  type="radio"
                  name={`correct-${i}`}
                  aria-label={`Option ${n + 1} is correct`}
                  checked={question.answer === n}
                  onChange={() => change(i, { answer: n })}
                />
                <input
                  type="text"
                  placeholder={`Option ${n + 1}`}
                  value={option}
                  required
                  onChange={(e) =>
                    change(i, {
                      options: question.options.map((o, k) => (k === n ? e.target.value : o)),
                    })
                  }
                />
              </div>
            ))}
            {items.length > 1 && (
              <Button variant="remove" onClick={() => setItems(items.filter((_, k) => k !== i))}>
                Remove question
              </Button>
            )}
          </fieldset>
        ))}
        <Button variant="edit" onClick={() => setItems([...items, blank()])}>
          + Add question
        </Button>
        <p className="modal-msg error">{error}</p>
        </div>
        <div className="modal-actions">
          <Button variant="cancel" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={isBusy}>Save</Button>
        </div>
      </form>
    </Modal>
  );
}
