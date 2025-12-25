"""Email sender."""

from datetime import datetime
from pathlib import Path


def send_email(to_email: str, subject: str, html_content: str) -> bool:
    """Send email (saves to file for demo)."""
    print(f"      📧 Sending to {to_email}...")
    
    preview_dir = Path("email_previews")
    preview_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = preview_dir / f"email_{timestamp}_{to_email.replace('@', '_at_')}.html"
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"         ✅ Saved: {filename.name}")
    return True
