"use client";

import { type FormEvent, useState } from "react";

import { Button } from "@/components/ui/Button";
import { useFlash } from "@/components/ui/Flash";
import { Modal } from "@/components/ui/Modal";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/format";
import type { Contest, Message, Question } from "@/types/library";

interface Props {
  contest: Contest;
  questions: Omit<Question, "answer">[];
  onClose: () => void;
}

export function QuizModal({ contest, questions, onClose }: Props) {
  const flash = useFlash();
  const [error, setError] = useState("");
  const [isBusy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isBusy) return;
    setBusy(true);
    setError("");
    const form = new FormData(event.currentTarget);
    const answers = questions.map((_, i) => Number(form.get(`q${i}`)));
    try {
      const path = `/contests/${contest.id}/submit`;
      flash((await api.post<Message>(path, { answers })).message);
      onClose();
    } catch (failure) {
      setError(errorMessage(failure));
      setBusy(false);
    }
  }

  return (
    <Modal wide title={contest.title} subtitle="One attempt. Faster wins a tie." icon="❓" onClose={onClose}>
      <form onSubmit={submit}>
        <div className="modal-scroll">
        {questions.map((question, i) => (
          <fieldset key={i} className="quiz-question">
            <legend>
              {i + 1}. {question.text}
            </legend>
            {question.options.map((option, n) => (
              <label key={n}>
                <input type="radio" name={`q${i}`} value={n} required /> {option}
              </label>
            ))}
          </fieldset>
        ))}
        <p className="modal-msg error">{error}</p>
        </div>
        <div className="modal-actions">
          <Button variant="cancel" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={isBusy}>Submit Answers</Button>
        </div>
      </form>
    </Modal>
  );
}
