"""Add document grade, subject and review status."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "673d557be42c"
down_revision: Union[str, Sequence[str], None] = "c1d1528b6ee8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("documents")}
    indexes = {index["name"] for index in inspector.get_indexes("documents")}
    foreign_keys = inspector.get_foreign_keys("documents")
    has_subject_fk = any(fk.get("constrained_columns") == ["subject_id"] for fk in foreign_keys)
    with op.batch_alter_table("documents") as batch:
        if "subject_id" not in columns:
            batch.add_column(sa.Column("subject_id", sa.Integer(), nullable=True))
        if "grade" not in columns:
            batch.add_column(sa.Column("grade", sa.Integer(), nullable=False, server_default="3"))
        if "approved" not in columns:
            batch.add_column(sa.Column("approved", sa.Boolean(), nullable=False, server_default=sa.false()))
        if not has_subject_fk:
            batch.create_foreign_key("fk_documents_subject_id_subjects", "subjects", ["subject_id"], ["id"], ondelete="SET NULL")
    for name, column in (("ix_documents_approved", "approved"), ("ix_documents_grade", "grade"), ("ix_documents_subject_id", "subject_id")):
        if name not in indexes:
            op.create_index(name, "documents", [column], unique=False)


def downgrade() -> None:
    inspector = inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("documents")}
    indexes = {index["name"] for index in inspector.get_indexes("documents")}
    for name in ("ix_documents_subject_id", "ix_documents_grade", "ix_documents_approved"):
        if name in indexes:
            op.drop_index(name, table_name="documents")
    with op.batch_alter_table("documents") as batch:
        if "subject_id" in columns:
            batch.drop_column("subject_id")
        if "grade" in columns:
            batch.drop_column("grade")
        if "approved" in columns:
            batch.drop_column("approved")
