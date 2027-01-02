import pytest

from tests.check_commit_metadata import violations

_HUMAN = "Claude Martin <claude.martin@example.org>"


@pytest.mark.parametrize(  # type: ignore[untyped-decorator]
    ("author", "committer", "message", "expected"),
    [
        (
            "Claude <noreply@anthropic.com>",
            "Claude <noreply@anthropic.com>",
            "fix: weekday ranges\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: example",
            ["AI author", "AI committer", "AI co-author", "AI session metadata"],
        ),
        ("Other <noreply@anthropic.com>", _HUMAN, "fix", ["AI author"]),
        (_HUMAN, "Codex <agent@example.org>", "fix", ["AI committer"]),
        (_HUMAN, _HUMAN, f"fix\n\nCo-authored-by: {_HUMAN}\nco-authored-by: Copilot <copilot@github.com>", ["AI co-author"]),
        (_HUMAN, _HUMAN, "See https://claude.ai/code/session_example", ["AI session metadata"]),
        (_HUMAN, _HUMAN, "https://chatgpt.com/codex/tasks/example", ["AI session metadata"]),
        (_HUMAN, _HUMAN, f"Document Claude and Codex settings\n\nCo-authored-by: {_HUMAN}", []),
        ("dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>", "GitHub <noreply@github.com>", "Update actions", []),
    ],
)
def test_commit_attribution(author: str, committer: str, message: str, expected: list[str]) -> None:
    assert violations(author, committer, message) == expected
