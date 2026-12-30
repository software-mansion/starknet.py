import pytest

from starknet_py.serialization.data_serializers.option_serializer import (
    OptionSerializer,
)
from starknet_py.serialization.data_serializers.uint_serializer import UintSerializer
from starknet_py.serialization.errors import InvalidValueException


@pytest.mark.parametrize(
    "serializer, value, serialized_value",
    [
        (OptionSerializer(UintSerializer(128)), 123, [0, 123]),
        (OptionSerializer(UintSerializer(256)), 1, [0, 1, 0]),
        (OptionSerializer(UintSerializer(128)), None, [1]),
        (OptionSerializer(UintSerializer(256)), None, [1]),
    ],
)
def test_option_serializer(serializer, value, serialized_value):
    deserialized = serializer.deserialize(serialized_value)
    assert deserialized == value

    serialized = serializer.serialize(value)
    assert serialized == serialized_value


@pytest.mark.parametrize("discriminant", [2, 99, -1])
def test_option_serializer_rejects_invalid_discriminant(discriminant):
    serializer = OptionSerializer(UintSerializer(128))

    with pytest.raises(
        InvalidValueException,
        match=f"invalid option discriminant '{discriminant}' - must be 0 or 1",
    ):
        serializer.deserialize([discriminant, 123])
