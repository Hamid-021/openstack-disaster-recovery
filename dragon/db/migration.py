# vim: tabstop=4 shiftwidth=4 softtabstop=4

#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

"""Database migration using Alembic.

This module provides database migration functionality using Alembic
instead of the deprecated sqlalchemy-migrate, enabling OpenStack 2025.1
compatibility.
"""

import os
import logging
from alembic.config import Config
from alembic import command

LOG = logging.getLogger(__name__)


def get_alembic_config():
    """Get Alembic configuration."""
    # Find alembic.ini in project root
    alembic_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'alembic')
    alembic_ini = os.path.join(os.path.dirname(__file__), '..', '..', 'alembic.ini')
    
    if not os.path.exists(alembic_ini):
        raise RuntimeError(f"alembic.ini not found at {alembic_ini}")
    
    config = Config(alembic_ini)
    config.set_main_option('script_location', alembic_dir)
    return config


def db_sync(version=None):
    """Migrate the database to `version` or the most recent version.
    
    Args:
        version: Target migration version (e.g., 'head' for latest)
                If None, defaults to 'head' (latest version)
    
    Returns:
        None
        
    Raises:
        RuntimeError: If migration fails or alembic.ini not found
    """
    try:
        config = get_alembic_config()
        
        if version is None:
            target = 'head'  # Latest version
        else:
            target = version
        
        LOG.info(f"Running database migration to {target}")
        command.upgrade(config, target)
        LOG.info("Database migration completed successfully")
        
    except Exception as e:
        LOG.error(f"Database migration failed: {e}")
        raise RuntimeError(f"Database migration failed: {e}")


def db_version():
    """Display the current database version.
    
    Returns:
        Current migration version as string
    """
    try:
        config = get_alembic_config()
        version = command.current(config)
        return version
    except Exception as e:
        LOG.error(f"Failed to get database version: {e}")
        raise RuntimeError(f"Failed to get database version: {e}")


def db_downgrade(version):
    """Downgrade database to a specific version.
    
    Args:
        version: Target version to downgrade to
        
    Returns:
        None
        
    Raises:
        RuntimeError: If downgrade fails
    """
    try:
        config = get_alembic_config()
        LOG.info(f"Downgrading database to version {version}")
        command.downgrade(config, version)
        LOG.info("Database downgrade completed successfully")
    except Exception as e:
        LOG.error(f"Database downgrade failed: {e}")
        raise RuntimeError(f"Database downgrade failed: {e}")


# Keep legacy LazyPluggable interface for backward compatibility
class AlembicMigration:
    """Alembic migration implementation."""
    
    @staticmethod
    def db_sync(version=None):
        """Sync database (compatible with legacy interface)."""
        return db_sync(version)
    
    @staticmethod
    def db_version():
        """Get database version (compatible with legacy interface)."""
        return db_version()


# Create instance for backward compatibility
IMPL = AlembicMigration()
INIT_VERSION = 0
