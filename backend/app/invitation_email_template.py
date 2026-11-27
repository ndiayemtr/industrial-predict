"""Invitation presentation only: local HTML/text, no transport or persistence."""
from datetime import timezone
from email.message import EmailMessage
from html import escape


def invitation_message(proposal, *, sender, application_origin):
    invitation = proposal.invitation
    # The domain contract supplies a company identifier, not a company name.
    # Do not add a lookup or infer a name from a recipient's email domain.
    company = f'Entreprise nº {invitation.company_id}'
    expires = invitation.expires_at.astimezone(timezone.utc).strftime('%d/%m/%Y à %H:%M UTC')
    url = (f'{application_origin}/invitation#invitation={invitation.id}'
           f'&company={invitation.company_id}')
    message = EmailMessage()
    message['From'], message['To'] = sender, invitation.recipient
    message['Subject'] = 'Votre invitation professionnelle — Industrial Predict AI'
    message.set_content(
        f'Vous êtes invité à rejoindre {company} sur Industrial Predict AI.\n\n'
        f'Adresse professionnelle : {invitation.recipient}\n'
        f'Entreprise : {invitation.company_id}\nInvitation : {invitation.id}\n'
        f'Application : {url}\n\n'
        f'Code confidentiel : {proposal.token}\n'
        f'Expiration : {expires}\n\n'
        'Ouvrez le lien dans votre application habituelle. Si vous n’avez pas encore de compte, '
        'choisissez « Créer mon compte invité ». Identifiez-vous ensuite et saisissez le code pour accepter.\n'
        'Le lien seul ne prouve pas votre identité. Ne partagez pas ce code.\n'
        'Aucun accès métier n’est accordé avant acceptation ; aucune permission métier n’est attribuée automatiquement.\n'
        'Si vous n’attendiez pas cette invitation, ignorez ce message.\n')
    recipient_html, company_html = escape(invitation.recipient), escape(company)
    url_html, code_html, expires_html = escape(url, quote=True), escape(proposal.token), escape(expires)
    message.add_alternative(f'''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Invitation Industrial Predict AI</title></head>
<body style="margin:0;padding:0;background-color:#f4f6fa;color:#17253b;font-family:'Segoe UI',Arial,sans-serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;background-color:#ffffff;border:1px solid #e1e7ef;border-radius:8px;">
<tr><td bgcolor="#14243d" style="padding:24px;color:#ffffff;font-size:20px;font-weight:600;">Industrial Predict <span style="color:#bac7dc;">AI</span></td></tr>
<tr><td style="padding:24px;">
<h1 style="margin:0 0 16px;font-size:24px;line-height:32px;">Votre invitation professionnelle</h1>
<p style="margin:0 0 16px;line-height:24px;">Vous êtes invité à rejoindre <strong>{company_html}</strong>.</p>
<p style="margin:0 0 24px;color:#56657b;line-height:24px;overflow-wrap:anywhere;">Cette invitation est destinée à {recipient_html}.</p>
<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td bgcolor="#2563eb" style="border-radius:8px;padding:12px 20px;">
<a href="{url_html}" style="color:#ffffff;text-decoration:none;font-weight:600;line-height:24px;">Ouvrir mon invitation</a></td></tr></table>
<p style="margin:24px 0 8px;line-height:24px;font-weight:600;">Votre code confidentiel</p>
<p style="margin:0;padding:16px;background-color:#f4f6fa;border:1px solid #e1e7ef;border-radius:8px;font-family:Consolas,'Courier New',monospace;font-size:15px;line-height:24px;word-break:break-all;overflow-wrap:anywhere;">{code_html}</p>
<p style="margin:8px 0 24px;color:#56657b;font-size:14px;line-height:22px;">À utiliser avant le {expires_html}. Ne partagez jamais ce code.</p>
<p style="margin:0 0 16px;line-height:24px;">Pas encore de compte ? Choisissez « Créer mon compte invité » dans l’application. Identifiez-vous ensuite et saisissez le code pour confirmer votre invitation.</p>
<p style="margin:0;color:#56657b;font-size:14px;line-height:22px;">Le lien seul ne prouve pas votre identité. Aucun accès métier n’est accordé avant acceptation et aucune permission métier n’est attribuée automatiquement.</p>
</td></tr><tr><td style="padding:16px 24px;border-top:1px solid #e1e7ef;color:#56657b;font-size:12px;line-height:20px;">Industrial Predict AI · Espace professionnel<br>Si vous n’attendiez pas cette invitation, ignorez ce message.</td></tr>
</table></td></tr></table></body></html>''', subtype='html')
    return message
