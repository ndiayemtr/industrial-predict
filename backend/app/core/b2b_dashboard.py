"""Dashboard read scope, using stored permissions and existing reader ceiling."""
from app.core.authorization import Permission

DASHBOARD_PATH = '/api/v1/professional/dashboard'
DASHBOARD_PERMISSIONS = (Permission.COMPANIES_READ, Permission.ASSETS_READ, Permission.MEASUREMENTS_READ)
