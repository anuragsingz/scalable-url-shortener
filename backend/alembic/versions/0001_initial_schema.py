"""Initial schema: users, urls, click_analytics

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-19
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_id", "users", ["id"], unique=False)
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "urls",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("original_url", sa.Text(), nullable=False),
        sa.Column("short_code", sa.String(length=64), nullable=False),
        sa.Column("custom_alias", sa.String(length=64), nullable=True),
        sa.Column("title", sa.String(length=120), nullable=True),
        sa.Column("click_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_urls_id", "urls", ["id"], unique=False)
    op.create_index("ix_urls_user_id", "urls", ["user_id"], unique=False)
    op.create_index("ix_urls_short_code", "urls", ["short_code"], unique=True)
    op.create_index("ix_urls_custom_alias", "urls", ["custom_alias"], unique=True)
    op.create_index("ix_urls_created_at", "urls", ["created_at"], unique=False)
    op.create_index("ix_urls_expires_at", "urls", ["expires_at"], unique=False)
    op.create_index("ix_urls_is_active", "urls", ["is_active"], unique=False)
    op.create_index("ix_urls_user_created", "urls", ["user_id", "created_at"], unique=False)
    op.create_index(
        "ix_urls_user_active_expires", "urls", ["user_id", "is_active", "expires_at"], unique=False
    )
    op.create_index("ix_urls_lookup_active", "urls", ["short_code", "is_active"], unique=False)

    op.create_table(
        "click_analytics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("url_id", sa.Integer(), nullable=False),
        sa.Column("clicked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("referrer", sa.String(length=512), nullable=True),
        sa.Column("device_type", sa.String(length=32), nullable=False),
        sa.Column("browser", sa.String(length=64), nullable=False),
        sa.Column("country", sa.String(length=64), nullable=True),
        sa.Column("visitor_identifier", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(["url_id"], ["urls.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_click_analytics_id", "click_analytics", ["id"], unique=False)
    op.create_index("ix_click_analytics_url_id", "click_analytics", ["url_id"], unique=False)
    op.create_index("ix_click_analytics_clicked_at", "click_analytics", ["clicked_at"], unique=False)
    op.create_index(
        "ix_click_analytics_url_clicked", "click_analytics", ["url_id", "clicked_at"], unique=False
    )
    op.create_index(
        "ix_click_analytics_url_visitor",
        "click_analytics",
        ["url_id", "visitor_identifier"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("click_analytics")
    op.drop_table("urls")
    op.drop_table("users")
