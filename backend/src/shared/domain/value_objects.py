from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class DefaultVO[T]:
    value: T

    def __post_init__(self):
        self.validate()

    def validate(self) -> None:
        """Raise ValidationError if the value is not allowed."""

    def __str__(self) -> str:
        return str(self.value)
