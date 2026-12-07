from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from .models import UserProfile
# from .models import UploadedDocument

# class UserSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = User
#         fields = ['id','username','email']
#
#
# class UploadedDocumentSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = UploadedDocument
#         fields = ['id','file_name','create_at']

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)
    user_group = serializers.ChoiceField(choices=UserProfile.USER_GROUPS, default='normal_user')

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm', 'user_group']

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user_group = validated_data.pop('user_group', 'normal_user')
        
        user = User.objects.create_user(**validated_data)
        user.userprofile.user_group = user_group
        user.userprofile.save()
        
        return user


class UserLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')

        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError('Invalid credentials')
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled')
            attrs['user'] = user
        else:
            raise serializers.ValidationError('Must include username and password')

        return attrs