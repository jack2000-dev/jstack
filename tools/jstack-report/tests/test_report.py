"""What a report author and a client can observe: the files written, the text in them, and what gets blocked."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from pypdf import PdfReader

from jstack_report.analytics import analyze_telemetry, compute_kpis, load_timeline
from jstack_report.cli import main
from jstack_report.document import parse
from jstack_report.figures import ReportError, chart, flow

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture
def run(tmp_path, capsys):
    """Run the CLI with an empty client folder, so results never depend on this machine."""

    def _run(*args: str) -> tuple[int, str]:
        extra = [] if "--clients-dir" in args or args[0] == "init-format" else ["--clients-dir", str(tmp_path / "none")]
        code = main([*args, *extra])
        captured = capsys.readouterr()
        return code, captured.out + captured.err

    return _run


def pdf_text(path: Path) -> str:
    return " ".join(" ".join(page.extract_text() for page in PdfReader(path).pages).split())


def report(tmp_path: Path, body: str, **meta) -> Path:
    header = "\n".join(f"{k}: {json.dumps(v)}" for k, v in {"title": "T", **meta}.items())
    path = tmp_path / "report.md"
    path.write_text(f"---\n{header}\n---\n{body}\n", encoding="utf-8")
    return path


def incident(tmp_path: Path, **changes) -> Path:
    data = json.loads((EXAMPLES / "incident.json").read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "incident.json"
    path.write_text(json.dumps({k: v for k, v in data.items() if v is not None}), encoding="utf-8")
    return path


# --- analytics


def test_kpis_separate_customer_impact_from_time_to_close():
    kpis = compute_kpis(json.loads((EXAMPLES / "incident.json").read_text(encoding="utf-8")))
    assert (kpis.impact_min, kpis.total_duration_min) == (23.0, 37.0)
    assert (kpis.ttd_min, kpis.ttm_min, kpis.ttr_min) == (2.5, 20.5, 34.5)


def test_telemetry_totals():
    result = analyze_telemetry(EXAMPLES / "telemetry.csv")
    assert (result.total_requests, result.total_errors, result.peak_error_rate_pct) == (11610, 1555, 30.0)
    assert result.by_service[0].service == "checkout-api"


def test_timeline_rows_are_sorted_and_internal_unless_marked(tmp_path):
    path = tmp_path / "t.csv"
    path.write_text("timestamp,summary\n2026-01-01T00:05:00Z,later\n2026-01-01T00:01:00Z,first\n", encoding="utf-8")
    events = load_timeline(path, "2026-01-01T00:00:00Z")
    assert [(e.summary, e.delta_from_start_min, e.audience) for e in events] == [("first", 1.0, "internal"), ("later", 5.0, "internal")]


# --- client reports must not leak

LEAKS = {
    "password": "password=hunter2",
    "aws key": "key AKIAIOSFODNN7EXAMPLE",
    "url login": "postgres://admin:s3cret@db/prod",
    "private ip": "10.42.8.15",
    "public ip": "52.1.2.3",
    "internal host": "db01.prod.internal",
    "ec2 host": "ip-10-2-3-4",
    "bare server name": "on db01 today",
    "numbered host": "on pg-primary-01 today",
    "cloud endpoint": "shop.abc123.us-east-1.rds.amazonaws.com",
    "account id": "account 123456789012",
    "arn": "arn:aws:iam::123456789012:role/x",
    "ticket": "see OPS-4412",
    "email": "bob@example.com",
    "server path": "edited /etc/nginx/nginx.conf",
    "bold split": "pass**word**=hunter2",
    "table cell": "\n| a |\n| --- |\n| 10.0.0.1 |",
    "kpi": "\n```kpis\nHost | 10.0.0.1\n```",
    "flow box": "\n```flow\nApp -> db01.corp\n```",
    "chart mark": '\n```chart\nx: [a, b]\ny: [1, 2]\nmarks: [{x: a, label: "OPS-4412"}]\n```',
    "link target": "[status](http://wiki.corp/page)",
    "code": "\n```\nTraceback (most recent call last):\n```",
}


@pytest.mark.parametrize("text", LEAKS.values(), ids=LEAKS.keys())
def test_external_report_with_a_leak_is_blocked_and_writes_nothing(tmp_path, run, text):
    source = report(tmp_path, text)
    code, output = run("build", str(source), "--out", str(tmp_path / "out.pdf"), "--format", "both")
    assert code == 3 and "Blocked" in output
    assert not (tmp_path / "out.pdf").exists() and not (tmp_path / "out.md").exists()


def test_leak_in_header_is_blocked(tmp_path, run):
    assert run("build", str(report(tmp_path, "ok", title="Outage on db01.prod.internal")))[0] == 3
    assert run("build", str(report(tmp_path, "ok", summary="ask bob@example.com")))[0] == 3


def test_ordinary_client_prose_is_not_blocked(tmp_path, run):
    text = (
        "On 2026-12-20 at 14:05 UTC, 18.4% of 1,250,000 requests failed. We use TLS 1.3, SHA-256, and UTF-8. "
        "We moved from PostgreSQL 16.4 to 17.2 in us-east-1. Your password policy is unchanged. See https://example.com/status."
    )
    code, output = run("build", str(report(tmp_path, text)))
    assert code == 0, output


def test_author_can_allow_an_exact_item_but_never_a_secret(tmp_path, run):
    ok = report(tmp_path, "Contact help@acme.com", allow=["help@acme.com"])
    assert run("build", str(ok))[0] == 0
    secret = report(tmp_path, "AKIAIOSFODNN7EXAMPLE", allow=["AKIAIOSFODNN7EXAMPLE"])
    code, output = run("build", str(secret))
    assert code == 3 and "AKIAIOSFODNN7EXAMPLE" not in output


def test_block_message_never_repeats_a_secret(tmp_path, run):
    secrets = ("AKIAIOSFODNN7EXAMPLE", "hunter2-long-value", "s3cret", "ghp_abcdefghij0123456789xyz")
    text = f"see OPS-4412 key {secrets[0]}, password={secrets[1]}, postgres://admin:{secrets[2]}@db01/x and {secrets[3]} on 10.0.0.1"
    code, output = run("build", str(report(tmp_path, text)))
    assert code == 3 and "OPS-4412" in output and "10.0.0.1" in output
    assert not [s for s in secrets if s in output]
    code, output = run("build", str(report(tmp_path, "password=hunOPS-4412xyz")))
    assert code == 3 and "4412" not in output and "xyz" not in output


def test_internal_report_allows_hosts_but_not_secrets(tmp_path, run):
    assert run("build", str(report(tmp_path, "db01.prod.internal 10.0.0.1", audience="internal")))[0] == 0
    assert run("build", str(report(tmp_path, "password=hunter2", audience="internal")))[0] == 3


def test_other_clients_and_never_list_are_blocked(tmp_path, run):
    clients = tmp_path / "clients"
    for name in ("acme", "blue-harbor"):
        (clients / name).mkdir(parents=True)
    (clients / "acme" / "memory.md").write_text(
        "## Contacts\n- Dana Reyes\n\n## Never in reports\n<!-- - Example Person -->\n- Alice Smith\n- Project Falcon\n\n## Decisions\n- none\n", encoding="utf-8")
    flags = ("--clients-dir", str(clients))
    for text in ("Same fault as Blue Harbor", "alice smith ran it", "part of project falcon"):
        assert run("build", str(report(tmp_path, text, client="Acme")), *flags)[0] == 3, text
    assert run("build", str(report(tmp_path, "Dana Reyes at Acme approved it", client="Acme")), *flags)[0] == 0


def test_incident_without_client_text_is_refused_not_filled_from_internal(tmp_path, run):
    path = incident(tmp_path, external_root_cause=None, prevention_commitments=None)
    code, output = run("generate", "--incident", str(path), "--audience", "external", "--out-dir", str(tmp_path / "out"))
    assert code == 2 and "external_root_cause" in output and "prevention_commitments" in output
    assert not (tmp_path / "out").exists()


def test_incident_external_report_shows_only_client_content(tmp_path, run):
    code, output = run(
        "generate", "--incident", str(EXAMPLES / "incident.json"), "--timeline", str(EXAMPLES / "timeline.csv"),
        "--telemetry", str(EXAMPLES / "telemetry.csv"), "--audience", "both", "--format", "both", "--out-dir", str(tmp_path))
    assert code == 0, output
    client = pdf_text(tmp_path / "inc-2026-042-rca-external.pdf")
    for expected in ("Checkout errors on 20 December 2026", "23 min", "Database connections used up", "missing database index"):
        assert expected in client
    for hidden in ("checkout-api", "orders-db", "PgBouncer", "v2.19", "commander", "db-infra", "Seq Scan", "got lucky"):
        assert hidden not in client
    internal = pdf_text(tmp_path / "inc-2026-042-rca-internal.pdf")
    for expected in ("Where we got lucky", "pg-primary-01.prod.internal", "db-infra", "Time to detect"):
        assert expected in internal


def test_custom_format_sets_sections_and_patterns(tmp_path, run):
    args = ("generate", "--template", str(EXAMPLES / "custom-client-format.json"), "--audience", "external", "--out-dir", str(tmp_path))
    assert run(*args, "--incident", str(EXAMPLES / "incident.json"))[0] == 0
    text = pdf_text(tmp_path / "inc-2026-042-rca-external.pdf")
    assert "Actions to prevent recurrence" in text and "How we fixed it" not in text
    assert run(*args, "--incident", str(incident(tmp_path, customer_impact="page PD-7")))[0] == 3


def test_init_format_output_is_usable(tmp_path, run):
    fmt = tmp_path / "f.json"
    assert run("init-format", "--name", "x", "--audience", "external", "--out", str(fmt))[0] == 0
    assert run("generate", "--incident", str(EXAMPLES / "incident.json"), "--template", str(fmt), "--audience", "external", "--out-dir", str(tmp_path))[0] == 0


# --- layout


def test_example_report_has_no_raw_markup_in_pdf(tmp_path, run):
    code, _ = run("build", str(EXAMPLES / "health-check.md"), "--out", str(tmp_path / "h.pdf"), "--preview")
    text = pdf_text(tmp_path / "h.pdf")
    assert code == 0 and (tmp_path / "h-p1.png").exists()
    assert not any(mark in text for mark in ("##", "**", "```", "->", "| "))
    for expected in ("99.98%", "Search cache", "Agreed limit 300 ms", "Test a full restore", "$115"):
        assert expected in text


def test_report_text_cannot_run_as_typst(tmp_path, run):
    assert run("build", str(report(tmp_path, "#panic(1) $x$ @ref <b> \\ // end")))[0] == 0
    assert "#panic(1) $x$ @ref <b>" in pdf_text(tmp_path / "report.pdf")


def test_markdown_output_keeps_figures_readable(tmp_path, run):
    source = report(tmp_path, "```flow\nA -> B: fast\n```\n\n```kpis\nUptime | 99%\n```")
    assert run("build", str(source), "--format", "md")[0] == 2, "must not overwrite its own source"
    assert run("build", str(source), "--format", "md", "--out", str(tmp_path / "o.md"))[0] == 0
    text = (tmp_path / "o.md").read_text(encoding="utf-8")
    assert "```mermaid" in text and "-->|fast|" in text and "| Uptime | 99% |" in text


def test_local_image_and_logo_are_embedded(tmp_path, run):
    run("build", str(EXAMPLES / "health-check.md"), "--out", str(tmp_path / "h.pdf"), "--preview")
    shutil.copy(tmp_path / "h-p1.png", tmp_path / "logo.png")
    assert run("build", str(report(tmp_path, "![Screen](logo.png)", logo="logo.png")))[0] == 0
    assert len(PdfReader(tmp_path / "report.pdf").pages[0].images) >= 1


@pytest.mark.parametrize("source, hint", [
    ("no header", "header"),
    ("---\nclient: x\n---\n", "title"),
    ("---\ntitle: T\ncolour: red\n---\n", "colour"),
    ("---\ntitle: T\n---\n```kpis\na | b | c | purple\n```", "purple"),
    ("---\ntitle: T\n---\n```chart\nx: [a]\ny: [1, 2]\n```", "2 values for 1"),
    ("---\ntitle: T\n---\n```chart\ndata: gone.csv\nx: a\ny: b\n```", "not found"),
    ("---\ntitle: T\n---\n```chart\nx: [a]\ny: [1]\nmarks: [{x: z}]\n```", "not on the x axis"),
])
def test_mistakes_name_what_to_change(tmp_path, source, hint):
    with pytest.raises(ReportError, match=hint):
        parse(source, tmp_path)


def lines(figure, color="accent"):
    return [i for i in figure["items"] if i["k"] == "line" and i["color"] == color]


def test_chart_breaks_the_line_at_missing_data():
    figure = chart({"x": ["a", "b", "c", "d", "e"], "y": [1, 2, None, 3, 4]}, Path("."))
    assert [len(i["pts"]) for i in lines(figure)] == [2, 2]


def test_chart_places_uneven_times_by_time_not_by_position():
    figure = chart({"x": ["2026-01-01T00:00Z", "2026-01-01T00:10Z", "2026-01-01T01:40Z"], "y": [1, 1, 1]}, Path("."))
    a, b, c = (p[0] for p in lines(figure)[0]["pts"])
    assert (b - a) / (c - a) == pytest.approx(0.1)


def test_chart_keeps_a_single_spike_when_thinning():
    values = [1.0] * 5000
    values[3217] = 99.0
    points = lines(chart({"x": list(range(5000)), "y": values}, Path(".")))[0]["pts"]
    assert len(points) <= 401
    assert min(p[1] for p in points) < min(p[1] for p in points[:5]) - 50


def test_chart_handles_negative_and_flat_values():
    for values in ([-5, 3, -1], [0, 0, 0]):
        for kind in ("line", "bar"):
            figure = chart({"type": kind, "x": ["a", "b", "c"], "y": values}, Path("."))
            assert all(0 <= i["y"] <= figure["h"] for i in figure["items"] if i["k"] == "rect")


def boxes(figure):
    return [i for i in figure["items"] if i["k"] == "rect"]


@pytest.mark.parametrize("body", [
    "A -> B -> C -> A",
    "A -> A",
    "A -> B\nA -> C\nB -> D\nC -> D\nA -> D: direct",
    "Only one box",
    "A -> B -> C -> D -> E -> F -> G\nG -> B: retry",
    "Hub -> S1\nHub -> S2\nHub -> S3\nHub -> S4\nHub -> S5\nHub -> S6",
])
def test_flow_boxes_never_overlap_or_leave_the_page(body):
    figure = flow(body)
    placed = boxes(figure)
    for i, a in enumerate(placed):
        assert a["x"] >= -0.01 and a["x"] + a["w"] <= figure["w"] + 0.01
        assert a["y"] >= -0.01 and a["y"] + a["h"] <= figure["h"] + 0.01
        for b in placed[i + 1:]:
            assert a["x"] + a["w"] <= b["x"] or b["x"] + b["w"] <= a["x"] or a["y"] + a["h"] <= b["y"] or b["y"] + b["h"] <= a["y"]
    for item in figure["items"]:
        if item["k"] == "line":
            assert all(-0.01 <= x <= figure["w"] + 0.01 for x, _ in item["pts"])
