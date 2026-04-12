from seva.parsers.github_parser import parse_github_result
from seva.parsers.linkedin_parser import parse_linkedin_result


def test_parse_linkedin_result():
    result = {
        "link": "https://www.linkedin.com/in/jane-doe",
        "title": "Jane Doe - Software Engineer - Google | LinkedIn",
        "snippet": "Software Engineer at Google",
    }
    employee = parse_linkedin_result(result, "Google")
    assert employee is not None
    assert employee.name == "Jane Doe"
    assert employee.source == "linkedin"


def test_parse_github_result():
    result = {
        "link": "https://github.com/janedoe",
        "title": "janedoe (Jane Doe) · GitHub",
        "snippet": "Engineer at Google",
    }
    employee = parse_github_result(result, "Google")
    assert employee is not None
    assert employee.name == "Jane Doe"
    assert employee.source == "github"