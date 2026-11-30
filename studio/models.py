from uuid import uuid4

from django.db import models


class EmbedRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    encrypted_metadata = models.BinaryField(editable=False)
