from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UploadedDocument

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id','username','email']


class UploadedDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = UploadedDocument
        fields = ['id','file_name','create_at']