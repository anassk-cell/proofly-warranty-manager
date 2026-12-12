"""Validation helpers for uploaded receipts."""

from django.core.exceptions import ValidationError

MAX_RECEIPT_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_RECEIPT_EXTENSIONS = ('pdf', 'jpg', 'jpeg', 'png')

# File signatures ("magic bytes") for each allowed extension.
_SIGNATURES = {
    'pdf': (b'%PDF-',),
    'jpg': (b'\xff\xd8\xff',),
    'jpeg': (b'\xff\xd8\xff',),
    'png': (b'\x89PNG\r\n\x1a\n',),
}


def validate_receipt_file(upload):
    """Validate a freshly uploaded receipt (size, extension and real content)."""
    name = upload.name or ''
    if '.' not in name:
        raise ValidationError('The file must have a .pdf, .jpg, .jpeg or .png extension.')

    extension = name.rsplit('.', 1)[-1].lower()
    if extension not in ALLOWED_RECEIPT_EXTENSIONS:
        raise ValidationError('Only PDF, JPG, JPEG and PNG files are allowed.')

    if upload.size > MAX_RECEIPT_SIZE:
        raise ValidationError('File size must not exceed 5 MB.')

    if upload.size == 0:
        raise ValidationError('The uploaded file is empty.')

    upload.seek(0)
    header = upload.read(8)
    upload.seek(0)
    if not any(header.startswith(sig) for sig in _SIGNATURES[extension]):
        raise ValidationError(
            'The file content does not match its extension. '
            'Please upload a genuine PDF, JPG or PNG file.'
        )
