"use client";

import { type FormEvent, useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { useFlash } from "@/components/ui/Flash";
import { FormModal } from "@/components/ui/FormModal";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { dateOnly, errorMessage } from "@/lib/format";
import type { Message, Post } from "@/types/library";

const TONES = { Pending: "issued", Approved: "active", Rejected: "overdue" } as const;
const KINDS = ["Thought", "Knowledge", "Research Paper"].map((value) => ({ value, label: value }));

export function FeedPanel({ role }: { role: "librarian" | "user" }) {
  const { data, error, isLoading } = useApi<Post[]>("/posts", 30000);
  const [isWriting, setWriting] = useState(false);
  const [reviewing, setReviewing] = useState<Post | null>(null);
  const flash = useFlash();
  const isDesk = role === "librarian";

  async function run(action: () => Promise<unknown>) {
    try {
      await action();
    } catch (failure) {
      flash(errorMessage(failure), "error");
    }
  }

  function comment(event: FormEvent<HTMLFormElement>, post: Post) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = String(new FormData(form).get("body")).trim();
    if (!body) return;
    void run(async () => {
      await api.post(`/posts/${post.id}/comments`, { body });
      form.reset();
    });
  }

  return (
    <TableCard
      title="Library Feed"
      actions={
        !isDesk && (
          <Button className="btn-inline" onClick={() => setWriting(true)}>
            + Share
          </Button>
        )
      }
    >
      {isLoading && <p className="field-hint">Loading…</p>}
      {error && <p className="login-error">{error}</p>}
      {data && !data.length && <p className="field-hint">Nothing posted yet.</p>}
      {data?.map((post) => (
        <article key={post.id} className="post">
          <header>
            <h4>{post.title}</h4>
            <span>
              {post.author_name} · {post.kind} · {dateOnly(post.created_at)}
            </span>
            {post.status !== "Approved" && <Badge tone={TONES[post.status]}>{post.status}</Badge>}
          </header>
          <p>{post.body}</p>
          {post.remark && (isDesk || post.mine) && (
            <p className="field-hint">Librarian remark: {post.remark}</p>
          )}
          {post.has_file && (
            <div className="feed-file-card">
              <div className="feed-file-toolbar">
                <div className="feed-file-label">
                  <strong>📄 Attached research document</strong>
                  <span>PDF · Preview the document without downloading</span>
                </div>
                <div className="feed-file-links">
                  <a href={`/api/posts/${post.id}/preview`} target="_blank" rel="noopener noreferrer">Open ↗</a>
                  <a href={`/api/posts/${post.id}/file`} download>Download ↓</a>
                </div>
              </div>
              <iframe
                className="feed-pdf-frame"
                src={`/api/posts/${post.id}/preview`}
                title={`PDF preview for ${post.title}`}
                loading="lazy"
              />
              <p className="feed-preview-fallback">If your browser cannot display the PDF, use Open or Download.</p>
            </div>
          )}
          <div className="row-actions">
            {post.status === "Approved" && (
              <Button variant="edit" onClick={() => run(() => api.post(`/posts/${post.id}/like`))}>
                {post.liked ? "♥" : "♡"} {post.likes}
              </Button>
            )}
            {isDesk && (
              <Button variant="edit" onClick={() => setReviewing(post)}>
                Review
              </Button>
            )}
            {(isDesk || post.mine) && (
              <Button variant="remove" onClick={() => run(() => api.delete(`/posts/${post.id}`))}>
                Delete
              </Button>
            )}
          </div>
          {post.status === "Approved" && (
            <>
              {post.comments.map((c) => (
                <div key={c.id} className="comment">
                  <strong>{c.author_name}</strong> {c.body}
                  {c.can_delete && (
                    <Button
                      variant="link"
                      onClick={() => run(() => api.delete(`/comments/${c.id}`))}
                    >
                      delete
                    </Button>
                  )}
                </div>
              ))}
              <form className="comment-form" onSubmit={(event) => comment(event, post)}>
                <input name="body" placeholder="Write a comment…" maxLength={1000} />
                <Button variant="edit" type="submit">
                  Post
                </Button>
              </form>
            </>
          )}
        </article>
      ))}
      {isWriting && (
        <FormModal
          title="Share with the Library"
          subtitle="The librarian approves it before it appears."
          icon="✍️"
          wide
          fields={[
            { name: "kind", label: "Type", options: KINDS },
            { name: "title", label: "Title", maxLength: 200 },
            { name: "body", label: "Your text / abstract", type: "textarea", maxLength: 5000 },
            {
              name: "file",
              label: "PDF (optional, max 5 MB)",
              type: "file",
              accept: "application/pdf",
              optional: true,
              preview: true,
            },
          ]}
          submitLabel="Send for Approval"
          onClose={() => setWriting(false)}
          onSubmit={async (_, form) => {
            flash((await api.post<Message>("/posts", form)).message);
          }}
        />
      )}
      {reviewing && (
        <FormModal
          title="Review Post"
          subtitle={reviewing.title}
          icon="✅"
          fields={[
            {
              name: "decision",
              label: "Decision",
              options: [
                { value: "approve", label: "Approve and publish" },
                { value: "reject", label: "Reject" },
              ],
            },
            { name: "remark", label: "Remark", optional: true, maxLength: 500 },
          ]}
          submitLabel="Save"
          onClose={() => setReviewing(null)}
          onSubmit={async ({ decision, remark }) => {
            const body = { approve: decision === "approve", remark };
            flash((await api.post<Message>(`/posts/${reviewing.id}/review`, body)).message);
          }}
        />
      )}
    </TableCard>
  );
}
