"""Server-selected local authentication purpose; ordinary login stays unchanged."""
from sqlalchemy import select,text
from app.local_auth import LocalPasswordLogin
from app.models.platform_admin import PlatformAdministrator,PlatformSession
from app.application_session_store import SessionStoreRejected
from app.core.platform_policy import CAPABILITIES

class PlatformPasswordLogin(LocalPasswordLogin):
    def login(self,*,email,password,peer):
        def check(db,user_id):
            # SECURITY DEFINER helper retains identical row locks with SELECT-only runtime privileges.
            db.execute(text('SELECT public.admin01_lock_authority(:user)'),{'user':user_id})
            principal=db.scalar(select(PlatformAdministrator).where(PlatformAdministrator.user_id==user_id))
            if principal is None or principal.state!='active' or 'directory:read' not in principal.capabilities or not set(principal.capabilities)<=CAPABILITIES:raise SessionStoreRejected()
        def prepare(db,record):
            db.add(PlatformSession(secret_digest=record.reference.digest,user_id=record.identity.user_id));db.flush()
        return self._login(email=email,password=password,peer=peer,require_company_access=False,admission_check=check,prepare=prepare)
