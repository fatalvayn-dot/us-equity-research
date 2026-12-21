"""ATLAS-only hold. No evidence binds this runner to an approved SIP subscription."""

BLOCKED = "ATLAS_SIP_UNVERIFIED: Çalıştırıcının SIP kullanım hakkı doğrulanmadı."


def collect_bars(*args, **kwargs):
    # No environment boolean, credential presence or successful HTTP response is a grant.
    # Reopening requires a reviewed account-bound transport. Never fall back to IEX.
    raise PermissionError(BLOCKED)
