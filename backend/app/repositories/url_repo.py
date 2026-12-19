from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.models.url import ShortURL


class URLRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, url_id: int) -> ShortURL | None:
        return self.db.get(ShortURL, url_id)

    def get_by_id_and_user(self, url_id: int, user_id: int) -> ShortURL | None:
        stmt = select(ShortURL).where(ShortURL.id == url_id, ShortURL.user_id == user_id)
        return self.db.scalar(stmt)

    def get_by_code(self, short_code: str) -> ShortURL | None:
        stmt = select(ShortURL).where(
            or_(ShortURL.short_code == short_code, ShortURL.custom_alias == short_code)
        )
        return self.db.scalar(stmt)

    def code_exists(self, code: str) -> bool:
        stmt = select(ShortURL.id).where(
            or_(ShortURL.short_code == code, ShortURL.custom_alias == code)
        )
        return self.db.scalar(stmt) is not None

    def create(
        self,
        *,
        user_id: int | None,
        original_url: str,
        short_code: str,
        custom_alias: str | None = None,
        title: str | None = None,
        expires_at: datetime | None = None,
    ) -> ShortURL:
        url = ShortURL(
            user_id=user_id,
            original_url=original_url,
            short_code=short_code,
            custom_alias=custom_alias,
            title=title,
            expires_at=expires_at,
            is_active=True,
            click_count=0,
        )
        self.db.add(url)
        self.db.commit()
        self.db.refresh(url)
        return url

    def update(self, url: ShortURL) -> ShortURL:
        self.db.add(url)
        self.db.commit()
        self.db.refresh(url)
        return url

    def delete(self, url: ShortURL) -> None:
        self.db.delete(url)
        self.db.commit()

    def increment_click_count(self, url_id: int) -> None:
        """Atomically increment click_count to avoid lost updates under concurrency."""
        stmt = (
            update(ShortURL)
            .where(ShortURL.id == url_id)
            .values(click_count=ShortURL.click_count + 1)
        )
        self.db.execute(stmt)
        self.db.commit()

    def list_for_user(
        self,
        user_id: int,
        *,
        search: str | None = None,
        status_filter: str = "all",
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[ShortURL], int]:
        now = datetime.now(timezone.utc)
        conditions = [ShortURL.user_id == user_id]

        if search:
            pattern = f"%{search.strip()}%"
            conditions.append(
                or_(
                    ShortURL.original_url.ilike(pattern),
                    ShortURL.short_code.ilike(pattern),
                    ShortURL.custom_alias.ilike(pattern),
                    ShortURL.title.ilike(pattern),
                )
            )

        if status_filter == "active":
            conditions.append(
                and_(
                    ShortURL.is_active.is_(True),
                    or_(ShortURL.expires_at.is_(None), ShortURL.expires_at > now),
                )
            )
        elif status_filter == "expired":
            conditions.append(and_(ShortURL.expires_at.is_not(None), ShortURL.expires_at <= now))
        elif status_filter == "inactive":
            conditions.append(ShortURL.is_active.is_(False))

        where_clause = and_(*conditions)

        count_stmt = select(func.count(ShortURL.id)).where(where_clause)
        total = int(self.db.scalar(count_stmt) or 0)

        sort_column = {
            "created_at": ShortURL.created_at,
            "click_count": ShortURL.click_count,
            "expires_at": ShortURL.expires_at,
            "short_code": ShortURL.short_code,
        }.get(sort_by, ShortURL.created_at)

        order_expr = sort_column.asc() if sort_order == "asc" else sort_column.desc()

        stmt = (
            select(ShortURL)
            .where(where_clause)
            .order_by(order_expr, ShortURL.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).all())
        return items, total

    def get_all_for_user(self, user_id: int) -> list[ShortURL]:
        stmt = (
            select(ShortURL)
            .where(ShortURL.user_id == user_id)
            .order_by(ShortURL.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_top_for_user(self, user_id: int, limit: int = 5) -> list[ShortURL]:
        stmt = (
            select(ShortURL)
            .where(ShortURL.user_id == user_id)
            .order_by(ShortURL.click_count.desc(), ShortURL.created_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def get_recent_for_user(self, user_id: int, limit: int = 5) -> list[ShortURL]:
        stmt = (
            select(ShortURL)
            .where(ShortURL.user_id == user_id)
            .order_by(ShortURL.created_at.desc(), ShortURL.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())
