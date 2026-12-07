from django.db import models
from django.contrib.auth.models import User


class UploadedDocument(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    file_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"UploadedDocument(create_time={self.created_at}, user={self.user},file_name={self.file_name})"

