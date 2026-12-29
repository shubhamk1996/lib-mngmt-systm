from typing import Literal

from fastapi import APIRouter, Depends, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_librarian, require_member, require_staff
from app.core.database import get_db
from app.core.exceptions import AppError
from app.schemas.auth import CurrentUser
from app.schemas.common import Message
from app.schemas.features import CommentInput, PostReview
from app.services.feed import FeedService
from app.services.files import DOCUMENTS, path_of, save_upload

router = APIRouter(tags=["feed"])


def feed_service(
    user: CurrentUser = Depends(require_member), db: Session = Depends(get_db)
) -> FeedService:
    return FeedService(db, user)


@router.get("/posts")
def list_posts(feed: FeedService = Depends(feed_service)) -> list[dict]:
    return feed.list()


@router.post("/posts", response_model=Message, status_code=201)
def create_post(
    kind: Literal["Research Paper", "Thought", "Knowledge"] = Form(),
    title: str = Form(min_length=1, max_length=200),
    body: str = Form(min_length=1, max_length=5000),
    file: UploadFile | None = None,
    feed: FeedService = Depends(feed_service),
):
    if not title.strip() or not body.strip():
        raise AppError("Title and text cannot be blank.")
    saved = save_upload(file, DOCUMENTS) if file and file.filename else None
    feed.create(kind, title.strip(), body.strip(), saved)
    return Message(message="Sent to the librarian for approval.")


@router.post(
    "/posts/{post_id}/review", response_model=Message, dependencies=[Depends(require_librarian)]
)
def review(post_id: int, data: PostReview, feed: FeedService = Depends(feed_service)):
    feed.review(post_id, data.approve, data.remark)
    return Message(message="Post published." if data.approve else "Post rejected.")


@router.delete("/posts/{post_id}", response_model=Message)
def delete_post(post_id: int, feed: FeedService = Depends(feed_service)):
    feed.delete(post_id)
    return Message(message="Post deleted.")


@router.post("/posts/{post_id}/like", response_model=Message)
def like(post_id: int, feed: FeedService = Depends(feed_service)):
    feed.toggle_like(post_id)
    return Message(message="Saved.")


@router.post("/posts/{post_id}/comments", response_model=Message)
def comment(post_id: int, data: CommentInput, feed: FeedService = Depends(feed_service)):
    feed.comment(post_id, data.body)
    return Message(message="Comment added.")


@router.delete("/comments/{comment_id}", response_model=Message)
def delete_comment(comment_id: int, feed: FeedService = Depends(feed_service)):
    feed.delete_comment(comment_id)
    return Message(message="Comment deleted.")


@router.get("/posts/{post_id}/file")
def post_file(post_id: int, feed: FeedService = Depends(feed_service)):
    post = feed.readable(post_id)
    return FileResponse(
        path_of(post.file or ""),
        media_type="application/pdf",
        filename=f"post-{post.id}.pdf",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.get("/posts/{post_id}/preview")
def preview_post_file(post_id: int, feed: FeedService = Depends(feed_service)):
    """Inline PDF preview with the same access checks as download."""
    post = feed.readable(post_id)
    return FileResponse(
        path_of(post.file or ""),
        media_type="application/pdf",
        filename=f"post-{post.id}.pdf",
        content_disposition_type="inline",
        headers={"X-Content-Type-Options": "nosniff"},
    )


# Librarian photos; names are random and only images are served here.
@router.get("/files/{name}", dependencies=[Depends(require_staff)])
def photo(name: str):
    path = path_of(name if name.endswith((".png", ".jpg")) else "")
    return FileResponse(path, headers={"X-Content-Type-Options": "nosniff"})
