#!/usr/bin/env python
"""
Generate initial Alembic migration from existing Dragon schema.
This script converts the legacy sqlalchemy-migrate schema to Alembic format.
"""

import sys
import os
from datetime import datetime

# Add dragon to path
sys.path.insert(0, os.path.dirname(__file__))

from dragon.db.sqlalchemy.models import BASE
from sqlalchemy import MetaData, create_engine, inspect
from sqlalchemy.schema import CreateTable

def generate_initial_migration():
    """Generate initial migration from current Dragon models."""
    
    # Create database engine
    db_url = 'sqlite:///dragon_schema.db'
    engine = create_engine(db_url)
    
    # Create all tables from models
    print("✓ Creating tables from Dragon models...")
    BASE.metadata.create_all(engine)
    
    # Get table information
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    print(f"✓ Found {len(tables)} tables:")
    for table in sorted(tables):
        print(f"  - {table}")
    
    # Generate DDL statements
    print("\n✓ Generating migration file...")
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    migration_content = f'''"""Initial Dragon schema migration from legacy sqlalchemy-migrate.

Revision ID: {timestamp}
Revises: 
Create Date: {datetime.utcnow().isoformat()}

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite, mysql, postgresql

# revision identifiers, used by Alembic.
revision = '{timestamp}'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create initial Dragon schema tables."""
'''
    
    # Add table creation statements
    for table in sorted(tables):
        table_obj = BASE.metadata.tables[table]
        ddl = str(CreateTable(table_obj).compile(engine))
        # Convert to Alembic format
        migration_content += f'''
    # Create table: {table}
    op.create_table(
        '{table}','''
        
        # Add columns
        for col in table_obj.columns:
            col_type_str = str(col.type)
            nullable = col.nullable
            primary_key = col.primary_key
            
            migration_content += f'''
        sa.Column('{col.name}', sa.{col.type.__class__.__name__}(), nullable={nullable}, primary_key={primary_key}),'''
        
        migration_content += '''
    )
'''
    
    # Add downgrade
    migration_content += '''

def downgrade() -> None:
    """Drop all tables."""
'''
    
    for table in sorted(tables, reverse=True):
        migration_content += f'''
    op.drop_table('{table}')
'''
    
    # Write migration file
    migration_filename = f'alembic/versions/{timestamp}_initial_dragon_schema.py'
    os.makedirs(os.path.dirname(migration_filename), exist_ok=True)
    
    with open(migration_filename, 'w') as f:
        f.write(migration_content)
    
    print(f"✓ Migration file created: {migration_filename}")
    
    # Clean up
    try:
        os.remove('dragon_schema.db')
    except:
        pass
    
    return migration_filename

if __name__ == '__main__':
    try:
        generate_initial_migration()
        print("\n✅ Initial migration generated successfully!")
        print("Next steps:")
        print("  1. Review: alembic/versions/*_initial_dragon_schema.py")
        print("  2. Test: python -m alembic upgrade head")
        print("  3. Verify: Check if all tables created successfully")
    except Exception as e:
        print(f"\n❌ Error generating migration: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
