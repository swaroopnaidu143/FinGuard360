import csv
import os
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

BASE = "http://127.0.0.1:5173"


@pytest.fixture
def signed_in(page: Page):
    page.set_default_timeout(30000)
    page.goto(BASE)

    page.get_by_placeholder(
        "Enter username"
    ).fill(os.environ["FG_TEST_USERNAME"])

    page.get_by_placeholder(
        "Enter password"
    ).fill(os.environ["FG_TEST_PASSWORD"])

    page.get_by_role(
        "button",
        name="Sign in to workspace",
    ).click()

    expect(
        page.get_by_role(
            "heading",
            name="Executive overview",
        )
    ).to_be_visible(timeout=30000)

    yield page

    logout = page.get_by_role(
        "button",
        name="Sign out",
    )

    if logout.count() and logout.first.is_visible():
        logout.first.click()

        expect(
            page.get_by_placeholder("Enter username")
        ).to_be_visible(timeout=15000)


def open_analytics(page):
    page.get_by_text(
        "Analytics",
        exact=True,
    ).first.click()

    expect(
        page.get_by_role(
            "heading",
            name="Transaction intelligence",
        )
    ).to_be_visible(timeout=30000)

    expect(
        page.get_by_role(
            "heading",
            name="Daily transaction volume",
        )
    ).to_be_visible(timeout=30000)


def test_login_page(page: Page):
    page.goto(BASE)

    expect(
        page.get_by_placeholder("Enter username")
    ).to_be_visible()

    expect(
        page.get_by_placeholder("Enter password")
    ).to_be_visible()

    expect(
        page.get_by_role(
            "button",
            name="Sign in to workspace",
        )
    ).to_be_visible()


def test_admin_login(signed_in):
    expect(
        signed_in.get_by_role(
            "heading",
            name="Executive overview",
        )
    ).to_be_visible()

    expect(
        signed_in.get_by_text(
            "Total transactions",
            exact=True,
        )
    ).to_be_visible()


def test_sidebar_modules(signed_in):
    modules = [
        "Overview",
        "Transactions",
        "Fraud Detection",
        "Risk Assessment",
        "Fraud Alerts",
        "Reconciliation",
        "Analytics",
        "User Management",
        "Audit Logs",
    ]

    for module in modules:
        expect(
            signed_in.get_by_text(
                module,
                exact=True,
            ).first
        ).to_be_visible()


def test_analytics_dashboard(signed_in):
    open_analytics(signed_in)

    headings = [
        "Daily transaction volume",
        "Transaction status distribution",
        "Payment method distribution",
        "Volume by merchant category",
        "Daily transaction activity",
        "Fraud classification coverage",
    ]

    for heading in headings:
        expect(
            signed_in.get_by_role(
                "heading",
                name=heading,
            )
        ).to_be_visible()

    expect(
        signed_in.locator(".recharts-surface").first
    ).to_be_visible()

    assert signed_in.locator(
        ".recharts-surface"
    ).count() >= 5


def test_analytics_date_filters(signed_in):
    open_analytics(signed_in)

    for days in (7, 14, 30, 90):
        button = signed_in.get_by_role(
            "button",
            name=f"{days} days",
            exact=True,
        )

        button.click()

        expect(button).to_have_class(
            "period-button selected"
        )


def test_csv_export(signed_in, tmp_path):
    open_analytics(signed_in)

    signed_in.get_by_role(
        "button",
        name="90 days",
        exact=True,
    ).click()

    export = signed_in.get_by_role(
        "button",
        name="Export CSV",
    )

    expect(export).to_be_enabled()

    with signed_in.expect_download() as download:
        export.click()

    file = download.value

    destination = tmp_path / "transactions.csv"

    file.save_as(destination)

    assert destination.exists()
    assert destination.stat().st_size > 0

    with destination.open(
        encoding="utf-8-sig",
        newline="",
    ) as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)

    assert "account_id" in reader.fieldnames
    assert "amount" in reader.fieldnames
    assert "currency" in reader.fieldnames
    assert len(rows) >= 500

    assert all(
        row["currency"] == "INR"
        for row in rows
    )


def test_analytics_refresh(signed_in):
    open_analytics(signed_in)

    refresh = signed_in.get_by_role(
        "button",
        name="Refresh",
        exact=True,
    )

    refresh.click()

    expect(refresh).to_be_enabled(timeout=30000)

    expect(
        signed_in.get_by_role(
            "heading",
            name="Daily transaction volume",
        )
    ).to_be_visible()


def test_browser_logout(signed_in):
    signed_in.get_by_role(
        "button",
        name="Sign out",
    ).click()

    expect(
        signed_in.get_by_placeholder(
            "Enter username"
        )
    ).to_be_visible()

    expect(
        signed_in.get_by_role(
            "heading",
            name="Executive overview",
        )
    ).not_to_be_visible()