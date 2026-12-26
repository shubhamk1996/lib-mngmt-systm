"use client";

import { useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { ConfirmModal } from "@/components/ui/ConfirmModal";
import { DataTable } from "@/components/ui/DataTable";
import { useFlash } from "@/components/ui/Flash";
import { Modal } from "@/components/ui/Modal";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { dateTime, errorMessage } from "@/lib/format";
import type { Contest, Message, Question } from "@/types/library";

import { ContestForm } from "./ContestForm";
import { QuizModal } from "./QuizModal";

const TONES = { Upcoming: "issued", Open: "active", Closed: "returned" } as const;

function Leaderboard({ contest, onClose }: { contest: Contest; onClose: () => void }) {
  type Row = { user_id: string; user_name: string; score: number; seconds: number };
  const { data, error, isLoading } = useApi<Row[]>(`/contests/${contest.id}/leaderboard`);
  return (
    <Modal wide title="Leaderboard" subtitle={contest.title} icon="🏆" onClose={onClose}>
      <div className="modal-scroll profile-txn-scroll">
        <DataTable
          rows={data ?? []}
          rowKey={(r) => r.user_id}
          emptyText="No entries yet."
          isLoading={isLoading}
          error={error}
          columns={[
            { header: "Rank", cell: (r) => (data?.indexOf(r) ?? 0) + 1 },
            { header: "Name", cell: (r) => r.user_name },
            { header: "Score", cell: (r) => `${r.score}/${contest.question_count}` },
            { header: "Time", cell: (r) => `${r.seconds}s` },
          ]}
        />
      </div>
      <div className="modal-actions">
        <Button variant="cancel" onClick={onClose}>
          Close
        </Button>
      </div>
    </Modal>
  );
}

type Dialog =
  | { type: "add" }
  | { type: "edit"; contest: Contest; questions: Question[] }
  | { type: "quiz"; contest: Contest; questions: Omit<Question, "answer">[] }
  | { type: "board" | "remove"; contest: Contest };

export function ContestsPanel({ role }: { role: "librarian" | "user" }) {
  const { data, error, isLoading } = useApi<Contest[]>("/contests", 30000);
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const flash = useFlash();
  const close = () => setDialog(null);
  const isDesk = role === "librarian";

  async function open(contest: Contest, type: "quiz" | "edit") {
    try {
      if (type === "quiz") {
        const questions = await api.post<Question[]>(`/contests/${contest.id}/start`);
        setDialog({ type, contest, questions });
      } else {
        const questions = await api.get<Question[]>(`/contests/${contest.id}/questions`);
        setDialog({ type, contest, questions });
      }
    } catch (failure) {
      flash(errorMessage(failure), "error");
    }
  }

  return (
    <TableCard
      title="Quiz Contests"
      actions={
        isDesk && (
          <Button className="btn-inline" onClick={() => setDialog({ type: "add" })}>
            + New Contest
          </Button>
        )
      }
    >
      {isLoading && <p className="field-hint">Loading…</p>}
      {error && <p className="login-error">{error}</p>}
      {data && !data.length && <p className="field-hint">No contests yet.</p>}
      <div className="tile-grid">
        {data?.map((contest) => (
          <div key={contest.id} className="tile">
            <Badge tone={TONES[contest.state]}>{contest.state}</Badge>
            <h4>{contest.title}</h4>
            <p>{contest.description}</p>
            <p>🎁 Prize: {contest.prize}</p>
            <span>
              {dateTime(contest.starts_at)} → {dateTime(contest.ends_at)}
              <br />
              {contest.question_count} questions · {contest.entries} entries
            </span>
            {contest.winner && <p>🥇 Winner: {contest.winner}</p>}
            {contest.attempted && (
              <p>
                Your score: {contest.my_score}/{contest.question_count}
              </p>
            )}
            <div className="row-actions">
              {!isDesk && contest.state === "Open" && !contest.attempted && (
                <Button variant="edit" onClick={() => open(contest, "quiz")}>
                  Take Quiz
                </Button>
              )}
              <Button variant="edit" onClick={() => setDialog({ type: "board", contest })}>
                Leaderboard
              </Button>
              {isDesk && (
                <>
                  <Button variant="edit" onClick={() => open(contest, "edit")}>
                    Edit
                  </Button>
                  <Button variant="remove" onClick={() => setDialog({ type: "remove", contest })}>
                    Delete
                  </Button>
                </>
              )}
            </div>
          </div>
        ))}
      </div>
      {dialog?.type === "add" && <ContestForm onClose={close} />}
      {dialog?.type === "edit" && (
        <ContestForm contest={dialog.contest} questions={dialog.questions} onClose={close} />
      )}
      {dialog?.type === "quiz" && (
        <QuizModal contest={dialog.contest} questions={dialog.questions} onClose={close} />
      )}
      {dialog?.type === "board" && <Leaderboard contest={dialog.contest} onClose={close} />}
      {dialog?.type === "remove" && (
        <ConfirmModal
          title="Delete Contest"
          message={`Delete "${dialog.contest.title}" and its entries?`}
          icon="🏆"
          onClose={close}
          onConfirm={async () => {
            flash((await api.delete<Message>(`/contests/${dialog.contest.id}`)).message);
          }}
        />
      )}
    </TableCard>
  );
}
