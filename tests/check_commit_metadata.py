"""Check attribution on a Git revision range without running project code."""

import re
import subprocess
import sys

# Match tool identities, not people whose first name happens to be Claude.
_TOOL_NAME = re.compile(
    r"(?:claude(?: code| (?:opus|sonnet|haiku)(?: [\d.]+)?)?|(?:openai )?codex|"
    r"(?:github )?copilot(?: coding agent)?|cursor(?: agent)?|(?:google )?gemini(?: cli)?|devin(?: ai)?)"
    r"(?:\[bot\])?",
    re.IGNORECASE,
)
_TOOL_EMAIL = re.compile(
    r"noreply@anthropic\.com|codex@openai\.com|copilot@github\.com|(?:cursoragent|noreply)@cursor\.com|"
    r"(?:\d+\+)?(?:claude|codex|openai-codex|copilot|copilot-swe-agent|cursoragent|devin-ai-integration|gemini-code-assist)"
    r"(?:\[bot\])?@users\.noreply\.github\.com",
    re.IGNORECASE,
)
_SESSION = re.compile(
    r"^[ \t]*(?:claude|codex|copilot|cursor|gemini|devin)[- ]session(?:-id)?[ \t]*:|"
    r"https?://(?:claude\.ai/(?:code|chat)/|chatgpt\.com/codex/(?:tasks?|s)/|cursor\.com/agents/|app\.devin\.ai/sessions/)",
    re.IGNORECASE | re.MULTILINE,
)


def is_tool(identity: str) -> bool:
    name, _, email = identity.partition("<")
    return bool(_TOOL_NAME.fullmatch(name.strip()) or _TOOL_EMAIL.fullmatch(email.rstrip("> ")))


def violations(author: str, committer: str, message: str) -> list[str]:
    problems = []
    if is_tool(author):
        problems.append("AI author")
    if is_tool(committer):
        problems.append("AI committer")
    coauthors = re.findall(r"^[ \t]*co-authored-by[ \t]*:(.*)$", message, re.IGNORECASE | re.MULTILINE)
    if any(is_tool(coauthor.strip()) for coauthor in coauthors):
        problems.append("AI co-author")
    if _SESSION.search(message):
        problems.append("AI session metadata")
    return problems


def check_commits(revisions: str) -> int:
    # Raw identities bypass mailmap. NUL separates fields even in multiline messages.
    log = subprocess.check_output(  # noqa: S603
        ["git", "log", "-z", "--no-show-signature", "--format=%H%x00%an <%ae>%x00%cn <%ce>%x00%B",  # noqa: S607
         "--end-of-options", revisions, "--"],
    )
    fields = iter(log.decode(errors="replace").split("\0")[:-1])
    failed = False
    for sha, author, committer, message in zip(fields, fields, fields, fields, strict=True):
        problems = violations(author, committer, message)
        if problems:
            # Avoid echoing arbitrary commit text or session links into CI logs.
            sys.stderr.write(f"{sha[:12]}: {', '.join(problems)}\n")
            failed = True
    if failed:
        sys.stderr.write("Please amend the flagged commits. See Commit attribution in README.md.\n")
    return int(failed)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python tests/check_commit_metadata.py BASE..HEAD")
    sys.exit(check_commits(sys.argv[1]))
