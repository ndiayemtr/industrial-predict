"""Email possession proof, invoked ONLY after AUTH-MVP password + code check.

SMTP acceptance alone is insufficient. The issuer must already have compared
the supplied confidential code to this locked invitation's digest in the SAME
transaction. No caller/client boolean is accepted as an assurance assertion.
"""
from sqlalchemy import func, select
from app.core.company_invitations import require
from app.local_auth import LOCAL_ISSUER


class DeliveredCodePossession:
    def __call__(self, db, credential, external, invitation):
        now = db.execute(select(func.clock_timestamp())).scalar_one()
        require(invitation.delivery_state == 'transport_accepted'
                and invitation.transport_accepted_at <= now < invitation.expires_at
                and invitation.recipient == credential.email
                and credential.user_id == external.user_id
                and external.issuer == LOCAL_ISSUER
                and external.subject == str(credential.credential_id))
