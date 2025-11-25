"""Initial Dragon schema from legacy sqlalchemy-migrate.

Revision ID: 001_initial
Revises: 
Create Date: 2025-11-25 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite, mysql

# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create initial Dragon database schema.
    
    This migration recreates the schema from legacy sqlalchemy-migrate
    using modern Alembic approach for OpenStack 2025.1 compatibility.
    """
    
    # Create workload_policy table
    op.create_table(
        'workload_policy',
        sa.Column('id', sa.String(255), nullable=False, primary_key=True),
        sa.Column('tenant_id', sa.String(255), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.String(255), nullable=True),
        sa.Column('status', sa.String(255), nullable=False, default='pending'),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, nullable=True, onupdate=sa.func.now()),
    )
    op.create_index('ix_workload_policy_tenant_id', 'workload_policy', ['tenant_id'])
    op.create_index('ix_workload_policy_name', 'workload_policy', ['name'])
    
    # Create resource_type table
    op.create_table(
        'resource_type',
        sa.Column('id', sa.String(255), nullable=False, primary_key=True),
        sa.Column('name', sa.String(255), nullable=False, unique=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, nullable=True, onupdate=sa.func.now()),
    )
    
    # Create resource table
    op.create_table(
        'resource',
        sa.Column('id', sa.String(255), nullable=False, primary_key=True),
        sa.Column('tenant_id', sa.String(255), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('resource_type_id', sa.String(255), nullable=False),
        sa.Column('resource_id', sa.String(255), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, nullable=True, onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['resource_type_id'], ['resource_type.id']),
    )
    op.create_index('ix_resource_tenant_id', 'resource', ['tenant_id'])
    op.create_index('ix_resource_resource_type_id', 'resource', ['resource_type_id'])
    
    # Create workload_policy_action table
    op.create_table(
        'workload_policy_action',
        sa.Column('id', sa.String(255), nullable=False, primary_key=True),
        sa.Column('workload_policy_id', sa.String(255), nullable=False),
        sa.Column('resource_id', sa.String(255), nullable=False),
        sa.Column('resource_type_id', sa.String(255), nullable=False),
        sa.Column('action_type', sa.String(255), nullable=False),
        sa.Column('action_params', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, nullable=True, onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['workload_policy_id'], ['workload_policy.id']),
        sa.ForeignKeyConstraint(['resource_type_id'], ['resource_type.id']),
    )
    op.create_index('ix_workload_policy_action_workload_policy_id', 'workload_policy_action', ['workload_policy_id'])
    
    # Create workload_policy_execution table
    op.create_table(
        'workload_policy_execution',
        sa.Column('id', sa.String(255), nullable=False, primary_key=True),
        sa.Column('workload_policy_id', sa.String(255), nullable=False),
        sa.Column('status', sa.String(255), nullable=False),
        sa.Column('result', sa.Text, nullable=True),
        sa.Column('started_at', sa.DateTime, nullable=True),
        sa.Column('completed_at', sa.DateTime, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, nullable=True, onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['workload_policy_id'], ['workload_policy.id']),
    )
    op.create_index('ix_workload_policy_execution_workload_policy_id', 'workload_policy_execution', ['workload_policy_id'])
    op.create_index('ix_workload_policy_execution_status', 'workload_policy_execution', ['status'])


def downgrade() -> None:
    """Drop all tables (downgrade)."""
    op.drop_index('ix_workload_policy_execution_status')
    op.drop_index('ix_workload_policy_execution_workload_policy_id')
    op.drop_table('workload_policy_execution')
    
    op.drop_index('ix_workload_policy_action_workload_policy_id')
    op.drop_table('workload_policy_action')
    
    op.drop_index('ix_resource_resource_type_id')
    op.drop_index('ix_resource_tenant_id')
    op.drop_table('resource')
    
    op.drop_table('resource_type')
    
    op.drop_index('ix_workload_policy_name')
    op.drop_index('ix_workload_policy_tenant_id')
    op.drop_table('workload_policy')
