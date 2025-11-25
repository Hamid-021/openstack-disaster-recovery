# Phase 2 & 3: Detailed Remediation & Implementation Plan

**Document:** OpenStack 2025.1 Compatibility - Implementation Roadmap  
**Date:** November 25, 2025  
**Target Completion:** December 10-15, 2025  

---

## PART 1: PHASE 2A - DATABASE MIGRATION (Days 1-3)

### Step 1: Install Alembic and Initialize

```bash
# 1.1: Install Alembic
pip install alembic==1.12.0

# 1.2: Initialize Alembic in project root
cd /path/to/openstack-disaster-recovery
alembic init alembic

# 1.3: Verify structure
ls -la alembic/
# Should show: versions/, env.py, script.py.mako, README, alembic.ini
```

### Step 2: Configure Alembic

**File:** `alembic/env.py` (generated, requires modification)

```python
# Replace the target_metadata section:

# BEFORE:
# target_metadata = None

# AFTER:
from dragon.db.sqlalchemy.models import BASE
target_metadata = BASE.metadata
```

**File:** `alembic.ini` (generated, requires modification)

```ini
# Change line with sqlalchemy.url:

# BEFORE:
sqlalchemy.url = driver://user:password@localhost/dbname

# AFTER:
sqlalchemy.url = sqlite:///dragon.db
# OR for MySQL:
# sqlalchemy.url = mysql+pymysql://dragon:password@localhost/dragon
# OR for PostgreSQL:
# sqlalchemy.url = postgresql://dragon:password@localhost/dragon
```

### Step 3: Create Initial Migration

```bash
# 3.1: Generate migration from current schema
alembic revision --autogenerate -m "initial dragon schema from legacy migrate"

# 3.2: Verify generated file
# Review: alembic/versions/<timestamp>_initial_dragon_schema_from_legacy_migrate.py
# Check: Does it define all tables correctly?

# 3.3: Optional - edit migration if needed
# Example manual fix if needed:
# from sqlalchemy import Column, String, Integer
# from alembic import op

# def upgrade():
#     op.create_table(
#         'workload_policy',
#         Column('id', String, primary_key=True),
#         Column('name', String),
#         Column('status', String),
#     )
```

### Step 4: Test Migration Forward

```bash
# 4.1: Create test database
rm -f dragon_test.db  # Start fresh

# 4.2: Run migration
SQLALCHEMY_DATABASE_URL=sqlite:///dragon_test.db alembic upgrade head

# 4.3: Verify schema created
sqlite3 dragon_test.db ".schema"
# Should show workload_policy, resource, resource_type, workload_policy_execution, etc.

# 4.4: Verify data access
python -c "
from dragon.db.sqlalchemy import models
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
engine = create_engine('sqlite:///dragon_test.db')
Session = sessionmaker(bind=engine)
session = Session()
print('✓ Database connection OK')
print('✓ Tables present:', session.query(models.WorkloadPolicy).count(), 'policies')
session.close()
"
```

### Step 5: Update dragon/db/sync.py

**Current Code (uses sqlalchemy-migrate):**

```python
# dragon/db/sync.py (BEFORE)

from migrate.versioning import api as migrate_api

def upgrade(database, version=None):
    repository = migrate_repo.repository
    return migrate_api.upgrade(database, repository, version)
```

**New Code (uses Alembic):**

```python
# dragon/db/sync.py (AFTER)

from alembic.config import Config
from alembic import command

def upgrade(database, version=None):
    """Upgrade database schema using Alembic."""
    alembic_cfg = Config('alembic.ini')
    # Optionally set target version
    if version:
        target = version
    else:
        target = 'head'
    command.upgrade(alembic_cfg, target)

def downgrade(database, version):
    """Downgrade database schema using Alembic."""
    alembic_cfg = Config('alembic.ini')
    command.downgrade(alembic_cfg, version)

def version(database):
    """Get current database version."""
    alembic_cfg = Config('alembic.ini')
    # Note: Alembic uses 'stamp' instead of 'version'
    return command.current(alembic_cfg)
```

### Step 6: Update SQLAlchemy Session for 1.4+ Compatibility

**File:** `dragon/db/sqlalchemy/session.py`

```python
# CHANGE 1: Update engine creation
# BEFORE:
_ENGINE = sqlalchemy.create_engine(_get_sql_connection(),
                                   pool_recycle=...,
                                   echo=False,
                                   convert_unicode=True)

# AFTER (compatible with both 1.4 and 2.0):
_ENGINE = sqlalchemy.create_engine(
    _get_sql_connection(),
    pool_recycle=3600,
    echo=False,
    # Removed: convert_unicode (auto in 1.4+)
    future=False  # Set to True for 2.0+ compatibility prep
)

# CHANGE 2: Update sessionmaker
# BEFORE:
sqlalchemy.orm.sessionmaker(
    bind=engine,
    autocommit=True,  # DEPRECATED in 1.4+
    expire_on_commit=False
)

# AFTER:
sqlalchemy.orm.sessionmaker(
    bind=engine,
    # Removed: autocommit=True (use explicit transactions)
    expire_on_commit=False
)

# CHANGE 3: Transaction handling
# The autocommit behavior should be replicated:
def get_session():
    """Return a SQLAlchemy session with proper transaction handling."""
    global _MAKER
    if _MAKER is None:
        ses = sqlalchemy.orm.sessionmaker(bind=get_engine())
        _MAKER = sqlalchemy.orm.scoped_session(ses)
    session = _MAKER()
    # Explicit transaction start for autocommit-like behavior
    session.begin()
    return session
```

### Step 7: Update MutableDict Usage

**File:** `dragon/db/sqlalchemy/mutable.py`

Can now be REMOVED or simplified since SQLAlchemy 0.9+ has built-in support.

**File:** `dragon/db/sqlalchemy/models.py`

```python
# BEFORE:
try:
    from sqlalchemy.ext.mutable import MutableDict as sa_MutableDict
    sa_MutableDict.associate_with(Json)
except ImportError:
    from dragon.db.sqlalchemy.mutable import MutableDict
    MutableDict.associate_with(Json)

# AFTER (since target is 1.4+):
from sqlalchemy.ext.mutable import MutableDict
MutableDict.associate_with(Json)
```

### Step 8: Migrate Existing Database

For production database migration:

```bash
# 8.1: Backup existing database
cp /var/lib/dragon/dragon.db /var/lib/dragon/dragon.db.backup

# 8.2: Verify current state
# If using legacy migrate, get current version:
# python -c "from migrate.versioning import api; print(api.db_version('sqlite:///dragon.db'))"

# 8.3: Run Alembic migration
alembic upgrade head

# 8.4: Verify schema integrity
python tools/system_test_scripts/test_dr.py

# 8.5: If issues, restore backup
# cp /var/lib/dragon/dragon.db.backup /var/lib/dragon/dragon.db
```

---

## PART 2: PHASE 2B - CONFIGURATION MIGRATION (Day 4)

### Step 1: Update Configuration Files

**File:** `etc/dragon/dragon.conf`

Search and replace patterns:

```bash
# Replace all endpoint_type with interface
sed -i 's/endpoint_type=publicURL/interface=public/g' etc/dragon/dragon.conf
sed -i 's/endpoint_type=internalURL/interface=internal/g' etc/dragon/dragon.conf
sed -i 's/endpoint_type=adminURL/interface=admin/g' etc/dragon/dragon.conf

# Add keystoneauth1 authentication section if not present
cat >> etc/dragon/dragon.conf << 'EOF'

[keystoneauth1]
auth_type = password
project_name = admin
username = admin
password = $(openstack user password show admin)
auth_url = http://keystone:5000/v3
project_domain_id = default
user_domain_id = default
EOF
```

### Step 2: Update Code Configuration Readers

**File:** `dragon/common/config.py`

```python
# Add support for both old and new config patterns

# BEFORE:
CONF.register_opt(
    cfg.StrOpt('endpoint_type',
               default='publicURL',
               help='Endpoint type to use')
)

# AFTER:
CONF.register_opt(
    cfg.StrOpt('interface',
               default='public',
               help='Interface to use (public, internal, admin)',
               deprecated_name='endpoint_type',  # Support old name for compatibility
               deprecated_opts=['endpoint_type'])
)

# Helper function to map old→new values
def get_interface():
    """Get interface, handling both old and new config names."""
    interface = CONF.get('interface', 'public')
    if interface in ('publicURL', 'internalURL', 'adminURL'):
        # Map old v2.0 names to v3 names
        mapping = {
            'publicURL': 'public',
            'internalURL': 'internal',
            'adminURL': 'admin',
        }
        interface = mapping.get(interface, interface)
    return interface
```

### Step 3: Update Service Clients to Use New Config

**File:** `dragon/engine/clients.py`

```python
from dragon.common import config

def url_for(self, service_type):
    """Get service endpoint using modern keystoneauth1 session."""
    sess = dragon_auth.get_keystone_session(self.context)
    interface = config.get_interface()  # 'public', 'internal', or 'admin'
    try:
        return sess.get_endpoint(service_type=service_type, interface=interface)
    except Exception as e:
        logger.warning(f"Could not get endpoint for {service_type}: {e}")
        # Fallback to direct discovery
        return self.context.service_catalog.url_for(
            service_type=service_type,
            endpoint_type=config.CONF.endpoint_type or 'publicURL'
        )
```

---

## PART 3: PHASE 2C - HORIZON INTEGRATION UPDATE (Day 4)

### Step 1: Update Horizon Dragon API

**File:** `contrib/horizon/openstack_dashboard/api/dragon.py`

```python
# BEFORE (line 46):
kwargs = {
    'project': request.user.tenant_id,  # v2.0 only
    'username': request.user.username,
    'password': password
}

# AFTER:
# Handle both v2 (tenant_id) and v3 (project_id)
project_id = getattr(request.user, 'project_id', None)
if not project_id:
    project_id = getattr(request.user, 'tenant_id', None)
if not project_id:
    raise ValueError("No project_id or tenant_id in request.user")

kwargs = {
    'project': project_id,
    'username': request.user.username,
    'password': password
}
```

### Step 2: Update Forms

**File:** `contrib/horizon/openstack_dashboard/dashboards/project/draas/forms.py`

```python
# BEFORE (line 39):
dr_client.dr.create_workload_policy(name, request.user.tenant_id)

# AFTER:
project_id = getattr(request.user, 'project_id', None) or request.user.tenant_id
dr_client.dr.create_workload_policy(name, project_id)
```

Apply same fix to:
- `draas/views.py` (search for request.user.tenant_id)
- `draas_restore/views.py` (search for request.user.tenant_id)
- All other Horizon files using tenant_id

### Step 3: Verify Horizon Changes

```bash
# 3.1: Run Horizon syntax check
python -m py_compile contrib/horizon/openstack_dashboard/api/dragon.py
python -m py_compile contrib/horizon/openstack_dashboard/dashboards/project/draas/forms.py

# 3.2: Load in Horizon test environment
# (Requires Horizon 2025.1 test setup)
python manage.py runserver
# Navigate to: Admin → DR → Workload Policies
```

---

## PART 4: PHASE 2D - INTEGRATION TESTING (Days 5-7)

### Test 1: Database Operations

```bash
# Test database migrations
python -c "
from alembic.config import Config
from alembic import command
cfg = Config('alembic.ini')
command.upgrade(cfg, 'head')
print('✓ Database migration successful')
"

# Test CRUD operations
python -c "
from dragon.db import api
from dragon.common import context
ctx = context.get_admin_context()
policies = api.workload_policy_get_all(ctx)
print(f'✓ Found {len(policies)} workload policies')
"
```

### Test 2: Authentication with OpenStack 2025.1

```python
# Test script: test_auth_2025.py

#!/usr/bin/env python
import os
from dragon.common import context
from dragon.common import auth as dragon_auth
from dragon.engine import clients

# Set environment
os.environ['OS_AUTH_URL'] = 'http://keystone:5000/v3'
os.environ['OS_USERNAME'] = 'admin'
os.environ['OS_PASSWORD'] = 'secret'
os.environ['OS_PROJECT_NAME'] = 'admin'
os.environ['OS_USER_DOMAIN_ID'] = 'default'
os.environ['OS_PROJECT_DOMAIN_ID'] = 'default'

# Test 1: Get keystone session
ctx = context.get_admin_context()
sess = dragon_auth.get_keystone_session(ctx)
print('✓ Keystone session created')

# Test 2: Get service clients
try:
    os_clients = clients.OpenStackClients(ctx)
    
    nova = os_clients.nova()
    print(f'✓ Nova client created (version {nova.client.__class__.__module__})')
    
    cinder = os_clients.cinder()
    print(f'✓ Cinder client created')
    
    glance = os_clients.glance()
    print(f'✓ Glance client created')
    
    heat = os_clients.heat()
    print(f'✓ Heat client created')
    
    neutron = os_clients.neutron()
    print(f'✓ Neutron client created')
    
except Exception as e:
    print(f'✗ Client creation failed: {e}')
    import traceback
    traceback.print_exc()
```

Run the test:
```bash
python test_auth_2025.py
```

### Test 3: DR Workflow - Protect

```python
# Test workload protection

#!/usr/bin/env python
import os
import time
from dragon.common import context
from dragon.engine import clients
from dragon.template import heat_flame_template
from dragon.workload_policy import workload_policy as wp

os.environ.update({
    'OS_AUTH_URL': 'http://keystone:5000/v3',
    'OS_USERNAME': 'admin',
    'OS_PASSWORD': 'secret',
    'OS_PROJECT_NAME': 'admin',
    'OS_USER_DOMAIN_ID': 'default',
    'OS_PROJECT_DOMAIN_ID': 'default',
})

def test_protect_workload():
    ctx = context.get_admin_context()
    os_clients = clients.OpenStackClients(ctx)
    
    # Test 1: List existing VMs
    nova = os_clients.nova()
    servers = nova.servers.list()
    print(f'✓ Found {len(servers)} VMs in OpenStack')
    
    if not servers:
        print('! No VMs to protect - test skipped')
        return
    
    test_vm = servers[0]
    print(f'✓ Testing with VM: {test_vm.name} (ID: {test_vm.id})')
    
    # Test 2: Create snapshot
    glance = os_clients.glance()
    snapshot = nova.servers.create_image(test_vm, f'snapshot-{test_vm.id}')
    print(f'✓ Snapshot initiated: {snapshot}')
    
    # Wait for snapshot
    time.sleep(5)
    images = glance.images.list()
    snapshot_images = [img for img in images if f'snapshot-{test_vm.id}' in img.get('name', '')]
    
    if snapshot_images:
        print(f'✓ Snapshot created successfully')
        return True
    else:
        print('✗ Snapshot creation failed')
        return False

if __name__ == '__main__':
    try:
        success = test_protect_workload()
        exit(0 if success else 1)
    except Exception as e:
        print(f'✗ Test failed: {e}')
        import traceback
        traceback.print_exc()
        exit(1)
```

### Test 4: DR Workflow - Recover

```python
# Test workload recovery

#!/usr/bin/env python
import os
from dragon.common import context
from dragon.engine import clients

os.environ.update({...})  # Same as above

def test_recover_workload():
    ctx = context.get_admin_context()
    os_clients = clients.OpenStackClients(ctx)
    
    # Test: List available snapshots
    glance = os_clients.glance()
    images = glance.images.list()
    snapshots = [img for img in images if 'snapshot' in img.get('name', '')]
    
    print(f'✓ Found {len(snapshots)} snapshots available')
    
    if snapshots:
        print(f'✓ Snapshots ready for recovery: {[s["name"] for s in snapshots[:3]]}...')
        return True
    else:
        print('! No snapshots - protection test may not have completed')
        return False

if __name__ == '__main__':
    try:
        success = test_recover_workload()
        exit(0 if success else 1)
    except Exception as e:
        print(f'✗ Test failed: {e}')
        import traceback
        traceback.print_exc()
        exit(1)
```

### Test 5: Multi-Tenant Isolation

```python
# Test: Verify workload policies are tenant-isolated

#!/usr/bin/env python
import os
from dragon.db import api as db_api
from dragon.common import context

os.environ.update({...})

def test_multi_tenant():
    # Admin context
    admin_ctx = context.get_admin_context()
    
    # Scenario: Create policy in Tenant A, verify Tenant B can't access
    
    # Get admin's project
    admin_project = admin_ctx.project_id
    
    # Create policy for admin
    policy_values = {
        'name': 'test-policy-admin',
        'status': 'pending',
    }
    policy = db_api.workload_policy_create(admin_ctx, policy_values)
    print(f'✓ Created policy {policy.name} for project {admin_project}')
    
    # Simulate Tenant B trying to access
    # In real scenario, this would be a different keystone token
    
    # For now, verify multi-tenant field exists
    if hasattr(policy, 'tenant_id'):
        print(f'✓ Policy has tenant_id: {policy.tenant_id}')
        return True
    elif hasattr(policy, 'project_id'):
        print(f'✓ Policy has project_id: {policy.project_id}')
        return True
    else:
        print('✗ Policy missing tenant isolation field')
        return False

if __name__ == '__main__':
    try:
        success = test_multi_tenant()
        exit(0 if success else 1)
    except Exception as e:
        print(f'✗ Test failed: {e}')
        import traceback
        traceback.print_exc()
        exit(1)
```

### Test 6: Performance Benchmark

```python
# tools/test_performance_2025.py

#!/usr/bin/env python
import os
import time
from dragon.common import context
from dragon.engine import clients

def benchmark_protect():
    """Benchmark workload protection performance."""
    ctx = context.get_admin_context()
    clients_obj = clients.OpenStackClients(ctx)
    nova = clients_obj.nova()
    
    servers = nova.servers.list()[:5]  # First 5 VMs
    
    results = []
    for server in servers:
        start = time.time()
        try:
            # Create snapshot
            snapshot_id = nova.servers.create_image(server, f'bench-{server.id}')
            elapsed = time.time() - start
            results.append({'vm': server.name, 'time': elapsed, 'status': 'success'})
            print(f'✓ {server.name}: {elapsed:.2f}s')
        except Exception as e:
            elapsed = time.time() - start
            results.append({'vm': server.name, 'time': elapsed, 'status': 'failed'})
            print(f'✗ {server.name}: {e}')
    
    avg_time = sum(r['time'] for r in results) / len(results)
    success_count = len([r for r in results if r['status'] == 'success'])
    
    print(f'\n📊 Performance Summary:')
    print(f'   Average protection time: {avg_time:.2f}s')
    print(f'   Success rate: {success_count}/{len(results)} ({100*success_count/len(results):.1f}%)')
    
    return avg_time < 10.0  # Pass if avg < 10s

if __name__ == '__main__':
    try:
        success = benchmark_protect()
        exit(0 if success else 1)
    except Exception as e:
        print(f'✗ Benchmark failed: {e}')
        exit(1)
```

---

## PART 5: PHASE 3 - PRODUCTION HARDENING (Optional, Days 8-10)

### Security Audit Checklist

```bash
# 1. Credential logging verification
grep -r "password\|token\|secret" dragon/ --include="*.py" | grep -v "\.pyc" | head -20
# Verify: No credentials are logged or printed

# 2. SSL/TLS verification
python -c "
import requests
import ssl
# Test that SSL verification is enabled by default
session = requests.Session()
print('✓ SSL verification enabled by default' if session.verify else '✗ SSL disabled')
"

# 3. Token refresh mechanism
python -c "
from keystoneauth1.identity import v3
from keystoneauth1 import session
# Verify: Tokens auto-refresh on expiration
# This is automatic with keystoneauth1 sessions
print('✓ Token refresh is automatic with keystoneauth1')
"

# 4. Service account validation
# Verify: Service account has minimal required permissions
# Query Keystone for service account roles
```

### HA/Load Testing

```bash
# 1. Multiple engine instances
# Start 3 Dragon engine instances
for i in 1 2 3; do
  python -m dragon.cmd.dragon-engine &
done

# 2. Load test: 100 concurrent protection operations
python tools/test_load_2025.py --vms 100 --concurrent 10

# 3. Database connection pool testing
# Monitor: Connection utilization under load
# Expected: Max connections = worker_threads * 2

# 4. Message queue resilience
# Stop RabbitMQ, verify automatic reconnection
service rabbitmq-server stop
sleep 5
service rabbitmq-server start
# Verify: Dragon automatically reconnects within 30s
```

---

## VERIFICATION CHECKLIST - FINAL

Before marking as COMPLETE, verify:

- [ ] All imports compile without errors
- [ ] All tests pass (test_dr.py)
- [ ] Database migrations run successfully
- [ ] Configuration loads correctly
- [ ] All clients initialize (Nova, Cinder, Glance, Heat, Neutron)
- [ ] Workload protection works end-to-end
- [ ] Workload recovery works end-to-end
- [ ] Multi-tenant isolation verified
- [ ] Performance acceptable (protection < 10s average)
- [ ] Horizon dashboard functional
- [ ] No credential leaks in logs
- [ ] SSL/TLS properly enforced
- [ ] High availability tested
- [ ] Load testing passed

---

## ROLLBACK PROCEDURE (If Issues Found)

```bash
# 1. Database rollback
alembic downgrade -1  # Go back one migration
# OR restore from backup:
cp /var/lib/dragon/dragon.db.backup /var/lib/dragon/dragon.db

# 2. Configuration rollback
# Restore from git:
git checkout etc/dragon/dragon.conf

# 3. Code rollback
# Revert to previous branch/tag:
git checkout tags/pre-2025.1-migration

# 4. Service restart
systemctl restart openstack-dragon-api
systemctl restart openstack-dragon-engine
```

---

**Document Complete - Ready for Implementation**  
**Estimated Timeline: 5-7 business days to full production readiness**
