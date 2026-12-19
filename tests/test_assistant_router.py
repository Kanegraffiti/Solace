import pytest

from solace.assistant_router import route_request


@pytest.mark.parametrize(
    ("user_text", "command"),
    [
        ("fix the grammar: i has notes", "grammar"),
        ("find the file named report.pdf", "file"),
        ("inspect my website project", "do"),
        ("make an Excel formula for totals", "excel"),
        ("explain Bash pipes", "ask"),
        ("terminal do git status project", "bash"),
        ("search my journal memories for Lagos", "search"),
    ],
)
def test_routes_known_work_to_deterministic_skills(user_text, command):
    route = route_request(user_text)
    assert route.kind == "deterministic"
    assert route.command == command


def test_unknown_request_requires_local_model():
    route = route_request("compare the themes in two fantasy novels")
    assert route.kind == "local_model"
    assert route.command is None


def test_empty_request_is_rejected():
    with pytest.raises(ValueError):
        route_request("  ")


@pytest.mark.parametrize(
    ("request_text", "command", "arguments"),
    [
        ("Search my journal for Lagos", "search", "Lagos"),
        ("Please find in my diary entries about Tayo", "search", "Tayo"),
        ("Recall my memories of the science fair", "search", "the science fair"),
        ("Look in my notes for how to find a workbook file", "search", "how to find a workbook file"),
        ("What did I write about WordPress Playground?", "search", "WordPress Playground"),
        ("Do I have notes about Ìbàdàn?", "search", "Ìbàdàn"),
        ("Show my weekly journal recap", "summarize", "week"),
        ("Please give me a recent monthly diary summary.", "summarize", "month"),
    ],
)
def test_routes_read_only_journal_requests(request_text, command, arguments):
    route = route_request(request_text)
    assert (route.kind, route.command, route.arguments) == ("deterministic", command, arguments)


def test_journal_search_with_missing_topic_asks_for_one():
    with pytest.raises(ValueError, match="What should I look for"):
        route_request("search my journal for ")


@pytest.mark.parametrize(
    "request_text",
    ["Delete my journal about Lagos", "Can I use a diary for this?", "Tell me about weekly journal recaps"],
)
def test_journal_keywords_alone_do_not_select_journal_handlers(request_text):
    assert route_request(request_text).kind == "local_model"
