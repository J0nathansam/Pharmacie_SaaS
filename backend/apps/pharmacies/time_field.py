"""TimeField DRF tolérant aux chaînes vides envoyées par <input type="time">."""
from rest_framework import serializers


class BlankToNoneTimeField(serializers.TimeField):
    def to_internal_value(self, data):
        if data == "" or data is None:
            return None
        return super().to_internal_value(data)
