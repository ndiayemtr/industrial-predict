"""No password-library import in the default Google runtime."""
LOCAL_AUTH_PATHS = frozenset(('/api/v1/auth/local/login', '/api/v1/auth/local/session', '/api/v1/auth/local/readiness'))
