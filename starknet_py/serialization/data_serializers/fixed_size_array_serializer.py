from dataclasses import dataclass
from typing import Generator, Iterable, List

from starknet_py.serialization._context import (
    DeserializationContext,
    SerializationContext,
)
from starknet_py.serialization.data_serializers._common import (
    deserialize_to_list,
    serialize_from_list,
)
from starknet_py.serialization.data_serializers.cairo_data_serializer import (
    CairoDataSerializer,
)


@dataclass
class FixedSizeArraySerializer(CairoDataSerializer[Iterable, List]):
    """
    Serializer for fixed-size arrays (``[T; N]``).
    Cairo serializes them like tuples: the elements one after another, without a length prefix.
    Can serialize any iterable with exactly ``length`` elements.
    Deserializes data to a list.

    Examples:
    [1,2,3] => [1,2,3]
    [] => []
    """

    inner_serializer: CairoDataSerializer
    length: int

    def deserialize_with_context(self, context: DeserializationContext) -> List:
        return deserialize_to_list([self.inner_serializer] * self.length, context)

    def serialize_with_context(
        self, context: SerializationContext, value: Iterable
    ) -> Generator[int, None, None]:
        yield from serialize_from_list(
            [self.inner_serializer] * self.length, context, [*value]
        )
