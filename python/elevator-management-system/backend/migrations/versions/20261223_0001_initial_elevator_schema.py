"""initial elevator schema

Revision ID: 20261223_0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "20261223_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "buildings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("min_floor", sa.Integer(), nullable=False),
        sa.Column("max_floor", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("min_floor <= max_floor", name="ck_building_floor_range"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "elevators",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("building_id", sa.Uuid(), nullable=False),
        sa.Column("current_floor", sa.Integer(), nullable=False),
        sa.Column("direction", sa.String(10), nullable=False),
        sa.Column("door_state", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("direction IN ('UP', 'DOWN', 'IDLE')", name="ck_elevator_direction"),
        sa.CheckConstraint("door_state IN ('OPEN', 'CLOSED')", name="ck_elevator_door_state"),
        sa.CheckConstraint("status IN ('ACTIVE', 'OUT_OF_SERVICE', 'MAINTENANCE')", name="ck_elevator_status"),
        sa.ForeignKeyConstraint(["building_id"], ["buildings.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "hall_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("building_id", sa.Uuid(), nullable=False),
        sa.Column("source_floor", sa.Integer(), nullable=False),
        sa.Column("direction", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("assigned_elevator_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("direction IN ('UP', 'DOWN')", name="ck_hall_request_direction"),
        sa.CheckConstraint("status IN ('PENDING', 'ASSIGNED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')", name="ck_hall_request_status"),
        sa.ForeignKeyConstraint(["building_id"], ["buildings.id"]),
        sa.ForeignKeyConstraint(["assigned_elevator_id"], ["elevators.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "destination_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevator_id", sa.Uuid(), nullable=False),
        sa.Column("destination_floor", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')", name="ck_destination_request_status"),
        sa.ForeignKeyConstraint(["elevator_id"], ["elevators.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("destination_requests")
    op.drop_table("hall_requests")
    op.drop_table("elevators")
    op.drop_table("buildings")
