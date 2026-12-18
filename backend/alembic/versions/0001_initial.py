"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-17
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

STATUSES = ("wishlist", "applied", "interview", "offer", "rejected")


def _fk(target: str) -> sa.ForeignKey:
    return sa.ForeignKey(target, ondelete="CASCADE")


def upgrade() -> None:
    status_enum = postgresql.ENUM(*STATUSES, name="application_status", create_type=False)
    status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "applications",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("user_id", sa.Uuid, _fk("users.id"), nullable=False),
        sa.Column("company", sa.String(200), nullable=False),
        sa.Column("role", sa.String(200), nullable=False),
        sa.Column("job_url", sa.String(1000)),
        sa.Column("location", sa.String(200)),
        sa.Column("salary_min", sa.Integer),
        sa.Column("salary_max", sa.Integer),
        sa.Column("status", status_enum, nullable=False),
        sa.Column("position", sa.Float, nullable=False),
        sa.Column("applied_on", sa.Date),
        sa.Column("follow_up_on", sa.Date),
        sa.Column("notes", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_applications_user_status_position", "applications", ["user_id", "status", "position"])
    op.create_index("ix_applications_user_follow_up_on", "applications", ["user_id", "follow_up_on"])

    op.create_table(
        "status_history",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("application_id", sa.Uuid, _fk("applications.id"), nullable=False),
        sa.Column("from_status", status_enum),
        sa.Column("to_status", status_enum, nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_status_history_application_changed", "status_history", ["application_id", "changed_at"])

    op.create_table(
        "reminders",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("application_id", sa.Uuid, _fk("applications.id"), nullable=False),
        sa.Column("remind_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent", sa.Boolean, nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_reminders_sent_remind_at", "reminders", ["sent", "remind_at"])

    op.create_table(
        "resumes",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("user_id", sa.Uuid, _fk("users.id"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("text_content", sa.Text, nullable=False),
    )
    op.create_index("ix_resumes_user_id", "resumes", ["user_id"])


def downgrade() -> None:
    for table in ("resumes", "reminders", "status_history", "applications", "users"):
        op.drop_table(table)
    op.execute("DROP TYPE IF EXISTS application_status")
