#!/usr/bin/env python
"""Verify Alembic database migration was successful."""

import sqlite3
import sys

def verify_database():
    """Verify database tables were created."""
    try:
        conn = sqlite3.connect('dragon.db')
        cur = conn.cursor()
        
        # Get all tables
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = [row[0] for row in cur.fetchall()]
        
        print("✓ Database Migration Verification")
        print("=" * 50)
        print(f"\n✓ Database file: dragon.db")
        print(f"✓ Tables created: {len(tables)}")
        print("\nTable List:")
        for table in tables:
            # Get column info
            cur.execute(f"PRAGMA table_info({table})")
            columns = cur.fetchall()
            print(f"  • {table} ({len(columns)} columns)")
            for col in columns:
                col_name, col_type = col[1], col[2]
                print(f"      - {col_name}: {col_type}")
        
        # Check alembic_version table
        cur.execute("SELECT version_num FROM alembic_version")
        version = cur.fetchone()
        if version:
            print(f"\n✓ Current Migration Version: {version[0]}")
        
        conn.close()
        print("\n✅ Database verification PASSED\n")
        return True
        
    except Exception as e:
        print(f"\n❌ Database verification FAILED: {e}\n")
        return False

if __name__ == '__main__':
    success = verify_database()
    sys.exit(0 if success else 1)
