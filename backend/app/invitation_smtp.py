"""Provider-neutral SMTP/TLS delivery, disabled by default. No implicit config.

No queue, Docker service, network probe or message is created on import/qualify.
SMTP acceptance is NOT mailbox receipt or address verification.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
import smtplib
import ssl
import hmac

from app.core.company_invitations import DeliveryProposal, InvitationState, email, require, token_digest
from app.invitation_delivery import ConfidentialReceipt
from app.core.b2b_browser import https_origin
from app.invitation_email_template import invitation_message


class InvitationMailUnavailable(RuntimeError):
    def __init__(self):
        super().__init__('INVITATION_MAIL_UNAVAILABLE')


@dataclass(frozen=True, slots=True, repr=False)
class SmtpInvitationConfig:
    host: str
    port: int
    sender: str
    username: str
    password: str
    application_origin: str
    # Values supplied by an approved private configuration, never persisted here.


class SmtpInvitationDelivery:
    def __init__(self, config, *, enabled=False, context=None, connector=None, clock=lambda: datetime.now(timezone.utc)):
        self.config, self.enabled = config, enabled
        self.context = context if context is not None else ssl.create_default_context()
        self.connector = connector
        self.clock = clock

    def qualify(self):
        if self.enabled is not True:
            raise InvitationMailUnavailable()
        self.validate_config()

    def validate_config(self):
        """Offline validation, including when disabled; never connects."""
        try:
            c = self.config
            if (type(c) is not SmtpInvitationConfig
                    or type(c.host) is not str or not c.host or any(ord(x) <= 32 for x in c.host)
                    or type(c.port) is not int or c.port not in (465, 587)
                    or email(c.sender) != c.sender or not c.username or not c.password
                    or type(c.username) is not str or type(c.password) is not str
                    or len(c.username) > 254 or len(c.password) > 4096
                    or self.context.verify_mode != ssl.CERT_REQUIRED or not self.context.check_hostname):
                raise ValueError()
            if c.host.lower() == 'smtp.gmail.com' and (c.sender != c.username or email(c.username) != c.username):
                raise ValueError()
            if https_origin(c.application_origin) != c.application_origin:
                raise ValueError()
            return
        except Exception:
            pass
        raise InvitationMailUnavailable()

    def __call__(self, proposal):
        self.qualify()
        failed = False
        try:
            require(type(proposal) is DeliveryProposal and email(proposal.invitation.recipient) == proposal.invitation.recipient)
            require(proposal.invitation.state is InvitationState.PENDING
                    and hmac.compare_digest(token_digest(proposal.token), proposal.invitation.secret_digest))
            now = self.clock()
            require(proposal.invitation.created_at <= now < proposal.invitation.expires_at)
            message = invitation_message(proposal, sender=self.config.sender,
                                         application_origin=self.config.application_origin)
            self._send(message, proposal.invitation.recipient)
            return ConfidentialReceipt(proposal.invitation.id, proposal.invitation.recipient, self.clock(), 'smtp-tls')
        except Exception:
            failed = True
        if failed:
            # No driver exception chain containing recipient/auth/message data.
            raise InvitationMailUnavailable() from None

    def _send(self, message, recipient):
        """One attempt shared by invitations and the explicitly approved diagnostic."""
        self.qualify()
        if self.config.port == 465:
            connector = self.connector or smtplib.SMTP_SSL
            client = connector(self.config.host, 465, timeout=10, context=self.context)
        else:
            connector = self.connector or smtplib.SMTP
            client = connector(self.config.host, 587, timeout=10)
        with client:
            client.set_debuglevel(0)
            if self.config.port == 587:
                if client.ehlo()[0] != 250 or not client.has_extn('starttls'):
                    raise InvitationMailUnavailable()
                if client.starttls(context=self.context)[0] != 220 or client.ehlo()[0] != 250:
                    raise InvitationMailUnavailable()
            # No authentication before successful TLS; no plaintext fallback.
            client.login(self.config.username, self.config.password)
            if client.send_message(message, from_addr=self.config.sender, to_addrs=[recipient]):
                raise InvitationMailUnavailable()

    def send_diagnostic(self, recipient):
        """Technical message only; the administrative CLI owns explicit confirmation."""
        try:
            self.qualify()
            require(email(recipient) == recipient)
            message = EmailMessage()
            message['From'], message['To'] = self.config.sender, recipient
            message['Subject'] = 'Industrial Predict AI DEV — test SMTP'
            message.set_content('Message technique unique de qualification SMTP DEV.\n'
                                'Aucune invitation et aucun accès métier ne sont créés.\n')
            self._send(message, recipient)
            return {'transport_accepted': True, 'receipt_verified': False}
        except Exception:
            pass
        raise InvitationMailUnavailable() from None
