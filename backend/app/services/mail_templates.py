"""Responsive transactional email templates with plain-text fallbacks."""
from email.message import EmailMessage
from html import escape


def _shell(title: str, intro: str, body: str) -> str:
    return f"""<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="margin:0;background:#f3f5f9;padding:28px 12px;font-family:Arial,Helvetica,sans-serif;color:#172033">
<table role="presentation" style="max-width:560px;width:100%;margin:auto;background:#fff;border-radius:18px;overflow:hidden;border:1px solid #e6eaf0" cellpadding="0" cellspacing="0">
<tr><td style="background:#101b30;color:#fff;padding:28px 32px"><strong style="font-size:22px">AutoStack Library</strong><div style="color:#aebed7;margin-top:6px">Secure Library Management</div></td></tr>
<tr><td style="padding:32px"><h1 style="font-size:25px;margin:0 0 14px">{escape(title)}</h1><p style="font-size:15px;line-height:1.7">{escape(intro)}</p>{body}</td></tr>
<tr><td style="padding:22px 32px;background:#f8fafc;color:#64748b;font-size:12px">AutoStack Library · This is an automated message. Do not reply with passwords or verification codes.</td></tr>
</table></body></html>"""


def verification_mail(to: str, sender: str, name: str, code: str) -> EmailMessage:
    """Dark verification email inspired by the approved Smart Library preview.

    Gmail's built-in "Code requested" / "Copy code" card is rendered by Gmail,
    not by the email HTML. The six digits remain individually visible in the email.
    """
    display_name = escape(name)
    mail = EmailMessage()
    mail["To"] = to
    mail["From"] = sender
    mail["Subject"] = "Your temporary Smart Library verification code"
    mail.set_content(
        f"Hello {name},\n\nYour Smart Library verification code is {code}. "
        "It expires in 10 minutes. Never share this code.\n\nSmart Library"
    )

    digits = "".join(
        '<td style="padding:0 3px 0 0;vertical-align:top">'
        '<span style="display:block;background:#29292e;border-radius:7px;'
        'min-width:35px;padding:9px 2px;color:#ffffff;'
        'font-size:30px;line-height:38px;font-weight:600;text-align:center">'
        f'{escape(digit)}</span></td>'
        for digit in code
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark light"><meta name="supported-color-schemes" content="dark light"></head>
<body style="margin:0;padding:0;background:#171719;color:#ffffff;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="background:#171719">
<tr><td align="center" style="padding:32px 14px">
<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width:560px;background:#111113;border-radius:18px">
<tr><td style="padding:35px 32px 22px">
<table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td style="background:#ffffff;border-radius:9px;padding:10px 15px">
<span style="font-size:19px;font-weight:800;letter-spacing:.3px;color:#171719">SMART LIBRARY</span>
</td></tr></table>
<h1 style="font-size:35px;line-height:1.15;letter-spacing:-.6px;color:#ffffff;margin:42px 0 20px;font-weight:700">
Smart Library<br>Verification Code</h1>
<p style="font-size:16px;line-height:1.7;color:#e3e3e7;margin:0 0 23px">
Hello {display_name}, use the code below to complete your email verification for your Smart Library account registration.</p>
<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="background:#333338;border-radius:16px">
<tr><td style="padding:23px 19px">
<p style="font-size:15px;font-weight:600;color:#d4d4da;margin:0 0 16px">Code requested</p>
<table role="presentation" cellpadding="0" cellspacing="0"><tr>{digits}</tr></table>
<p style="font-size:13px;color:#d4d4da;line-height:1.5;margin:17px 0 0">Expires in 10 minutes</p>
</td></tr></table>
<p style="font-size:14px;line-height:1.7;color:#b4b4bd;margin:25px 0 0">
If you didn't request this code, you can safely ignore this email. Never share your verification code.</p>
</td></tr>
<tr><td style="border-top:1px solid #303034;padding:20px 32px 26px;font-size:12px;line-height:1.6;color:#9696a0">
Smart Library &middot; Automated account verification email</td></tr>
</table></td></tr></table></body></html>"""
    mail.add_alternative(html, subtype="html")
    return mail


def reminder_html(name: str, book: str, due: str, when: str, fine: int) -> str:
    body=f'<div style="background:#f0f5ff;border-radius:12px;padding:20px;margin:20px 0"><div style="font-size:13px;color:#64748b">BOOK</div><strong>{escape(book)}</strong><div style="margin-top:14px;font-size:13px;color:#64748b">DUE DATE</div><strong>{escape(due)}</strong></div><p style="font-size:14px;line-height:1.7">Please return the book on time. A late fee of ₹{fine} per day applies after the due date until the book is returned.</p>'
    return _shell(f"Your library book is due {when}",f"Hello {name}, here's a friendly reminder about your borrowed book.",body)
