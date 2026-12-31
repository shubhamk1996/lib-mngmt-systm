from __future__ import annotations

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError
from app.domain.constants import PostStatus, Role
from app.models.features import Post, PostComment, PostLike
from app.schemas.auth import CurrentUser


def author_key(user: CurrentUser) -> str:
    return f"{user.role.value}:{user.id}"


class FeedService:
    def __init__(self, db: Session, user: CurrentUser) -> None:
        self.db = db
        self.user = user
        self.is_librarian = user.role is Role.LIBRARIAN

    def list(self) -> list[dict]:
        """Members see published posts and their own; the librarian sees everything."""
        query = select(Post).order_by(Post.id.desc())
        if not self.is_librarian:
            query = query.where(
                or_(Post.status == PostStatus.APPROVED, Post.author_id == self.user.id)
            )
        posts = list(self.db.scalars(query))
        ids = [p.id for p in posts]
        likes = list(self.db.scalars(select(PostLike).where(PostLike.post_id.in_(ids))))
        comments = list(
            self.db.scalars(
                select(PostComment)
                .where(PostComment.post_id.in_(ids))
                .order_by(PostComment.id.desc())
            )
        )
        me = author_key(self.user)
        return [
            {
                **{
                    key: getattr(p, key)
                    for key in ("id", "author_name", "kind", "title", "body", "status", "remark")
                },
                "created_at": p.created_at,
                "has_file": bool(p.file),
                "mine": not self.is_librarian and p.author_id == self.user.id,
                "likes": sum(x.post_id == p.id for x in likes),
                "liked": any(x.post_id == p.id and x.author_key == me for x in likes),
                "comments": [
                    {
                        "id": c.id,
                        "author_name": c.author_name,
                        "body": c.body,
                        "can_delete": self.is_librarian or c.author_key == me,
                    }
                    for c in comments
                    if c.post_id == p.id
                ],
            }
            for p in posts
        ]

    def create(self, kind: str, title: str, body: str, file: str | None) -> None:
        self.db.add(
            Post(
                author_id=self.user.id,
                author_name=self.user.name,
                kind=kind,
                title=title,
                body=body,
                file=file,
                status=PostStatus.PENDING.value,
            )
        )
        self.db.commit()

    def review(self, post_id: int, approve: bool, remark: str) -> None:
        post = self.get(post_id)
        post.status = (PostStatus.APPROVED if approve else PostStatus.REJECTED).value
        post.remark = remark
        self.db.commit()

    def delete(self, post_id: int) -> None:
        post = self.get(post_id)
        if not self.is_librarian and post.author_id != self.user.id:
            raise ForbiddenError("You can only delete your own post.")
        for model in (PostLike, PostComment):
            self.db.execute(delete(model).where(model.post_id == post_id))
        self.db.delete(post)
        self.db.commit()

    def toggle_like(self, post_id: int) -> None:
        self._published(post_id)
        key = (post_id, author_key(self.user))
        like = self.db.get(PostLike, key)
        if like:
            self.db.delete(like)
        else:
            self.db.add(PostLike(post_id=key[0], author_key=key[1]))
        self.db.commit()

    def comment(self, post_id: int, body: str) -> None:
        self._published(post_id)
        self.db.add(
            PostComment(
                post_id=post_id,
                author_key=author_key(self.user),
                author_name=self.user.name,
                body=body.strip(),
            )
        )
        self.db.commit()

    def delete_comment(self, comment_id: int) -> None:
        comment = self.db.get(PostComment, comment_id)
        if not comment:
            raise NotFoundError("Comment not found.")
        if not self.is_librarian and comment.author_key != author_key(self.user):
            raise ForbiddenError("You can only delete your own comment.")
        self.db.delete(comment)
        self.db.commit()

    def get(self, post_id: int) -> Post:
        post = self.db.get(Post, post_id)
        if not post:
            raise NotFoundError("Post not found.")
        return post

    def readable(self, post_id: int) -> Post:
        post = self.get(post_id)
        if post.status != PostStatus.APPROVED and not (
            self.is_librarian or post.author_id == self.user.id
        ):
            raise NotFoundError("Post not found.")
        return post

    def _published(self, post_id: int) -> None:
        if self.get(post_id).status != PostStatus.APPROVED:
            raise NotFoundError("Post not found.")
