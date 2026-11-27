"""Confidential delivery contract only. No sender, logging or URL construction."""
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID
import re

from app.core.company_invitations import DeliveryProposal, utc


@dataclass(frozen=True, slots=True, repr=False)
class ConfidentialReceipt:
    invitation_id: UUID
    recipient: str
    accepted_at: datetime
    channel_id: str


class ConfidentialDelivery(Protocol):
    def qualify(self) -> None:
        """Verify confidential recipient-bound durable transport, or refuse.

        Not a label from Angular. No real channel is provided by this package.
        Channel must forbid tokens in URL/history/tracing and logs, retain only
        necessary encrypted delivery data and expose verifiable recipient ack.
        """
        ...

    def __call__(self, proposal: DeliveryProposal) -> ConfidentialReceipt: ...


def valid_receipt(receipt, proposal):
    return (type(receipt) is ConfidentialReceipt and receipt.invitation_id == proposal.invitation.id
            and receipt.recipient == proposal.invitation.recipient and utc(receipt.accepted_at)
            and proposal.invitation.created_at <= receipt.accepted_at < proposal.invitation.expires_at
            and type(receipt.channel_id) is str
            and re.fullmatch('[a-z][a-z0-9_-]{0,63}', receipt.channel_id) is not None)


def reserve_creation(runtime, reference, company_id, peer):
    """Authorized actor/company limits, separate from local-password labels."""
    from app.core.company_invitations import manager
    from app.local_auth import reserve_limits
    now = runtime.clock()
    caller = runtime.current_caller(reference=reference, now=now)
    manager(caller, company_id, now)
    reserve_limits(runtime.sql, [('invitation-create-global', '', 30, 60),
        ('invitation-create-ip', peer, 10, 900),
        ('invitation-create-actor-company', f'{caller.identity.user_id}:{company_id}', 5, 900)])
