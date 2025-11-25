"""Compatibility helpers: create keystoneauth1 Session or openstacksdk Connection.

This module provides small helpers used by the engine client factory to
prefer modern session-based client creation while falling back to the
legacy behaviour when the newer libraries are not available.
"""
try:
    from keystoneauth1 import session as ks_session
    from keystoneauth1.identity import v3 as identity_v3
    from keystoneauth1.identity import v2 as identity_v2
except Exception:
    ks_session = None
    identity_v3 = None
    identity_v2 = None

try:
    from openstack import connection as os_connection
except Exception:
    os_connection = None


def get_keystone_session(context):
    """Return a keystoneauth1.session.Session or None.

    The `context` object is expected to provide at least these attributes:
    - `auth_url`
    - `username`
    - `password` (optional)
    - `tenant` / `project_name` (optional)
    - `auth_token` (optional)
    """
    if ks_session is None:
        return None

    try:
        auth_url = getattr(context, 'auth_url', None)
        username = getattr(context, 'username', None)
        password = getattr(context, 'password', None)
        project_name = getattr(context, 'tenant', None) or getattr(context, 'project_name', None)
        user_domain_id = getattr(context, 'user_domain_id', None)
        project_domain_id = getattr(context, 'project_domain_id', None)
        token = getattr(context, 'auth_token', None)

        if token and auth_url:
            if identity_v3:
                try:
                    auth = identity_v3.Token(auth_url=auth_url, token=token)
                    return ks_session.Session(auth=auth)
                except Exception:
                    pass
            if identity_v2:
                try:
                    auth = identity_v2.Token(auth_url=auth_url, token=token)
                    return ks_session.Session(auth=auth)
                except Exception:
                    pass

        if username and password and auth_url:
            try_v3 = False
            if '/v3' in auth_url or user_domain_id or project_domain_id:
                try_v3 = True

            if try_v3 and identity_v3:
                auth = identity_v3.Password(auth_url=auth_url,
                                             username=username,
                                             password=password,
                                             project_name=project_name,
                                             user_domain_id=user_domain_id,
                                             project_domain_id=project_domain_id)
                return ks_session.Session(auth=auth)

            if identity_v2:
                auth = identity_v2.Password(auth_url=auth_url,
                                             username=username,
                                             password=password,
                                             tenant_name=project_name)
                return ks_session.Session(auth=auth)
    except Exception:
        return None

    return None


def get_openstack_connection(context, **conn_kwargs):
    """Return an `openstack.connection.Connection` when possible.

    Uses a keystoneauth1 session when available. Returns None if
    openstacksdk is not installed or session creation failed.
    """
    if os_connection is None:
        return None

    sess = get_keystone_session(context)
    try:
        if sess is not None:
            return os_connection.Connection(session=sess, **conn_kwargs)

        auth_url = getattr(context, 'auth_url', None)
        username = getattr(context, 'username', None)
        password = getattr(context, 'password', None)
        project_name = getattr(context, 'tenant', None) or getattr(context, 'project_name', None)
        user_domain_id = getattr(context, 'user_domain_id', 'default')
        project_domain_id = getattr(context, 'project_domain_id', 'default')

        return os_connection.Connection(auth_url=auth_url,
                                        project_name=project_name,
                                        username=username,
                                        password=password,
                                        user_domain_id=user_domain_id,
                                        project_domain_id=project_domain_id,
                                        **conn_kwargs)
    except Exception:
        return None
