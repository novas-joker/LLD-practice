"""create parking lot schema

Revision ID: 20261220_0001
Revises:
Create Date: 2026-12-20
"""

import sqlalchemy as sa
from alembic import op

revision = "20261220_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "parking_lots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("hourly_rate", sa.Numeric(10, 2), nullable=False),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "parking_floors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("parking_lot_id", sa.Integer(), nullable=False),
        sa.Column("floor_number", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["parking_lot_id"], ["parking_lots.id"]),
        sa.UniqueConstraint(
            "parking_lot_id",
            "floor_number",
            name="uq_floor_lot_number",
        ),
    )
    op.create_table(
        "parking_spots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("floor_id", sa.Integer(), nullable=False),
        sa.Column("spot_number", sa.Integer(), nullable=False),
        sa.Column("is_occupied", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["floor_id"], ["parking_floors.id"]),
        sa.UniqueConstraint("floor_id", "spot_number", name="uq_spot_floor_number"),
    )
    op.create_table(
        "vehicles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("registration_number", sa.String(length=30), nullable=False),
        sa.UniqueConstraint("registration_number"),
    )
    op.create_table(
        "parking_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("parking_spot_id", sa.Integer(), nullable=False),
        sa.Column("entry_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exit_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fee", sa.Numeric(10, 2), nullable=True),
        sa.ForeignKeyConstraint(["vehicle_id"], ["vehicles.id"]),
        sa.ForeignKeyConstraint(["parking_spot_id"], ["parking_spots.id"]),
        sa.CheckConstraint(
            "exit_time IS NULL OR exit_time >= entry_time",
            name="ck_session_exit_after_entry",
        ),
    )
    op.create_index(
        "uq_active_session_vehicle",
        "parking_sessions",
        ["vehicle_id"],
        unique=True,
        postgresql_where=sa.text("exit_time IS NULL"),
    )
    op.create_table(
        "parking_tickets",
        sa.Column("ticket_id", sa.String(length=36), primary_key=True),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["parking_sessions.id"]),
        sa.UniqueConstraint("session_id"),
    )


def downgrade() -> None:
    op.drop_table("parking_tickets")
    op.drop_index("uq_active_session_vehicle", table_name="parking_sessions")
    op.drop_table("parking_sessions")
    op.drop_table("vehicles")
    op.drop_table("parking_spots")
    op.drop_table("parking_floors")
    op.drop_table("parking_lots")
