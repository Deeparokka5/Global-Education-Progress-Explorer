"""Test the dashboard in Chromium using Python source or a packaged EXE."""

import argparse
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
CHARTS = ("trend", "distribution", "ranking", "progress")
VIEWPORTS = ((1920, 1080), (1366, 768), (1280, 720))
DEFAULT_COUNTRIES = ("United Kingdom", "Ghana", "Nepal")
DEFAULT_INSIGHT = "most comparable countries experienced a decline"
OUTPUT = ROOT / "browser_evidence"


def start_dashboard(exe=None):
    """Start the dashboard and collect its local URL."""
    command = (
        [str(exe.resolve())]
        if exe
        else [sys.executable, str(ROOT / "src" / "dashboard.py")]
    )
    process = subprocess.Popen(
        command + ["--no-browser"],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    urls = queue.Queue()
    logs = []

    def collect_output():
        for line in process.stdout:
            logs.append(line.rstrip())
            prefix = "Global Education Progress Explorer: "
            if prefix + "http://" in line:
                urls.put(line.split(prefix, 1)[1].strip())

    threading.Thread(target=collect_output, daemon=True).start()
    return process, urls, logs


def stop_dashboard(process):
    """Stop the dashboard even when a test fails."""
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def wait_for_text(page, selector, text):
    """Wait for a Dash callback to update visible text."""
    expect(page.locator(selector)).to_contain_text(text, timeout=30000)


def check_default_insight(page):
    """Check the current Key Finding, including after a reset."""
    page.wait_for_function(
        "text => document.querySelector('#insights').innerText.toLowerCase().includes(text)",
        arg=DEFAULT_INSIGHT,
        timeout=30000,
    )


def click_pie_slice(page, index):
    """Click inside a donut slice, avoiding the empty centre."""
    shape = page.locator("#distribution .slice path.surface").nth(index)
    shape.wait_for(state="visible")
    point = shape.evaluate("""el => {
        const box = el.getBBox();
        const matrix = el.getScreenCTM();
        for (let i = 1; i < 20; i++) {
            for (let j = 1; j < 20; j++) {
                const p = new DOMPoint(
                    box.x + box.width * i / 20,
                    box.y + box.height * j / 20
                );
                if (el.isPointInFill(p)) {
                    const q = p.matrixTransform(matrix);
                    return {x: q.x, y: q.y};
                }
            }
        }
        return null;
    }""")
    assert point is not None, "No clickable pie slice surface"
    page.mouse.click(point["x"], point["y"])


def click_last_bar(page, chart):
    """Click the bar through Plotly's transparent interaction layer."""
    page.locator(f"#{chart} .barlayer .point path").last.click(force=True)


def select_dropdown(page, selector, option, search=False):
    """Select a visible option, searching first for long year lists."""
    page.locator(selector).click()
    if search:
        page.keyboard.type(option)
    page.get_by_text(option, exact=True).last.click(timeout=10000)


def check_initial_dashboard(page):
    """Check the initial period, four charts, titles and Key Finding."""
    wait_for_text(page, "#period", "2000 to 2020")
    for chart in CHARTS:
        page.locator(f"#{chart} .main-svg").first.wait_for(state="visible")

    check_default_insight(page)
    expect(page).to_have_title("Global Education Progress Explorer")
    expect(page.locator("#distribution-title")).to_have_text(
        "Distribution of Countries by Enrollment Rate Change"
    )
    expect(page.locator("#ranking-title")).to_have_text(
        "Top 10 Countries by Enrollment Rate Increase"
    )
    expect(page.locator("#progress-title")).to_have_text(
        "Average Enrollment Rate Change by Education Level"
    )


def check_layout(page):
    """Check that all four charts and the footer fit on three screens."""
    for width, height in VIEWPORTS:
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(500)
        metrics = page.evaluate("""() => ({
            height: document.documentElement.scrollHeight,
            width: document.documentElement.scrollWidth,
            panels: [...document.querySelectorAll('.panel')].map(e => {
                const r = e.getBoundingClientRect();
                return {
                    top: r.top, bottom: r.bottom,
                    left: r.left, right: r.right, height: r.height
                };
            }),
            footer: document.querySelector('footer').getBoundingClientRect().bottom,
            graphs: [...document.querySelectorAll('.plot')].map(
                e => e.getBoundingClientRect().height
            )
        })""")
        page.screenshot(path=str(OUTPUT / f"{width}x{height}.png"))

        assert metrics["height"] <= height + 2, metrics
        assert metrics["width"] <= width + 2, metrics
        assert len(metrics["panels"]) == 4, metrics
        assert all(
            panel["top"] >= 0
            and panel["bottom"] <= height + 2
            and panel["left"] >= 0
            and panel["right"] <= width + 2
            for panel in metrics["panels"]
        ), metrics
        assert metrics["footer"] <= height + 2, metrics
        assert min(metrics["graphs"]) >= 100, metrics
        print(f"{width}x{height}: four charts and footer fit in viewport")


def check_reset(page):
    """Verify that Reset restores the default filters and countries."""
    page.locator("#reset").click()
    wait_for_text(page, "#period", "Primary enrollment")
    wait_for_text(page, "#period", "2000 to 2020")
    for country in DEFAULT_COUNTRIES:
        wait_for_text(page, "#trend .legend", country)
    check_default_insight(page)


def check_linked_charts(page):
    """Verify interactions between the donut, ranking, trend and level charts."""
    page.set_viewport_size({"width": 1366, "height": 768})

    click_pie_slice(page, 1)
    wait_for_text(page, "#ranking-title", "Rate Decline")
    click_pie_slice(page, 0)
    wait_for_text(page, "#ranking-title", "Rate Increase")

    click_last_bar(page, "ranking")
    wait_for_text(page, "#trend .legend", "Sierra Leone")
    wait_for_text(page, "#ranking-click-detail", "Sierra Leone")

    click_last_bar(page, "progress")
    wait_for_text(page, "#period", "Tertiary enrollment")

    check_reset(page)
    print("Donut -> ranking, ranking -> trend, level bar -> filter, and reset checks passed")


def check_filters(page):
    """Test the start year, indicator, ranking direction and final reset."""
    select_dropdown(page, "#start", "1970", search=True)
    wait_for_text(page, "#period", "1970 to")
    wait_for_text(page, "#trend-subtitle", "1970")

    select_dropdown(page, "#indicator", "Completion")
    wait_for_text(page, "#period", "completion")
    expect(page.locator("#distribution-title")).to_have_text(
        "Distribution of Countries by Completion Rate Change",
        timeout=30000,
    )
    expect(page.locator("#progress-title")).to_have_text(
        "Average Completion Rate Change by Education Level",
        timeout=30000,
    )

    select_dropdown(page, "#mode", "Largest decreases")
    expect(page.locator("#ranking-title")).to_have_text(
        "Top 10 Countries by Completion Rate Decline",
        timeout=30000,
    )

    check_reset(page)
    print("Live filter, linked-chart, and reset checks passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--exe", type=Path,
        help="Path to the Windows executable; omit to test Python source.",
    )
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)

    process, urls, logs = start_dashboard(args.exe)
    try:
        try:
            url = urls.get(timeout=120)
        except queue.Empty as exc:
            raise RuntimeError(
                "Dashboard did not report its URL. Recent output:\n"
                + "\n".join(logs[-30:])
            ) from exc

        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.environ.get("CHROMIUM_PATH") or None
            )
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))

            try:
                page.goto(url, wait_until="networkidle", timeout=120000)
                check_initial_dashboard(page)
                check_layout(page)
                check_linked_charts(page)
                check_filters(page)
                assert not errors, errors
                print("All browser checks passed. Inspect screenshots for readability.")
            except Exception:
                # Preserve the failing screen without masking the original error.
                try:
                    page.screenshot(path=str(OUTPUT / "failure.png"), timeout=5000)
                except Exception:
                    pass
                raise
            finally:
                browser.close()
    finally:
        stop_dashboard(process)


if __name__ == "__main__":
    main()
