"""Tests for ErrorStatusCodeMapper."""

import pytest

from forging_blocks.foundation.errors import (
    CombinedErrors,
    Error,
    RuleViolationError,
    ValidationError,
    ValidationFailedError,
)
from forging_blocks.presentation import ErrorPresenter, ErrorStatusCodeMapper
from forging_blocks.presentation.errors.error_message_model import ErrorMessageModel
from forging_blocks.presentation.errors.error_view_model import ErrorViewModel


class InvalidEmailError(ValidationError):
    pass


class InvalidPhoneError(ValidationFailedError):
    pass


class InsufficientFundsError(RuleViolationError):
    pass


class OrderErrors(CombinedErrors[Error[object]]):
    pass


class UnmappedError(Error[object]):
    pass


@pytest.mark.unit
class TestErrorStatusCodeMapper:
    """Tests for ErrorStatusCodeMapper."""

    def test_maps_validation_error_to_400(self) -> None:
        mapper = ErrorStatusCodeMapper()
        msg = ErrorMessageModel(title="Invalid", code="ValidationError")
        view_model = ErrorViewModel(messages=[msg])

        result = mapper.map(view_model)

        assert result.messages[0].status_code == 400

    def test_maps_rule_violation_to_409(self) -> None:
        mapper = ErrorStatusCodeMapper()
        msg = ErrorMessageModel(title="Conflict", code="RuleViolationError")
        view_model = ErrorViewModel(messages=[msg])

        result = mapper.map(view_model)

        assert result.messages[0].status_code == 409

    def test_maps_combined_errors_to_422(self) -> None:
        mapper = ErrorStatusCodeMapper()
        msg = ErrorMessageModel(title="Multiple", code="CombinedErrors")
        view_model = ErrorViewModel(messages=[msg])

        result = mapper.map(view_model)

        assert result.messages[0].status_code == 422

    def test_maps_unknown_code_to_500(self) -> None:
        mapper = ErrorStatusCodeMapper()
        msg = ErrorMessageModel(title="Boom", code="SomethingElse")
        view_model = ErrorViewModel(messages=[msg])

        result = mapper.map(view_model)

        assert result.messages[0].status_code == 500

    def test_maps_none_code_to_500(self) -> None:
        mapper = ErrorStatusCodeMapper()
        msg = ErrorMessageModel(title="No code")
        view_model = ErrorViewModel(messages=[msg])

        result = mapper.map(view_model)

        assert result.messages[0].status_code == 500

    @pytest.mark.parametrize(
        ("error", "status_code"),
        [
            (InvalidEmailError.from_string("Invalid email"), 400),
            (InvalidPhoneError.from_string("Invalid phone"), 400),
            (InsufficientFundsError.from_string("Insufficient funds"), 409),
            (OrderErrors([]), 422),
            (UnmappedError.from_string("Boom"), 500),
            (ValueError("Boom"), 500),
        ],
    )
    def test_when_error_is_a_subclass_then_uses_closest_base_class(
        self, error: Exception, status_code: int
    ) -> None:
        view_model = ErrorPresenter().to_view_model(error)

        result = ErrorStatusCodeMapper().map(view_model)

        assert result.messages[0].code == type(error).__name__
        assert result.messages[0].status_code == status_code

    def test_when_combined_errors_hold_subclasses_then_maps_each_one(self) -> None:
        error = CombinedErrors(
            [
                InvalidEmailError.from_string("Invalid email"),
                InsufficientFundsError.from_string("Insufficient funds"),
            ]
        )
        view_model = ErrorPresenter().to_view_model(error)

        result = ErrorStatusCodeMapper().map(view_model)

        assert [message.status_code for message in result.messages] == [400, 409]
