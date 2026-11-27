"""SMTP simulation + real AUTH-MVP password logic in the existing SQL harness.

No socket, SMTP server, email, PostgreSQL or real mailbox verification is used.
"""
from dataclasses import replace
from copy import deepcopy
import re
import ssl
from html.parser import HTMLParser
from html import escape

import pytest

from app.company_invitation_store import _values, _domain
from app.core.company_invitations import DeliveryProposal
from app.application_session_store import SessionStoreRejected
from app.invitation_smtp import SmtpInvitationConfig, SmtpInvitationDelivery, InvitationMailUnavailable
from app.invitation_email_assurance import DeliveredCodePossession
from app.invitation_email_template import invitation_message
from core.test_invitation_identity_admission import identity_case, issue
from core.test_local_auth import case


class FakeSmtp:
    """Messages remain only in fixture memory; no network transport."""
    def __init__(self): self.messages = []; self.fail = False; self.debug = None; self.connections = 0
    def __call__(self, host, port, **kwargs):
        self.connections += 1
        assert kwargs['context'].check_hostname and kwargs['context'].verify_mode == ssl.CERT_REQUIRED
        return self
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def set_debuglevel(self, value): self.debug = value
    def login(self, username, password): pass
    def send_message(self, message, *, from_addr, to_addrs):
        if self.fail: raise RuntimeError('fixture-private-message-detail')
        self.messages.append((message, from_addr, to_addrs))
        return {}


def sender(clock, *, enabled=True, smtp=None):
    config = SmtpInvitationConfig('smtp.example.invalid', 465, 'invites@example.invalid',
        'fixture-user', 'fixture-secret', 'https://127.0.0.1:4443')
    fake = smtp or FakeSmtp()
    return SmtpInvitationDelivery(config, enabled=enabled, connector=fake, clock=clock), fake


def deliver(c):
    c.issuer.recipient_assurance = DeliveredCodePossession()
    invitation = replace(c.invitation, delivery_state='requested', delivery_requested_at=c.case.h.now,
                         transport_accepted_at=None, delivery_channel_id=None, email_verified_at=None)
    transport, fake = sender(lambda: c.case.h.now)
    receipt = transport(DeliveryProposal(invitation, c.token))
    invitation = replace(invitation, delivery_state='transport_accepted',
                         transport_accepted_at=receipt.accepted_at, delivery_channel_id=receipt.channel_id)
    c.invitation = invitation
    c.case.h.invites[invitation.id] = _values(invitation)  # Explicit simulated durable observation.
    return fake


def test_smtp_acceptance_is_not_address_verification_until_authenticated_code_control(identity_case):
    c = identity_case
    fake = deliver(c)
    assert c.case.h.invites[c.invitation.id]['email_verified_at'] is None
    message, envelope, recipients = fake.messages[0]
    assert recipients == [c.invitation.recipient] and fake.debug == 0
    body = message.get_body(preferencelist=('plain',)).get_content()
    supplied = re.search(r'Code confidentiel : ([A-Za-z0-9_-]{43})', body).group(1)
    assert bool(supplied == c.token)
    urls = re.findall(r'https://\S+', body)
    assert all(supplied not in url for url in urls)
    assert message.get('Bcc') is None and message.get('Cc') is None
    members, permissions = deepcopy(c.case.h.memberships), deepcopy(c.case.h.permissions)
    issued = issue(c, token=supplied)
    assert c.case.h.invites[c.invitation.id]['email_verified_at'] == c.case.h.now
    assert len(c.case.h.proofs) == 1 and issued.secret.startswith('ia1.')
    assert c.case.h.memberships == members and c.case.h.permissions == permissions


def test_branded_email_has_safe_html_and_complete_text_without_remote_resources(identity_case, caplog, capsys):
    c = identity_case
    fake = deliver(c)
    message = fake.messages[0][0]
    assert message.get_content_type() == 'multipart/alternative'
    plain = message.get_body(preferencelist=('plain',)).get_content()
    html = message.get_body(preferencelist=('html',)).get_content()
    assert c.token in plain and c.token in html
    assert 'Industrial Predict AI' in message['Subject']
    assert str(c.invitation.company_id) in plain and str(c.invitation.company_id) in html
    assert c.invitation.expires_at.strftime('%d/%m/%Y') in plain
    assert 'Expiration :' in plain and 'UTC' in plain and 'Ne partagez' in html
    assert 'Créer mon compte invité' in plain and 'Créer mon compte invité' in html
    class Resources(HTMLParser):
        def __init__(self): super().__init__(); self.links = []; self.tags = []
        def handle_starttag(self, tag, attrs):
            self.tags.append(tag)
            for key, value in attrs:
                assert key not in ('src', 'srcset', 'background') and not key.startswith('on')
                if key == 'href': self.links.append(value)
    resources = Resources(); resources.feed(html)
    assert len(resources.links) == 1
    assert resources.links[0] == f'https://127.0.0.1:4443/invitation#invitation={c.invitation.id}&company={c.invitation.company_id}'
    assert c.token not in resources.links[0]
    assert not set(resources.tags) & {'img', 'script', 'iframe', 'link', 'form'}
    assert 'url(' not in html.lower() and '@import' not in html.lower()
    assert not message.get('Cc') and not message.get('Bcc')
    assert fake.connections == 1 and fake.debug == 0
    captured = capsys.readouterr()
    assert c.token not in caplog.text + captured.out + captured.err


def test_email_escapes_dynamic_recipient_and_preserves_confidential_code(identity_case):
    c = identity_case
    recipient = "o'brien&team@example.invalid"
    invitation = replace(c.invitation, recipient=recipient)
    message = invitation_message(DeliveryProposal(invitation, c.token),
        sender='invites@example.invalid', application_origin='https://127.0.0.1:4443')
    plain = message.get_body(preferencelist=('plain',)).get_content()
    html = message.get_body(preferencelist=('html',)).get_content()
    assert recipient in plain and escape(recipient) in html and recipient not in html
    assert re.search(r'Code confidentiel : ([A-Za-z0-9_-]{43})', plain).group(1) == c.token
    assert html.count(c.token) == 1
    assert invitation.expires_at == c.invitation.expires_at


@pytest.mark.parametrize('fault', ['wrong_code', 'wrong_password', 'other_identity', 'other_company', 'expired', 'revoked', 'not_delivered'])
def test_email_code_refusals_never_mark_the_address(identity_case, fault):
    c = identity_case
    deliver(c)
    changes = {}
    if fault == 'wrong_code': changes['token'] = 'B' * 43
    if fault == 'wrong_password': changes['password'] = 'wrong-password'
    if fault == 'other_identity': changes.update(email='pilot2@example.invalid', password=c.case.passwords[18])
    if fault == 'other_company': changes['company_id'] = 102
    if fault == 'expired': c.case.h.invites[c.invitation.id]['expires_at'] = c.case.h.now
    if fault == 'revoked': c.case.h.invites[c.invitation.id]['state'] = 'revoked'
    if fault == 'not_delivered':
        row = c.case.h.invites[c.invitation.id]
        row.update(delivery_state='requested', transport_accepted_at=None, delivery_channel_id=None)
    with pytest.raises(SessionStoreRejected): issue(c, **changes)
    assert c.case.h.invites[c.invitation.id]['email_verified_at'] is None and not c.case.h.proofs


def test_code_is_claimed_once_and_repeated_checks_use_existing_limits(identity_case):
    from app.local_auth import LoginLimited
    c = identity_case
    deliver(c)
    issue(c)
    for _ in range(4):
        with pytest.raises(SessionStoreRejected): issue(c)
    with pytest.raises(LoginLimited): issue(c)
    assert len(c.case.h.proofs) == 1


def test_transport_failure_is_constant_and_never_logged(identity_case, caplog, capsys):
    c = identity_case
    fake = FakeSmtp(); fake.fail = True
    transport, _ = sender(lambda: c.case.h.now, smtp=fake)
    with pytest.raises(InvitationMailUnavailable) as caught: transport(DeliveryProposal(c.invitation, c.token))
    assert str(caught.value) == 'INVITATION_MAIL_UNAVAILABLE' and caught.value.__context__ is None
    captured = capsys.readouterr()
    assert not captured.out and not captured.err and not caplog.records


def test_disabled_or_unverified_tls_transport_never_connects(identity_case):
    c = identity_case
    transport, fake = sender(lambda: c.case.h.now, enabled=False)
    with pytest.raises(InvitationMailUnavailable): transport(DeliveryProposal(c.invitation, c.token))
    assert not fake.messages
    assert fake.connections == 0
    transport.enabled = True
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False; context.verify_mode = ssl.CERT_NONE
    transport.context = context
    with pytest.raises(InvitationMailUnavailable): transport.qualify()
    assert fake.connections == 0 and not fake.messages


def test_sender_header_injection_and_wrong_code_are_refused_before_smtp(identity_case):
    c = identity_case
    transport, fake = sender(lambda: c.case.h.now)
    transport.config = replace(transport.config, sender='invites@example.invalid\r\nBcc: other@example.invalid')
    with pytest.raises(InvitationMailUnavailable): transport.qualify()
    assert fake.connections == 0
    transport, fake = sender(lambda: c.case.h.now)
    with pytest.raises(InvitationMailUnavailable): transport(DeliveryProposal(c.invitation, 'B' * 43))
    assert fake.connections == 0 and not fake.messages
