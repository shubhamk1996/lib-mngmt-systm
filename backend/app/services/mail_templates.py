"""Responsive transactional email templates with plain-text fallbacks."""
from html import escape
from email.message import EmailMessage

def _shell(title: str, intro: str, body: str) -> str:
    return f"""<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="margin:0;background:#f3f5f9;padding:28px 12px;font-family:Arial,Helvetica,sans-serif;color:#172033">
<table role="presentation" style="max-width:560px;width:100%;margin:auto;background:#fff;border-radius:18px;overflow:hidden;border:1px solid #e6eaf0" cellpadding="0" cellspacing="0">
<tr><td style="background:#101b30;color:#fff;padding:28px 32px"><strong style="font-size:22px">AutoStack Library</strong><div style="color:#aebed7;margin-top:6px">Secure Library Management</div></td></tr>
<tr><td style="padding:32px"><h1 style="font-size:25px;margin:0 0 14px">{escape(title)}</h1><p style="font-size:15px;line-height:1.7">{escape(intro)}</p>{body}</td></tr>
<tr><td style="padding:22px 32px;background:#f8fafc;color:#64748b;font-size:12px">AutoStack Library · This is an automated message. Do not reply with passwords or verification codes.</td></tr>
</table></body></html>"""

def verification_mail(to: str, sender: str, name: str, code: str) -> EmailMessage:
    mail=EmailMessage()
    mail["To"]=to
    mail["From"]=sender
    mail["Subject"]="Verify your email · AutoStack Library"
    mail.set_content(f"Hello {name},\n\nYour AutoStack Library verification code is {code}. It expires in 10 minutes. Never share this code.\n\nAutoStack Library")
    boxes="".join(f'<td style="background:#edf2fa;border-radius:9px;padding:12px 9px;font-size:29px;font-weight:bold;text-align:center">{digit}</td>' for digit in code)
    html=_shell("Verify your email",f"Hello {name}, use the six-digit code below to complete your registration.",
        f'<table role="presentation" cellspacing="6" style="margin:24px auto"><tr>{boxes}</tr></table><p style="color:#64748b;text-align:center">Expires in 10 minutes · Never share your code.</p>')
    mail.add_alternative(html,subtype="html")
    return mail

def reminder_html(name: str, book: str, due: str, when: str, fine: int) -> str:
    body=f'<div style="background:#f0f5ff;border-radius:12px;padding:20px;margin:20px 0"><div style="font-size:13px;color:#64748b">BOOK</div><strong>{escape(book)}</strong><div style="margin-top:14px;font-size:13px;color:#64748b">DUE DATE</div><strong>{escape(due)}</strong></div><p style="font-size:14px;line-height:1.7">Please return the book on time. A late fee of ₹{fine} per day applies after the due date until the book is returned.</p>'
    return _shell(f"Your library book is due {when}",f"Hello {name}, here's a friendly reminder about your borrowed book.",body)
