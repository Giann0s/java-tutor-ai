"""add classes, class topics and class exercises

Revision ID: b7c1d2e3f4a5
Revises: a309c9c6c3e2
Create Date: 2026-12-03 15:20:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7c1d2e3f4a5'
down_revision: Union[str, Sequence[str], None] = 'a309c9c6c3e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns(inspector, table):
    return {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("classes"):
        op.create_table(
            "classes",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(), nullable=False, unique=True),
            sa.Column("professor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"),
                      nullable=True, unique=True),
            sa.Column("max_students", sa.Integer(), nullable=False, server_default="25"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )
        op.create_index("ix_classes_id", "classes", ["id"])

    if not inspector.has_table("class_topics"):
        op.create_table(
            "class_topics",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("class_id", sa.Integer(), sa.ForeignKey("classes.id", ondelete="CASCADE"), nullable=False),
            sa.Column("topic_id", sa.Integer(), sa.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False),
            sa.Column("description_override", sa.Text(), nullable=True),
            sa.UniqueConstraint("class_id", "topic_id", name="uq_class_topic"),
        )
        op.create_index("ix_class_topics_id", "class_topics", ["id"])
        op.create_index("ix_class_topics_class_id", "class_topics", ["class_id"])
        op.create_index("ix_class_topics_topic_id", "class_topics", ["topic_id"])

    if not inspector.has_table("class_exercises"):
        op.create_table(
            "class_exercises",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("class_id", sa.Integer(), sa.ForeignKey("classes.id", ondelete="CASCADE"), nullable=False),
            sa.Column("exercise_id", sa.Integer(), sa.ForeignKey("exercise.id", ondelete="CASCADE"),
                      nullable=False),
            sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.UniqueConstraint("class_id", "exercise_id", name="uq_class_exercise"),
        )
        op.create_index("ix_class_exercises_id", "class_exercises", ["id"])
        op.create_index("ix_class_exercises_class_id", "class_exercises", ["class_id"])
        op.create_index("ix_class_exercises_exercise_id", "class_exercises", ["exercise_id"])

    if "class_id" not in _columns(inspector, "users"):
        op.add_column("users", sa.Column("class_id", sa.Integer(), nullable=True))
        op.create_foreign_key("fk_users_class_id", "users", "classes", ["class_id"], ["id"], ondelete="SET NULL")
        op.create_index("ix_users_class_id", "users", ["class_id"])

    topic_cols = _columns(inspector, "topics")
    if "is_default" not in topic_cols:
        op.add_column("topics", sa.Column("is_default", sa.Boolean(), nullable=False, server_default="false"))
        op.execute("UPDATE topics SET is_default = true")
    if "created_by" not in topic_cols:
        op.add_column("topics", sa.Column("created_by", sa.Integer(), nullable=True))
        op.create_foreign_key("fk_topics_created_by", "topics", "users", ["created_by"], ["id"],
                              ondelete="SET NULL")

    exercise_cols = _columns(inspector, "exercise")
    if "creator_id" in exercise_cols:
        op.alter_column("exercise", "creator_id", existing_type=sa.Integer(), nullable=True)
        for fk in inspector.get_foreign_keys("exercise"):
            if fk.get("constrained_columns") == ["creator_id"] and fk.get("name"):
                op.drop_constraint(fk["name"], "exercise", type_="foreignkey")
        op.create_foreign_key("fk_exercise_creator_id", "exercise", "users", ["creator_id"], ["id"],
                              ondelete="SET NULL")
    if "class_id" not in exercise_cols:
        op.add_column("exercise", sa.Column("class_id", sa.Integer(), nullable=True))
        op.create_foreign_key("fk_exercise_class_id", "exercise", "classes", ["class_id"], ["id"],
                              ondelete="SET NULL")
        op.create_index("ix_exercise_class_id", "exercise", ["class_id"])
    if "is_official" not in exercise_cols:
        op.add_column("exercise", sa.Column("is_official", sa.Boolean(), nullable=False, server_default="false"))
    if "shared_with_professors" not in exercise_cols:
        op.add_column("exercise", sa.Column("shared_with_professors", sa.Boolean(), nullable=False,
                                            server_default="false"))

    if "is_public" in exercise_cols:
        op.execute("UPDATE exercise SET is_official = COALESCE(is_public, false)")

        op.execute("""
            INSERT INTO classes (name, professor_id, max_students)
            SELECT 'Τάξη ' || TRIM(COALESCE(u.first_name, '') || ' ' || COALESCE(u.last_name, '')) || ' #' || u.id,
                   u.id, 25
            FROM users u
            WHERE u.role = 'professor'
              AND NOT EXISTS (SELECT 1 FROM classes c WHERE c.professor_id = u.id)
        """)

        op.execute("""
            INSERT INTO class_topics (class_id, topic_id)
            SELECT c.id, t.id FROM classes c CROSS JOIN topics t
            WHERE t.is_default = true
              AND NOT EXISTS (SELECT 1 FROM class_topics ct WHERE ct.class_id = c.id AND ct.topic_id = t.id)
        """)

        op.execute("""
            UPDATE exercise e SET class_id = c.id
            FROM classes c
            WHERE c.professor_id = e.creator_id AND e.is_official = true AND e.class_id IS NULL
        """)
        op.execute("""
            INSERT INTO class_exercises (class_id, exercise_id)
            SELECT e.class_id, e.id FROM exercise e
            WHERE e.is_official = true AND e.class_id IS NOT NULL
              AND NOT EXISTS (SELECT 1 FROM class_exercises ce
                              WHERE ce.class_id = e.class_id AND ce.exercise_id = e.id)
        """)

        op.drop_column("exercise", "is_public")


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column("exercise", sa.Column("is_public", sa.Boolean(), nullable=True, server_default="false"))
    op.execute("UPDATE exercise SET is_public = is_official")

    op.drop_column("exercise", "shared_with_professors")
    op.drop_column("exercise", "is_official")
    op.drop_index("ix_exercise_class_id", table_name="exercise")
    op.drop_constraint("fk_exercise_class_id", "exercise", type_="foreignkey")
    op.drop_column("exercise", "class_id")
    op.drop_constraint("fk_exercise_creator_id", "exercise", type_="foreignkey")
    op.create_foreign_key("exercise_creator_id_fkey", "exercise", "users", ["creator_id"], ["id"])

    op.drop_constraint("fk_topics_created_by", "topics", type_="foreignkey")
    op.drop_column("topics", "created_by")
    op.drop_column("topics", "is_default")

    op.drop_index("ix_users_class_id", table_name="users")
    op.drop_constraint("fk_users_class_id", "users", type_="foreignkey")
    op.drop_column("users", "class_id")

    op.drop_table("class_exercises")
    op.drop_table("class_topics")
    op.drop_table("classes")
