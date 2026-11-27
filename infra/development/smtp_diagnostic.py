"""Offline check by default; one technical send only after explicit TTY approval."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'backend'))
from app.smtp_private import load_smtp_config
from app.invitation_smtp import SmtpInvitationDelivery
from app.core.company_invitations import email


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--send-one', action='store_true')
    args = parser.parse_args()
    try:
        recipient = None
        if args.send_one:
            if not sys.stdin.isatty() or not sys.stdout.isatty():
                raise ValueError()
            recipient = input('Boite destinataire controlee (un seul message) : ')
            if email(recipient) != recipient:
                raise ValueError()
            if input('Apres autorisation humaine, saisir SEND-ONE-SMTP-TEST pour confirmer : ') != 'SEND-ONE-SMTP-TEST':
                raise ValueError()
        config = load_smtp_config()
        delivery = SmtpInvitationDelivery(config, enabled=args.send_one)
        delivery.validate_config()
        if args.send_one:
            delivery.send_diagnostic(recipient)
            print('SMTP_TRANSPORT_ACCEPTED; RECEPTION_NON_VERIFIEE')
        else:
            print('SMTP_CONFIG_VALID; TRANSPORT_DISABLED; NO_NETWORK_CHECK')
        return 0
    except Exception:
        print('SMTP_OPERATION_REFUSED_OR_UNCONFIRMED; NO_AUTOMATIC_RETRY')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
