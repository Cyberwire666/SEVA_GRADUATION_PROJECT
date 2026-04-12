from seva.models import Employee


class EmployeeService:
    @staticmethod
    def remove_company_name_accounts(
        employees: list[Employee],
        company_name: str,
    ) -> list[Employee]:
        company = company_name.lower()
        cleaned = []

        for employee in employees:
            if company in employee.name.lower():
                continue
            cleaned.append(employee)

        return cleaned

    @staticmethod
    def sort_employees(employees: list[Employee]) -> list[Employee]:
        return sorted(employees, key=lambda e: (e.source, e.name))

    @staticmethod
    def deduplicate(employees: list[Employee]) -> list[Employee]:
        seen = set()
        unique: list[Employee] = []

        for employee in employees:
            key = (
                employee.name.lower(),
                employee.link.lower(),
                employee.source.lower(),
            )
            if key in seen:
                continue
            seen.add(key)
            unique.append(employee)

        return unique