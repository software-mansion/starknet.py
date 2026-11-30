import pytest

from starknet_py.serialization.data_serializers.byte_array_serializer import (
    ByteArraySerializer,
)
from starknet_py.serialization.errors import InvalidValueException

byte_array_serializer = ByteArraySerializer()


@pytest.mark.parametrize(
    "value, serialized_value",
    [
        ("", [0, 0, 0]),
        ("hello", [0, 0x68656C6C6F, 5]),
        (
            "Long string, more than 31 characters.",
            [
                1,
                0x4C6F6E6720737472696E672C206D6F7265207468616E203331206368617261,
                0x63746572732E,
                6,
            ],
        ),
        # Cairo stores ByteArray strings as UTF-8 bytes
        ("café", [0, 0x636166C3A9, 5]),
        (
            "é" * 16,
            [
                1,
                0xC3A9C3A9C3A9C3A9C3A9C3A9C3A9C3A9C3A9C3A9C3A9C3A9C3A9C3A9C3A9C3,
                0xA9,
                1,
            ],
        ),
        # Leading zero bytes are part of the value
        ("\x00a", [0, 0x61, 2]),
    ],
)
def test_values(value, serialized_value):
    serialized = byte_array_serializer.serialize(value)
    deserialized = byte_array_serializer.deserialize(serialized_value)

    assert deserialized == value
    assert serialized == serialized_value


@pytest.mark.parametrize(
    "serialized_value",
    [
        # pending word does not fit in pending_word_len bytes
        [0, 0x6869, 1],
        # data word does not fit in 31 bytes
        [1, 1 << 248, 0, 0],
        # not valid UTF-8
        [0, 0xFF, 1],
    ],
)
def test_invalid_values(serialized_value):
    with pytest.raises(InvalidValueException):
        byte_array_serializer.deserialize(serialized_value)
