from rest_framework import serializers
from .models import Test

class TestSerializer(serializers.ModelSerializer):
    class Meta:
        model = Test
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')

class TestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Test
        fields = ('xh', 'mm', 'age')

class TestUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Test
        fields = ('mm', 'age')