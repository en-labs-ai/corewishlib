"""
Generic component status and error type enums.

Provides standardized status codes and error types for tracking
the health of distributed system components.
"""

from enum import IntEnum


class ComponentStatus(IntEnum):
    """Status of a system component."""
    NotWorking = 0
    Working = 1
    Initializing = 2


class ComponentErrorType(IntEnum):
    """
    Error types for system components, ordered by severity.

    Use ``find_most_significant()`` to determine the worst error
    from a list of errors.
    """
    NoError = 0
    ConnectionError = 5
    SoftwareError = 6
    DataSendingError = 7
    ProcessingError = 8
    ManagerProcessError = 9
    MultiprocessError = 10
    GenericError = 11
    ResourceLoading = 12

    @classmethod
    def find_most_significant(cls, error_list):
        """
        Find the most significant (highest severity) error in a list.

        Args:
            error_list: Iterable of ComponentErrorType values.

        Returns:
            The most significant error type.
        """
        significance_order = [
            cls.MultiprocessError,
            cls.ProcessingError,
            cls.SoftwareError,
            cls.ManagerProcessError,
            cls.ConnectionError,
            cls.DataSendingError,
            cls.GenericError,
            cls.ResourceLoading,
            cls.NoError,
        ]

        indices = []
        for err in error_list:
            try:
                indices.append(significance_order.index(err))
            except ValueError:
                indices.append(len(significance_order) - 1)

        if not indices:
            return cls.NoError

        return significance_order[min(indices)]
