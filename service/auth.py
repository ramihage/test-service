"""LDAP authentication for the web service.

Uses ldap3 library. Authentication only — no authorization/roles.
All authenticated users have full access.
"""

import os

from ldap3 import Server, Connection, ALL


def authenticateldap(username: str, password: str) -> bool:
    """Authenticate a user against the LDAP server.

    Returns True if credentials are valid, False otherwise.
    LDAP server URL is configured via LDAP_URL environment variable.
    """
    ldap_url = os.environ.get("LDAP_URL")
    if not ldap_url:
        return False

    # Parse host from URL (e.g., ldap://ldap.example.com:389)
    host = ldap_url.replace("ldap://", "").replace("ldaps://", "")
    use_ssl = ldap_url.startswith("ldaps://")
    port = 636 if use_ssl else 389
    if ":" in host:
        host, port_str = host.split(":")
        port = int(port_str)

    server = Server(host, port=port, use_ssl=use_ssl, get_info=ALL)

    # Build DN from username — adjust format for your LDAP directory
    bind_dn = os.environ.get("LDAP_BIND_DN_TEMPLATE", "uid={user},ou=people,dc=example,dc=com")
    user_dn = bind_dn.format(user=username)

    try:
        conn = Connection(server, user=user_dn, password=password, auto_bind=True)
        conn.unbind()
        return True
    except Exception:
        return False
