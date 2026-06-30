"""Email composition and sending for Reddit Client Finder digest alerts."""
import datetime
import logging
import os
import smtplib
import traceback as tb_module
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import config

logger = logging.getLogger(__name__)

_GMAIL_HOST = "smtp.gmail.com"
_GMAIL_PORT = 587
_SMTP_TIMEOUT = 10


def format_posted_ago(created_utc: float) -> str:
    """Convert a Unix UTC timestamp to a human string like '2h 34m ago' or '47m ago'."""
    now = datetime.datetime.now(tz=datetime.timezone.utc)
    created = datetime.datetime.fromtimestamp(created_utc, tz=datetime.timezone.utc)
    delta_seconds = int((now - created).total_seconds())
    hours = delta_seconds // 3600
    minutes = (delta_seconds % 3600) // 60
    if hours > 0:
        return f"{hours}h {minutes}m ago"
    return f"{minutes}m ago"


def _score_color(score: int) -> str:
    """Return the hex badge colour for a given score."""
    if score >= 7:
        return config.SCORE_COLOR_HIGH
    if score >= 4:
        return config.SCORE_COLOR_MEDIUM
    return config.SCORE_COLOR_LOW


def build_lead_card_html(lead: dict, index: int) -> str:
    """Build the self-contained HTML block for a single lead card."""
    score = lead["score"]
    color = _score_color(score)
    author = lead.get("author") or "[deleted]"

    keywords_html = "".join(
        f'<span style="background:#f0f0f0;color:#333;padding:3px 10px;'
        f'border-radius:12px;font-size:12px;margin:2px 2px 2px 0;'
        f'display:inline-block;white-space:nowrap;">{kw}</span>'
        for kw in lead.get("keywords", [])
    )

    raw_body = lead.get("body") or ""
    # Strip Reddit artefacts from the body before showing preview
    body_preview = raw_body if raw_body not in ("[removed]", "[deleted]") else ""
    if len(body_preview) > 300:
        body_preview = body_preview[:300] + "…"

    body_section = ""
    if body_preview:
        body_section = (
            f'<div style="padding:0 16px 12px;">'
            f'<p style="margin:0;font-size:14px;color:#444;line-height:1.6;'
            f'background:#f8f9fa;padding:10px 12px;border-radius:4px;'
            f'border-left:3px solid {color};">{body_preview}</p>'
            f"</div>"
        )

    return f"""
<div style="background:#ffffff;border:1px solid #e0e0e0;border-radius:8px;
            margin-bottom:20px;overflow:hidden;">

  <div style="background:#f8f9fa;padding:12px 16px;border-bottom:1px solid #e0e0e0;">
    <table style="width:100%;border-collapse:collapse;"><tr>
      <td style="vertical-align:middle;">
        <span style="background:{color};color:#ffffff;font-weight:bold;font-size:15px;
                     padding:4px 13px;border-radius:20px;margin-right:10px;">
          Score&nbsp;{score}
        </span>
        <span style="color:#555;font-size:13px;font-weight:600;">r/{lead['subreddit']}</span>
      </td>
      <td style="text-align:right;vertical-align:middle;">
        <span style="color:#999;font-size:12px;">{lead['posted_ago']}</span>
      </td>
    </tr></table>
  </div>

  <div style="padding:16px 16px 8px;">
    <h2 style="margin:0 0 4px;font-size:17px;color:#1a1a1a;line-height:1.4;">
      {lead['title']}
    </h2>
    <p style="margin:0;color:#888;font-size:12px;">by u/{author}</p>
  </div>

  {body_section}

  <div style="padding:0 16px 12px;">
    <p style="margin:0 0 6px;font-size:11px;color:#aaa;
              text-transform:uppercase;letter-spacing:0.6px;">Matched signals</p>
    <div style="line-height:2;">{keywords_html}</div>
  </div>

  <div style="padding:4px 16px 16px;">
    <a href="{lead['url']}"
       style="display:block;background:#ff4500;color:#ffffff;text-align:center;
              padding:15px 20px;border-radius:6px;font-size:17px;font-weight:bold;
              text-decoration:none;letter-spacing:0.3px;">
      Reply Now &#8594;
    </a>
  </div>

</div>
"""


def build_email_html(leads: list[dict], total_ever: int) -> str:
    """Build the complete self-contained HTML email (inline CSS only — Gmail safe)."""
    now_ist = datetime.datetime.now(tz=config.IST)
    time_str = now_ist.strftime("%d %b %Y, %I:%M %p")

    if leads:
        header_bg = "#ff4500"
        lead_word = "Lead" if len(leads) == 1 else "Leads"
        header_title = f"\U0001f3af {len(leads)} New Reddit {lead_word} Found"
        header_sub = "Qualified posts from the last 10 hours — reply before competitors do"
        body_content = "\n".join(
            build_lead_card_html(lead, i) for i, lead in enumerate(leads, 1)
        )
    else:
        header_bg = "#27ae60"
        header_title = "✅ System Healthy — No New Leads"
        header_sub = "All 12 subreddits monitored. No qualifying posts found this cycle."
        body_content = """
<div style="text-align:center;padding:40px 20px;background:#f0fdf4;
            border-radius:8px;margin-bottom:20px;border:1px solid #bbf7d0;">
  <div style="font-size:52px;margin-bottom:12px;">\U0001f4ed</div>
  <h2 style="color:#166534;margin:0 0 8px;font-size:18px;">No new leads this cycle</h2>
  <p style="color:#4ade80;margin:0;font-size:14px;">
    The script ran successfully. Reddit had no qualifying posts in the last 10&nbsp;hours.
  </p>
</div>
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>Reddit Client Finder</title>
</head>
<body style="margin:0;padding:0;background:#ebebeb;
             font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <div style="max-width:600px;margin:0 auto;padding:16px;">

    <div style="background:{header_bg};color:#ffffff;padding:28px 20px;
                border-radius:10px 10px 0 0;text-align:center;">
      <h1 style="margin:0 0 8px;font-size:22px;font-weight:700;">{header_title}</h1>
      <p style="margin:0;font-size:13px;opacity:0.88;">{header_sub}</p>
    </div>

    <div style="background:#f4f4f4;padding:20px;border-radius:0 0 10px 10px;">

      {body_content}

      <div style="background:#ffffff;border:1px solid #e0e0e0;border-radius:8px;
                  padding:16px;margin-top:8px;">
        <table style="width:100%;border-collapse:collapse;">
          <tr>
            <td style="padding:10px 6px;text-align:center;
                       border-right:1px solid #ebebeb;">
              <div style="font-size:26px;font-weight:700;color:#ff4500;">
                {len(leads)}
              </div>
              <div style="font-size:10px;color:#aaa;text-transform:uppercase;
                          letter-spacing:0.8px;margin-top:2px;">This Cycle</div>
            </td>
            <td style="padding:10px 6px;text-align:center;
                       border-right:1px solid #ebebeb;">
              <div style="font-size:26px;font-weight:700;color:#333;">
                {total_ever}
              </div>
              <div style="font-size:10px;color:#aaa;text-transform:uppercase;
                          letter-spacing:0.8px;margin-top:2px;">All Time</div>
            </td>
            <td style="padding:10px 6px;text-align:center;">
              <div style="font-size:26px;font-weight:700;color:#3498db;">~15m</div>
              <div style="font-size:10px;color:#aaa;text-transform:uppercase;
                          letter-spacing:0.8px;margin-top:2px;">Next Run</div>
            </td>
          </tr>
        </table>
        <p style="margin:14px 0 0;font-size:11px;color:#bbb;text-align:center;">
          Run at {time_str} IST &middot; Reddit Client Finder &middot; GitHub Actions
        </p>
      </div>

    </div>
  </div>
</body>
</html>"""


def send_email(subject: str, html_body: str) -> bool:
    """Send an email via Gmail SMTP. Returns True on success, False on failure (non-raising)."""
    sender = os.environ.get("EMAIL_SENDER", "")
    password = os.environ.get("EMAIL_PASSWORD", "")
    receiver = os.environ.get("EMAIL_RECEIVER", "")

    if not all([sender, password, receiver]):
        logger.warning("Email credentials missing — skipping send.")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = receiver
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        with smtplib.SMTP(_GMAIL_HOST, _GMAIL_PORT, timeout=_SMTP_TIMEOUT) as server:
            server.starttls()
            server.login(sender, password)
            server.sendmail(sender, receiver, msg.as_string())
        logger.info("Email sent: %s", subject)
        return True
    except smtplib.SMTPAuthenticationError as exc:
        logger.error("Gmail authentication failed (check App Password): %s", exc)
        return False
    except smtplib.SMTPException as exc:
        logger.error("SMTP error while sending email: %s", exc)
        return False
    except OSError as exc:
        logger.error("Network error while sending email: %s", exc)
        return False


def send_leads_email(leads: list[dict], total_ever: int) -> None:
    """Compose and send the lead digest email."""
    now_ist = datetime.datetime.now(tz=config.IST)
    time_str = now_ist.strftime("%I:%M %p")

    if leads:
        subject = config.EMAIL_SUBJECT_WITH_LEADS.format(
            count=len(leads), time=time_str
        )
    else:
        subject = config.EMAIL_SUBJECT_NO_LEADS.format(time=time_str)

    html = build_email_html(leads, total_ever)
    send_email(subject, html)


def send_error_email(error: Exception, traceback_str: str) -> None:
    """Send a crash-alert email so Anshu can debug from his phone."""
    now_ist = datetime.datetime.now(tz=config.IST)
    time_str = now_ist.strftime("%d %b %Y, %I:%M %p")

    html = f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:20px;background:#fff5f5;
             font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <div style="max-width:600px;margin:0 auto;background:#ffffff;
              border:2px solid #e74c3c;border-radius:8px;padding:24px;">
    <h1 style="color:#e74c3c;margin-top:0;font-size:20px;">
      \U0001f6a8 Script Error &mdash; Reddit Client Finder
    </h1>
    <p style="color:#888;font-size:13px;">{time_str} IST</p>

    <table style="width:100%;border-collapse:collapse;margin-bottom:16px;">
      <tr>
        <td style="padding:8px 12px;background:#fff0f0;border-radius:4px;
                   font-weight:600;color:#c0392b;font-size:14px;">
          {type(error).__name__}: {str(error)}
        </td>
      </tr>
    </table>

    <h3 style="color:#333;font-size:14px;margin-bottom:6px;">Full Traceback</h3>
    <pre style="background:#f8f8f8;padding:14px;border-radius:4px;
                font-size:12px;overflow-x:auto;white-space:pre-wrap;
                border:1px solid #e0e0e0;">{traceback_str}</pre>

    <p style="color:#aaa;font-size:11px;margin-bottom:0;">
      The script will retry automatically on the next 15-minute cycle.
    </p>
  </div>
</body>
</html>"""

    send_email(config.EMAIL_SUBJECT_ERROR, html)
