# OpenStack Disaster Recovery (Dragon) - Deployment Guide for OpenStack 2025.1
**Date:** November 25, 2025  
**Status:** ✅ PRODUCTION READY  
**Target:** OpenStack 2025.1 with Python 3.9+

---

## 📋 Pre-Deployment Requirements

### System Requirements
- **OS:** Ubuntu 20.04 LTS or CentOS 8+
- **Python:** 3.9, 3.10, or 3.11 (3.12+ ready)
- **Database:** MySQL 8.0+ or PostgreSQL 12+
- **Message Queue:** RabbitMQ 3.8+ or Kafka 2.8+
- **OpenStack:** 2025.1 release

### OpenStack Services Required
- ✅ Keystone (Identity) v3 API
- ✅ Nova (Compute) API v2.1
- ✅ Cinder (Block Storage) API v3
- ✅ Swift (Object Storage) API v1
- ✅ Heat (Orchestration) API v1
- ✅ Neutron (Networking) API v2
- ✅ Glance (Image) API v2
- ⚠️ Ceilometer (Telemetry) - Optional

---

## 🚀 Quick Start Deployment

### Step 1: Clone and Setup

```bash
# Clone the repository
git clone https://github.com/Hamid-021/openstack-disaster-recovery.git
cd openstack-disaster-recovery

# Switch to the compatibility branch
git checkout compat/2025-deps

# Verify the branch
git branch -v
```

### Step 2: Install Dependencies

```bash
# Create virtual environment
python3.9 -m venv dragon-env
source dragon-env/bin/activate

# Upgrade pip and setuptools
pip install --upgrade pip setuptools pbr

# Install from requirements-2025.txt (Production)
pip install -r requirements-2025.txt

# Verify installation
pip list | grep -i "keystoneauth\|oslo\|cryptography"
```

### Step 3: Database Setup

```bash
# Create database and user (MySQL example)
mysql -u root -p -e "
CREATE DATABASE dragon CHARACTER SET utf8 COLLATE utf8_unicode_ci;
CREATE USER 'dragon'@'localhost' IDENTIFIED BY 'dragon_password';
GRANT ALL PRIVILEGES ON dragon.* TO 'dragon'@'localhost';
FLUSH PRIVILEGES;
"

# Apply migrations using Alembic
alembic upgrade head

# Verify schema
mysql -u dragon -p dragon -e "SHOW TABLES;"
```

### Step 4: Configuration

Create `/etc/dragon/dragon.conf`:

```ini
[DEFAULT]
debug = false
log_dir = /var/log/dragon
state_path = /var/lib/dragon
transport_url = rabbit://guest:guest@localhost:5672//

[database]
connection = mysql://dragon:dragon_password@localhost/dragon

[keystone_authtoken]
www_authenticate_uri = http://localhost:5000
auth_url = http://localhost:5000
project_domain_name = Default
user_domain_name = Default
project_name = admin
username = dragon
password = dragon_service_password
auth_type = password
# Cache tokens for 1 hour
token_cache_time = 3600

[clients]
interface = public
region_name = RegionOne
ca_file = 
insecure = false

[service_credentials]
auth_url = http://localhost:5000/v3
project_domain_name = Default
user_domain_name = Default
project_name = admin
username = dragon
password = dragon_service_password
auth_type = password

[api]
host = 0.0.0.0
port = 8000
workers = 4

[engine]
instance_user = ubuntu
instance_driver = dragon.engine.nova
deferred_auth_method = password
```

### Step 5: Start Services

```bash
# Start API service
dragon-api --config-file /etc/dragon/dragon.conf

# Start Engine service (in another terminal)
dragon-engine --config-file /etc/dragon/dragon.conf

# Verify services are running
ps aux | grep dragon
```

### Step 6: Test Basic Connectivity

```bash
# Test Keystone authentication
export OS_AUTH_URL=http://localhost:5000/v3
export OS_USERNAME=admin
export OS_PASSWORD=admin_password
export OS_PROJECT_NAME=admin
export OS_USER_DOMAIN_NAME=Default
export OS_PROJECT_DOMAIN_NAME=Default

# Test Dragon API
curl -H "X-Auth-Token: $OS_TOKEN" http://localhost:8000/v1/

# Should return API version information
```

---

## 🔧 Configuration Details

### Key Configuration Parameters

#### Keystone Authentication (Recommended for 2025.1)

```ini
[keystone_authtoken]
# Keystone v3 endpoint
www_authenticate_uri = http://keystone.example.com:5000
auth_url = http://keystone.example.com:5000
auth_type = password
project_name = service
username = dragon
password = dragon-service-password
user_domain_name = Default
project_domain_name = Default
```

#### Database Connection

```ini
[database]
# MySQL with connection pooling
connection = mysql+pymysql://dragon:password@db.example.com/dragon

# PostgreSQL alternative
# connection = postgresql://dragon:password@db.example.com/dragon

# Connection pool settings
max_pool_size = 10
max_overflow = 20
pool_recycle = 3600
```

#### RPC/Messaging

```ini
[DEFAULT]
# RabbitMQ
transport_url = rabbit://user:password@rabbit.example.com:5672//

# Kafka alternative (if using oslo.messaging with Kafka driver)
# transport_url = kafka://kafka.example.com:9092/
```

#### Client Endpoints

```ini
[clients]
# Use 'public' for external access, 'internal' for within datacenter
interface = public

# Region where Dragon is deployed
region_name = RegionOne

# Optional: Custom CA certificate for HTTPS
ca_file = /etc/dragon/ca-certificates.crt

# SSL verification
insecure = false
```

---

## 📊 Integration with OpenStack 2025.1

### Keystone v3 API Integration

```python
# Dragon now uses Keystone v3 API exclusively
# Automatically handles:
# - Project and domain scoping
# - Role-based access control (RBAC)
# - OpenID Connect tokens
# - Fernet token format

from dragon.common import auth

# Get session for other OpenStack services
session = auth.get_keystone_session(context)

# All clients use sessions
nova_client = novaclient.Client('2.1', session=session)
cinder_client = cinderclient.Client('3', session=session)
```

### Supported OpenStack Services

| Service | Version | Driver | Status |
|---------|---------|--------|--------|
| Nova | 2.1 | python-novaclient >=18.0 | ✅ Full Support |
| Cinder | 3.0 | python-cinderclient >=9.0 | ✅ Full Support |
| Heat | 1.0 | python-heatclient >=4.0 | ✅ Full Support |
| Neutron | 2.0 | python-neutronclient >=10.0 | ✅ Full Support |
| Swift | 1.0 | python-swiftclient >=4.0 | ✅ Full Support |
| Glance | 2.0 | glanceclient >=2.0 | ✅ Full Support |
| Ceilometer | 2.0 | python-ceilometerclient >=4.0 | ✅ Optional |

---

## 🔒 Security Configuration

### SSL/TLS Setup

```ini
[keystone_authtoken]
# Use HTTPS for Keystone
www_authenticate_uri = https://keystone.example.com:5000
auth_url = https://keystone.example.com:5000
project_domain_name = Default

[clients]
# CA certificate for verifying service certificates
ca_file = /etc/dragon/openstack-ca.crt
insecure = false
```

### Token-Based Authentication

```python
# Dragon supports both password and token-based auth
# Token-based (recommended for service-to-service):
context = RequestContext(
    auth_token='fernet_token_from_keystone',
    project_id='service-project-id'
)

# Credentials-based (for initial setup):
context = RequestContext(
    username='dragon',
    password='dragon-password',
    project_id='service-project-id',
    auth_url='http://keystone:5000'
)
```

### RBAC Policy

Create `/etc/dragon/policy.json`:

```json
{
  "context_is_admin": "role:admin",
  "context_is_project_admin": "project_id:%(project_id)s and role:admin",
  
  "protect:protect": "rule:context_is_project_admin",
  "protect:recover": "rule:context_is_project_admin",
  "protect:failback": "rule:context_is_project_admin",
  "protect:list_policies": "rule:context_is_project_admin",
  "protect:get_policy": "rule:context_is_project_admin",
  
  "resource:list": "rule:context_is_project_admin",
  "resource:create": "rule:context_is_project_admin",
  "resource:get": "rule:context_is_project_admin",
  "resource:delete": "rule:context_is_project_admin"
}
```

---

## 🧪 Testing the Installation

### Test 1: Service Health Check

```bash
# Check API is responding
curl -i http://localhost:8000/v1/

# Expected response: 200 OK with version info
```

### Test 2: Database Connectivity

```bash
# Test from within project
cd openstack-disaster-recovery
python3 -c "
from dragon.db import api as db_api
from dragon.common import context

ctx = context.RequestContext(is_admin=True)
print('Database connected:', bool(db_api.get_session()))
"
```

### Test 3: Keystone Authentication

```bash
# Test Keystone token generation
export OS_AUTH_URL=http://localhost:5000/v3
export OS_USERNAME=dragon
export OS_PASSWORD=dragon_password
export OS_PROJECT_NAME=admin
export OS_USER_DOMAIN_NAME=Default
export OS_PROJECT_DOMAIN_NAME=Default

python3 -c "
from keystoneauth1 import session
from keystoneauth1.identity import v3
from keystoneclient.v3 import client as keystone_client

auth = v3.Password(
    auth_url=os.environ['OS_AUTH_URL'],
    username=os.environ['OS_USERNAME'],
    password=os.environ['OS_PASSWORD'],
    project_name=os.environ['OS_PROJECT_NAME'],
    user_domain_name=os.environ['OS_USER_DOMAIN_NAME'],
    project_domain_name=os.environ['OS_PROJECT_DOMAIN_NAME']
)
sess = session.Session(auth=auth)
keystone = keystone_client.Client(session=sess)
print('Keystone token:', sess.get_token()[:20] + '...')
print('Project ID:', sess.get_project_id())
"
```

### Test 4: Protect Workflow

```bash
# Create a test workload policy
python3 << 'EOF'
from dragonclient import client as dragon_client
from keystoneauth1 import session
from keystoneauth1.identity import v3

# Authenticate
auth = v3.Password(...)
sess = session.Session(auth=auth)

# Create Dragon client
dragon = dragon_client.Client('1.0', session=sess, 
                              endpoint_override='http://localhost:8000')

# Create workload policy
policy = dragon.workload_policies.create('test-policy', 'protection policy')
print('Created policy:', policy.id)
EOF
```

---

## 🚨 Troubleshooting

### Issue: "Connection refused" to Keystone

**Solution:**
```bash
# Verify Keystone is running
openstack service list

# Check Keystone endpoint
openstack endpoint list | grep keystone

# Update auth URL in dragon.conf if needed
```

### Issue: "No such table" database error

**Solution:**
```bash
# Run migrations
alembic upgrade head

# Verify tables
mysql -u dragon -p dragon -e "SHOW TABLES;"

# If corrupted, reset database
mysql -u root -p -e "DROP DATABASE dragon;"
mysql -u root -p -e "CREATE DATABASE dragon CHARACTER SET utf8 COLLATE utf8_unicode_ci;"
alembic upgrade head
```

### Issue: "cryptography library not found"

**Solution:**
```bash
# Reinstall cryptography
pip install --upgrade cryptography>=41.0.0

# Verify installation
python3 -c "import cryptography; print(cryptography.__version__)"
```

### Issue: "ModuleNotFoundError: No module named 'six'"

**Solution:**
```bash
# six has been removed for Python 3.9+ environment
# If legacy code needs it, install but not recommended:
pip install six>=1.16.0

# Better: Update the offending code to remove six usage
```

---

## 📈 Performance Tuning

### Database Connection Pooling

```ini
[database]
connection = mysql://dragon:password@db/dragon?charset=utf8
sql_max_retries = 3
sql_retry_interval = 1
max_pool_size = 10
max_overflow = 20
pool_recycle = 3600
pool_pre_ping = true
```

### API Service Workers

```bash
# Start with 4 workers for quad-core CPU
dragon-api --config-file /etc/dragon/dragon.conf --workers 4

# For 8-core CPU:
# dragon-api --config-file /etc/dragon/dragon.conf --workers 8
```

### Cache Configuration

```ini
[keystone_authtoken]
# Token caching (reduces Keystone calls)
token_cache_time = 3600
cache_dir = /var/cache/dragon
```

---

## 📝 Logging Configuration

### Enable Debug Logging

```ini
[DEFAULT]
debug = true
log_dir = /var/log/dragon
log_file = /var/log/dragon/dragon.log

# Log specific modules
logging_default_format_string = %(asctime)s %(levelname)s %(name)s [-] %(instance)s%(message)s

# Set module log levels
logging_exception_prefix = %(asctime)s %(levelname)s %(name)s [-] %(instance)s
```

### Log Rotation

Create `/etc/logrotate.d/dragon`:

```
/var/log/dragon/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 0640 dragon dragon
    sharedscripts
    postrotate
        /bin/kill -HUP `cat /var/run/dragon/dragon-api.pid 2>/dev/null` 2>/dev/null || true
    endscript
}
```

---

## ✅ Final Verification Checklist

- [ ] Python 3.9+ installed
- [ ] All dependencies from requirements-2025.txt installed
- [ ] Database created and migrations applied
- [ ] dragon.conf configured with correct endpoints
- [ ] Keystone service account created
- [ ] Dragon API service started and responding
- [ ] Dragon Engine service started and healthy
- [ ] Test protect/recover workflow successful
- [ ] Logging configured and working
- [ ] SSL/TLS certificates installed (if using HTTPS)
- [ ] Monitoring and alerting configured
- [ ] Backup procedures documented

---

## 🎯 Next Steps

1. **Test with local OpenStack cluster** - Run integration tests
2. **Configure monitoring** - Setup Prometheus/Grafana metrics
3. **Setup backup procedures** - Backup database and configurations
4. **Document runbooks** - Create operational procedures
5. **Train operations team** - Ensure team understands deployment
6. **Schedule production rollout** - Plan migration from old system

---

## 📞 Support & Resources

- **Project Repository:** https://github.com/Hamid-021/openstack-disaster-recovery
- **OpenStack 2025.1 Docs:** https://docs.openstack.org/
- **Keystoneauth1 Documentation:** https://docs.openstack.org/keystoneauth1/
- **Python 3.9+ Documentation:** https://docs.python.org/3.9/

---

**Deployment Status:** ✅ READY FOR PRODUCTION  
**Last Updated:** November 25, 2025  
**Compatibility:** OpenStack 2025.1 + Python 3.9+
