from seva.cli.prompts import print_separator
from seva.exporters import save_employees_to_csv
from seva.services import DomainService, EmployeeService, KeywordService
from seva.scoring import run_scoring_pipeline


# 🔥 ASCII Banner
def print_seva_banner():
    banner = r"""
███████╗███████╗██╗   ██╗ █████╗ 
██╔════╝██╔════╝██║   ██║██╔══██╗
███████╗█████╗  ██║   ██║███████║
╚════██║██╔══╝  ╚██╗ ██╔╝██╔══██║
███████║███████╗ ╚████╔╝ ██║  ██║
╚══════╝╚══════╝  ╚═══╝  ╚═╝  ╚═╝
"""
    print(banner)
    print("   Social Engineering Vulnerability Analyzer\n")


def run_domain_flow() -> None:
    print("\n=== OSINT EMPLOYEE FINDER (DOMAIN SEARCH) ===")
    company = input("Enter company name: ").strip()
    domain = input(
        "Enter company domain (e.g. google.com) for email guessing "
        "or leave blank if unknown: "
    ).strip()

    print(f"\n[+] Searching for employees of: {company} ...\n")

    domain_service = DomainService()
    employee_service = EmployeeService()

    employees = domain_service.search_company(company)
    employees = employee_service.remove_company_name_accounts(employees, company)
    employees = employee_service.deduplicate(employees)
    employees = employee_service.sort_employees(employees)

    print(
        f"\nFound {len(employees)} probable people related to {company} "
        f"(all sources merged).\n"
    )

    for employee in employees:
        print("Name    :", employee.name)
        print("Position:", employee.position)
        print("Link    :", employee.link)
        print("Source  :", employee.source)
        print_separator()

    save_employees_to_csv(company, employees, domain)


def run_keyword_flow() -> None:
    print("\n=== KEYWORD SCRAPER (LinkedIn + X) ===")

    company = input("Enter company name (for LinkedIn search): ").strip()
    search_term = input("Enter role/keyword (e.g. 'software engineer'): ").strip()
    location = input("Enter location (or leave blank for any): ").strip()

    max_results_str = input("Max LinkedIn results? (default 50): ").strip()
    max_results = int(max_results_str) if max_results_str.isdigit() else 50

    keyword_service = KeywordService()

    keyword_service.scrape_linkedin_by_keywords(
        company_name=company,
        search_term=search_term,
        location=location,
        max_results=max_results,
    )

    print("\nNow configure X/Twitter keyword scraping.")
    default_x_query = f'"{company}" "{search_term}"'
    x_query = input(
        f"Enter X/Twitter search query "
        f"(press Enter to use default: {default_x_query!r}): "
    ).strip()
    if not x_query:
        x_query = default_x_query

    limit_str = input("How many tweets to scrape? (default 20): ").strip()
    limit = int(limit_str) if limit_str.isdigit() else 20

    run_twitter = input("Run X/Twitter scraping as well? (y/N): ").strip().lower()

    if run_twitter == "y":
        keyword_service.scrape_x_tweets(
            company_name=company,
            search_term=search_term,
            query=x_query,
            limit=limit,
        )
    else:
        print("[!] Skipping X/Twitter scraping.")

    print("\n[Done] Keyword scraping flow finished.\n")


def run_linkedin_enrichment_flow() -> None:
    print("\n=== LINKEDIN CSV ENRICHMENT ===")

    input_file = input(
        "Enter input CSV path "
        "(example: data/outputs/employees_tesla.csv): "
    ).strip()

    output_file = input(
        "Enter output CSV filename "
        "(press Enter for automatic name): "
    ).strip()

    sleep_str = input("Sleep seconds between searches? (default 2): ").strip()
    sleep_seconds = int(sleep_str) if sleep_str.isdigit() else 2

    keyword_service = KeywordService()
    keyword_service.enrich_employees_from_csv(
        input_file=input_file,
        output_file=output_file or None,
        session_sleep_seconds=sleep_seconds,
    )

    print("\n[Done] LinkedIn enrichment flow finished.\n")


def run_scoring_flow() -> None:
    print("\n=== SCORING SYSTEM ===")

    input_file = input(
        "Enter enriched employee CSV path (example: data/outputs/tesla_staff_enriched.csv): "
    ).strip()

    output_dir = input(
        "Enter output directory (press Enter for default Scoring_System/output): "
    ).strip()

    result = run_scoring_pipeline(
        input_csv=input_file,
        output_dir=output_dir or None
    )

    print("\n[Done] Scoring pipeline finished successfully.")
    print(f"Company: {result['company_name']}")
    print(f"Rows scored: {result['rows_scored']}")
    print(f"Output directory: {result['output_dir']}")
    print(f"Intermediate folder: {result['intermediate_dir']}")
    print(f"Final folder: {result['final_dir']}")
    print(f"Final scored file: {result['final_scored_file']}")
    print(f"Analytics file: {result['analytics_file']}")


def main_menu() -> None:
    while True:
        print_seva_banner()

        print("====================================")
        print("1) Scrape using domain search")
        print("2) Scrape using keywords (LinkedIn + X)")
        print("3) Enrich employee CSV with LinkedIn data")
        print("4) Run scoring system")
        print("0) Exit")

        choice = input("\nChoose an option (0/1/2/3/4): ").strip()

        if choice == "1":
            run_domain_flow()
        elif choice == "2":
            run_keyword_flow()
        elif choice == "3":
            run_linkedin_enrichment_flow()
        elif choice == "4":
            run_scoring_flow()
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("Invalid choice, please try again.")