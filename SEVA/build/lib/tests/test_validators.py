from seva.models import Employee
from seva.utils.validators import is_probably_person


def test_is_probably_person_true():
    employee = Employee(
        name="Jane Doe",
        position="Engineer",
        link="https://linkedin.com/in/janedoe",
        source="linkedin",
    )
    assert is_probably_person(employee) is True


def test_is_probably_person_false():
    employee = Employee(
        name="Google",
        position="Company",
        link="https://linkedin.com/company/google",
        source="linkedin",
    )
    assert is_probably_person(employee) is False