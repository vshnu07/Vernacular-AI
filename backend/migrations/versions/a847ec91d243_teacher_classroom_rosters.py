"""Add teacher classrooms and private student enrollment codes."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a847ec91d243"
down_revision: Union[str, Sequence[str], None] = "673d557be42c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "classrooms",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("teacher_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("grade", sa.Integer(), nullable=False),
        sa.Column("invite_code", sa.String(length=12), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["teacher_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("invite_code"),
    )
    op.create_index("ix_classrooms_teacher_id", "classrooms", ["teacher_id"], unique=False)
    op.create_index("ix_classrooms_invite_code", "classrooms", ["invite_code"], unique=True)
    op.create_table(
        "classroom_enrollments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("classroom_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["classroom_id"], ["classrooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("student_id", name="uq_classroom_enrollment_student"),
    )
    op.create_index("ix_classroom_enrollments_classroom_id", "classroom_enrollments", ["classroom_id"], unique=False)
    op.create_index("ix_classroom_enrollments_student_id", "classroom_enrollments", ["student_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_classroom_enrollments_student_id", table_name="classroom_enrollments")
    op.drop_index("ix_classroom_enrollments_classroom_id", table_name="classroom_enrollments")
    op.drop_table("classroom_enrollments")
    op.drop_index("ix_classrooms_invite_code", table_name="classrooms")
    op.drop_index("ix_classrooms_teacher_id", table_name="classrooms")
    op.drop_table("classrooms")
