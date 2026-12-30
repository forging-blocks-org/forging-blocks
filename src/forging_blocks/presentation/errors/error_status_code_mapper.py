"""Maps framework error types to HTTP-like status codes."""

from dataclasses import replace

from forging_blocks.presentation.errors.error_message_model import ErrorMessageModel
from forging_blocks.presentation.errors.error_view_model import ErrorViewModel


class ErrorStatusCodeMapper:
    """Assigns status codes to ``ErrorMessageModel`` entries based on
    the error type.

    Default mapping:
        - ``ValidationError`` / ``ValidationFailedError`` → 400
        - ``RuleViolationError`` / ``RuleViolatedError``   → 409
        - ``CombinedErrors``/group                    → 422
        - anything else                               → 500

    Subclasses get the status code of the closest base class in the mapping.

    Example:
        ```python
        from forging_blocks.presentation.errors import (
            ErrorMessageModel,
            ErrorStatusCodeMapper,
            ErrorViewModel,
        )

        mapper = ErrorStatusCodeMapper()
        msg = ErrorMessageModel(title="Not found")
        view = ErrorViewModel(messages=(msg,))
        result = mapper.map(view)
        assert result.messages[0].status_code is not None
        ```
    """

    def map(self, view_model: ErrorViewModel) -> ErrorViewModel:
        """Return a new ``ErrorViewModel`` with ``status_code`` set on
        every message.

        Args:
            view_model: The view model produced by
                ``ErrorPresenter.to_view_model``.

        Returns:
            A new ``ErrorViewModel`` whose ``ErrorMessageModel``
            entries each carry the appropriate ``status_code``.

        """
        enriched = tuple(
            replace(msg, status_code=self._status_code_for(msg)) for msg in view_model.messages
        )
        return ErrorViewModel(messages=enriched)

    def _status_code_for(self, message: ErrorMessageModel) -> int:
        status_map: dict[str, int] = {
            "ValidationError": 400,
            "ValidationFailedError": 400,
            "ValidationFieldErrors": 400,
            "CombinedValidationErrors": 400,
            "RuleViolationError": 409,
            "RuleViolatedError": 409,
            "CombinedRuleViolationErrors": 409,
            "CombinedErrors": 422,
            "FieldErrors": 422,
        }
        for name in (message.code or "", *message.error_types):
            if name in status_map:
                return status_map[name]
        return 500
