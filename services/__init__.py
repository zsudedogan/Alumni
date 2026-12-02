"""
Outbound Services Package (Out Services)
Contains external service integrations such as the Mailtrap SMTP Mailing Service.
"""

from services.mail_service import (
    get_mail_config_status,
    send_email,
    send_test_email,
)
from services.github_service import (
    fetch_github_portfolio,
    get_github_config_status,
    validate_github_username,
)

__all__ = [
    "get_mail_config_status",
    "send_email",
    "send_test_email",
    "fetch_github_portfolio",
    "get_github_config_status",
    "validate_github_username",
]
