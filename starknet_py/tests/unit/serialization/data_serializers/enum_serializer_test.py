from collections import OrderedDict

import pytest

from starknet_py.serialization.data_serializers.enum_serializer import EnumSerializer
from starknet_py.serialization.data_serializers.option_serializer import (
    OptionSerializer,
)
from starknet_py.serialization.data_serializers.struct_serializer import (
    StructSerializer,
)
from starknet_py.serialization.data_serializers.uint_serializer import UintSerializer
from starknet_py.serialization.errors import InvalidValueException
from starknet_py.serialization.tuple_dataclass import TupleDataclass

serializer = EnumSerializer(
    serializers=OrderedDict(
        a=UintSerializer(256),
        b=UintSerializer(128),
        c=StructSerializer(
            OrderedDict(
                my_option=OptionSerializer(UintSerializer(128)),
                my_uint=UintSerializer(256),
            )
        ),
    )
)


@pytest.mark.parametrize(
    "value, correct_serialized_value",
    [
        ({"a": 100}, [0, 100, 0]),
        ({"b": 200}, [1, 200]),
        ({"c": {"my_option": 300, "my_uint": 300}}, [2, 0, 300, 300, 0]),
    ],
)
def test_output_serializer(value, correct_serialized_value):
    deserialized = serializer.deserialize(correct_serialized_value)

    deserialized_and_serialized = serializer.serialize(deserialized)
    serialized_value = serializer.serialize(value)

    assert deserialized_and_serialized == correct_serialized_value
    assert serialized_value == correct_serialized_value
    assert serialized_value == deserialized_and_serialized


def test_serializer_throws_on_wrong_parameters():
    with pytest.raises(ValueError, match="Can serialize only one enum variant, got: 2"):
        serializer.serialize({"a": 100, "b": 200})

    with pytest.raises(ValueError, match="Can serialize only one enum variant, got: 0"):
        serializer.serialize({})


@pytest.mark.parametrize("variant_index", [3, 5, -1])
def test_enum_serializer_rejects_invalid_variant_index(variant_index):
    with pytest.raises(
        InvalidValueException,
        match=(
            f"invalid enum variant index '{variant_index}' - "
            r"must be in \[0, 3\) range"
        ),
    ):
        serializer.deserialize([variant_index, 123])


@pytest.mark.parametrize(
    "value",
    [
        {"missing": 123},
        TupleDataclass.from_dict({"variant": "missing", "value": 123}),
    ],
)
def test_enum_serializer_rejects_unknown_variant_on_serialize(value):
    with pytest.raises(InvalidValueException, match="unknown enum variant 'missing'"):
        serializer.serialize(value)
