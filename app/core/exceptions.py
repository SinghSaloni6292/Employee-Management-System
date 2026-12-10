class EmployeeNotFoundError(Exception):
    """Raised when an employee with the requested ID does not exist."""

    def __init__(self, employee_id: int) -> None:
        self.employee_id = employee_id
        super().__init__(f"Employee with id {employee_id} was not found.")


class DuplicateEmailError(Exception):
    """Raised when attempting to use an email address already assigned to another employee."""

    def __init__(self, email: str) -> None:
        self.email = email
        super().__init__(f"An employee with email '{email}' already exists.")
