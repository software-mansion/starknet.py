import re

import pytest

from starknet_py.constants import FIELD_PRIME
from starknet_py.serialization.data_serializers.array_serializer import ArraySerializer
from starknet_py.serialization.data_serializers.felt_serializer import FeltSerializer
from starknet_py.serialization.data_serializers.fixed_size_array_serializer import (
    FixedSizeArraySerializer,
)
from starknet_py.serialization.data_serializers.uint256_serializer import (
    Uint256Serializer,
)
from starknet_py.serialization.errors import InvalidValueException


@pytest.mark.parametrize(
    "serializer, value, serialized_value",
    [
        (FixedSizeArraySerializer(FeltSerializer(), 0), [], []),
        (
            FixedSizeArraySerializer(FeltSerializer(), 3),
            [1, 2, FIELD_PRIME - 1],
            [1, 2, FIELD_PRIME - 1],
        ),
        # Arrays inside a fixed-size array keep their own length prefix
        (
            FixedSizeArraySerializer(ArraySerializer(FeltSerializer()), 2),
            [[22, 38], []],
            [2, 22, 38, 0],
        ),
        # The length counts elements, not felts: each u256 takes two felts (low, high)
        (
            FixedSizeArraySerializer(Uint256Serializer(), 2),
            [1, 2**128 + 5],
            [1, 0, 5, 1],
        ),
        # Nested fixed-size arrays have no length prefix at any level
        (
            FixedSizeArraySerializer(FixedSizeArraySerializer(FeltSerializer(), 2), 2),
            [[1, 2], [3, 4]],
            [1, 2, 3, 4],
        ),
    ],
)
def test_valid_values(serializer, value, serialized_value):
    serialized = serializer.serialize(value)
    deserialized = serializer.deserialize(serialized_value)

    assert deserialized == value
    assert serialized == serialized_value


def test_serialize_tuple():
    serializer = FixedSizeArraySerializer(FeltSerializer(), 2)

    assert serializer.serialize((1, 2)) == [1, 2]


@pytest.mark.parametrize("value", [[1, 2], [1, 2, 3, 4]])
def test_invalid_length(value):
    serializer = FixedSizeArraySerializer(FeltSerializer(), 3)

    with pytest.raises(
        InvalidValueException,
        match=re.escape(f"expected 3 elements, {len(value)} provided"),
    ):
        serializer.serialize(value)


def test_not_enough_data():
    serializer = FixedSizeArraySerializer(FeltSerializer(), 3)

    with pytest.raises(InvalidValueException, match="Not enough data"):
        serializer.deserialize([1, 2])
