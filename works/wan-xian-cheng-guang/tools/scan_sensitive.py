#!/usr/bin/env python3
"""Local-only sensitive-information gate for the manga production repo.

WHAT IT DOES
  * Scans text-like files (Markdown, scripts, JSON, YAML, SRT/VTT, ...) for
    likely credentials, private network addresses, email addresses, Feishu /
    internal domains, local absolute paths, OS usernames/hostnames and terms
    from an optional private local denylist (real names, handles, domains).
  * Prints a report with REDACTED matches (file / line / rule / severity only).
  * Returns 0 = clean, 1 = findings at/above the gate, 2 = usage/config error.

WHAT IT DOES NOT DO
  * It does not call the network, modify scanned files, inspect images, or
    prove that a document is safe. It is a deterministic first-pass gate.
  * It contains NO real credentials, names, handles, domains or usernames.
    Organisation-specific names/accounts belong in a private denylist kept
    OUTSIDE the deliverable tree; pass it with --denylist or the environment
    variable MANGA_SENSITIVE_DENYLIST.

EXAMPLES
  python tools/scan_sensitive.py ../01_research ../03_art/style_pilot.md \
      --denylist "$env:TEMP/manga_editor_private/denylist.json" \
      --require-denylist

  python tools/scan_sensitive.py path/to/script.md --fail-on critical
"""
from __future__ import annotations

import argparse
import codecs
import getpass
import ipaddress
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

# ---------------------------------------------------------------------------
# Configuration (patterns only -- never place actual sensitive values here)
# ---------------------------------------------------------------------------

SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}
SEVERITY_ORDER = ("critical", "high", "medium", "low")
ENV_DENYLIST = "MANGA_SENSITIVE_DENYLIST"

TEXT_EXTENSIONS = {
    ".md", ".markdown", ".mdx", ".txt", ".rst", ".adoc", ".text", ".log",
    ".py", ".pyw", ".pyi", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx",
    ".json", ".jsonl", ".ndjson", ".json5", ".yaml", ".yml", ".toml",
    ".ini", ".cfg", ".conf", ".properties", ".env", ".xml", ".html", ".htm",
    ".css", ".scss", ".sass", ".less", ".svg", ".srt", ".vtt", ".ass",
    ".ssa", ".sub", ".csv", ".tsv", ".sh", ".bash", ".zsh", ".fish", ".ps1",
    ".psm1", ".psd1", ".bat", ".cmd", ".sql", ".graphql", ".gql", ".tf",
    ".hcl", ".lock", ".gradle", ".kt", ".kts", ".java", ".c", ".h", ".cpp",
    ".hpp", ".cs", ".go", ".rs", ".rb", ".php", ".lua", ".pl", ".r", ".tex",
    ".bib", ".gitignore", ".gitattributes", ".editorconfig", ".dockerignore",
}
TEXT_BASENAMES = {
    "dockerfile", "containerfile", "makefile", "license", "licence", "readme",
    "changelog", "notice", "authors", ".env", ".npmrc", ".pypirc", ".netrc",
}
DEFAULT_EXCLUDE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox",
}
DEFAULT_MAX_FILE_MB = 20.0


@dataclass(frozen=True)
class RegexRule:
    category: str
    rule: str
    severity: str
    pattern: re.Pattern[str]


@dataclass(frozen=True)
class PrivateTerm:
    index: int
    bucket: str
    severity: str
    regex: re.Pattern[str]


@dataclass
class Finding:
    path: str
    line: int
    column: int
    severity: str
    category: str
    rule: str
    count: int = 1

    @property
    def key(self) -> tuple[str, int, str, str, str]:
        return (self.path, self.line, self.severity, self.category, self.rule)


# ---------------------------------------------------------------------------
# Built-in rules
# ---------------------------------------------------------------------------

KNOWN_SECRET_RULES: list[RegexRule] = [
    RegexRule("cloud_api_key", "api_key_prefix", "critical", re.compile(
        r"(?<![A-Za-z0-9_-])sk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{16,}")),
    RegexRule("github_token", "github_classic_or_granular", "critical", re.compile(
        r"(?<![A-Za-z0-9_])(?:(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,})")),
    RegexRule("feishu_app_credential", "feishu_app_id_prefix", "critical", re.compile(
        r"(?<![A-Za-z0-9])cli_[a-z0-9]{12,}")),
    RegexRule("slack_token", "slack_token_prefix", "critical", re.compile(
        r"(?<![A-Za-z0-9])xox[baprs]-[A-Za-z0-9-]{12,}")),
    RegexRule("aws_access_key_id", "aws_access_key_prefix", "critical", re.compile(
        r"(?<![A-Z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![A-Z0-9])")),
    RegexRule("google_api_key", "google_api_prefix", "critical", re.compile(
        r"(?<![A-Za-z0-9_-])AIza[0-9A-Za-z_-]{30,}")),
    RegexRule("jwt", "jwt_three_segment", "critical", re.compile(
        r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    RegexRule("private_key_block", "pem_private_key_header", "critical", re.compile(
        r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----")),
    RegexRule("auth_header", "bearer_token_literal", "critical", re.compile(
        r"(?i)\bBearer\s+(?P<tok>[A-Za-z0-9._~+/=-]{20,})")),
    RegexRule("auth_header", "basic_auth_base64_literal", "critical", re.compile(
        r"(?i)\bAuthorization\s*[:=]\s*[\"']?Basic\s+[A-Za-z0-9+/=]{16,}")),
    RegexRule("credential_in_url", "url_userinfo", "high", re.compile(
        r"(?i)\b[a-z][a-z0-9+.-]{1,20}://[^\s/:@]+:[^\s/@]+@[^\s]+")),
]

EMAIL_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
FEISHU_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9-])(?:[a-z0-9-]+\.)*(?:feishu\.cn|feishu\.net|feishu\.com|feishucdn\.com|larkoffice\.com|larksuite\.com|larksuitecdn\.com|feishuhk\.com)(?![A-Za-z0-9-])")
INTERNAL_DOMAIN_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9.-])(?:[a-z0-9-]+\.)+(?:internal|intranet|corp|lan|local|home\.arpa)(?![A-Za-z0-9-])")
IPV4_CANDIDATE_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")

WIN_ABS_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s'\"`<>|\r\n]+")
UNC_PATH_RE = re.compile(r"(?<![\\])\\\\[A-Za-z0-9._-]+\\[A-Za-z0-9.$_-]+")
POSIX_HOME_RE = re.compile(
    r"(?<![\w/])/(?:Users|home|root)/[A-Za-z0-9._-]+(?:/[^\s'\"`<>|)\]]+)?")

# Generic "name = value" credential assignments. Values are filtered below
# to avoid flagging placeholders, env references and ordinary prose.
ASSIGNMENT_NAME = (
    r"(?:api[_-]?key|apikey|access[_-]?key|secret[_-]?access[_-]?key|"
    r"access[_-]?token|auth[_-]?token|bearer[_-]?token|refresh[_-]?token|"
    r"tenant[_-]?access[_-]?token|user[_-]?access[_-]?token|"
    r"app[_-]?secret(?:[_-]?key)?|client[_-]?secret|secret[_-]?key|"
    r"private[_-]?key|encryption[_-]?key|signing[_-]?key|master[_-]?key|"
    r"password|passwd|passphrase|pwd|token|secret)"
)
ASSIGNMENT_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9])(?P<name>[A-Za-z0-9_.-]*" + ASSIGNMENT_NAME +
    r")[\"']?\s*(?P<op>:=|=>|=|:)\s*"
    r"(?P<val>\"[^\"\r\n]{4,}\"|'[^'\r\n]{4,}'|[^\s\"'`,;#]{4,})")
ZH_ASSIGN_RE = re.compile(
    r"(?P<name>密码|口令|通行码|令牌|密钥|私钥|应用密钥|访问令牌|用户名|账号|账户)"
    r"\s*(?:是|为)?\s*[:：=]\s*(?P<val>[^\s，。；;、）】<>]{4,})")
PLACEHOLDER_EXACT = {
    "null", "none", "nil", "true", "false", "undefined", "required", "optional",
    "redacted", "placeholder", "example", "changeme", "change_me", "change-me",
    "default", "auto", "string", "str", "int", "bool", "boolean", "number",
    "integer", "object", "array", "env", "config", "secret", "token",
    "password", "passwd", "pwd", "getenv", "environ", "input", "bearer",
    "basic", "value", "dummy", "sample", "mock", "fake", "todo", "tbd",
}


def _is_placeholder(value: str) -> bool:
    raw = value.strip().strip("\"'")
    low = raw.lower()
    if len(raw) < 4:
        return True
    if raw[0] in "$<{%" or raw.endswith(("(", ".", "[", ",")):
        return True
    if any(mark in raw for mark in ("${", "{{", "<%", "%(", "}}", "}}")):
        return True
    if re.fullmatch(r"[*xX._-]+", raw):
        return True
    if low in PLACEHOLDER_EXACT:
        return True
    if low.startswith(("your", "example", "placeholder", "changeme", "change_me",
                       "change-me", "redacted", "dummy", "sample", "mock", "fake",
                       "not-a-real", "not_a_real", "replace-me", "replace_me")):
        return True
    if any(fragment in low for fragment in (
            "your_", "your-", "placeholder", "redacted", "example", "changeme",
            "change_me", "change-me", "insert_", "insert-", "replace_me",
            "replace-me", "dummy", "sample", "mock", "fake", "not_a_real",
            "not-a-real", "xxxx", "todo", "os.getenv", "getenv(", "process.env",
            "os.environ", "system.getenv", "config.", "settings.")):
        return True
    if raw.startswith(("%", "&")) and raw.endswith(("%", ";")):
        return True
    # Function/method calls (input(), os.getenv(...), vault.get_secret()) are
    # references/computations, not literal secrets.
    if re.match(r"^[A-Za-z_][A-Za-z0-9_.]*\(", raw):
        return True
    return False


# ---------------------------------------------------------------------------
# Local private denylist (never bundled with this tool)
# ---------------------------------------------------------------------------

def _compile_private_term(index: int, item: object, is_text_file: bool = False) -> PrivateTerm:
    if isinstance(item, str):
        value = item.strip()
        if not value:
            raise ValueError(f"empty denylist term #{index}")
        mode = "word" if value.isascii() else "cs"
        bucket, severity = "other", "high"
    elif isinstance(item, dict):
        value = str(item.get("value", ""))
        if not value.strip():
            raise ValueError(f"denylist term #{index} needs non-empty 'value'")
        mode = str(item.get("mode", "ci")).lower()
        bucket = re.sub(r"[^a-z0-9_]+", "_", str(item.get("bucket", "other")).lower()).strip("_") or "other"
        severity = str(item.get("severity", "high")).lower()
        if severity not in SEVERITY_RANK:
            raise ValueError(f"denylist term #{index} has invalid severity")
    else:
        raise ValueError(f"denylist term #{index} must be a string or object")
    if mode == "regex":
        try:
            compiled = re.compile(value)
        except re.error as exc:
            raise ValueError(f"denylist term #{index} bad regex: {exc}") from exc
    elif mode in ("ci", "cs", "word"):
        escaped = re.escape(value)
        if mode == "word" or (is_text_file and value.isascii()):
            escaped = r"(?<![A-Za-z0-9])" + escaped + r"(?![A-Za-z0-9])"
        flags = re.IGNORECASE if mode in ("ci", "word") else 0
        compiled = re.compile(escaped, flags)
    else:
        raise ValueError(f"denylist term #{index} has invalid mode")
    return PrivateTerm(index=index, bucket=bucket, severity=severity, regex=compiled)


def load_private_denylist(path: Path) -> list[PrivateTerm]:
    text = path.read_text(encoding="utf-8-sig")
    stripped = text.strip()
    if not stripped:
        return []
    terms: list[PrivateTerm] = []
    if stripped[0] in "[{":
        data = json.loads(stripped)
        items = data.get("terms", []) if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise ValueError("denylist JSON must be a list or {\"terms\": [...]}")
        for i, item in enumerate(items, 1):
            terms.append(_compile_private_term(i, item))
    else:
        idx = 0
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            idx += 1
            terms.append(_compile_private_term(idx, line, is_text_file=True))
    if not terms:
        raise ValueError("denylist contains no usable terms")
    if len(terms) > 5000:
        raise ValueError("denylist is unreasonably large (>5000 terms)")
    return terms


# ---------------------------------------------------------------------------
# Discovery / reading (text only; never images or other binaries)
# ---------------------------------------------------------------------------

def is_text_candidate(path: Path) -> bool:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if suffix in TEXT_EXTENSIONS:
        return True
    if name in TEXT_BASENAMES or name.startswith(".env."):
        return True
    return False


def discover_files(targets: Iterable[str], cwd: Path, exclude_dirs: set[str],
                   max_file_mb: float) -> tuple[list[Path], list[str]]:
    files: list[Path] = []
    skipped: list[str] = []
    max_bytes = int(max_file_mb * 1024 * 1024)
    seen: set[Path] = set()
    self_path = Path(__file__).resolve()

    def add(path: Path) -> None:
        try:
            resolved = path.resolve()
        except OSError:
            skipped.append(f"{path.name}: unreadable path")
            return
        if resolved == self_path:
            return
        if resolved in seen:
            return
        seen.add(resolved)
        if not is_text_candidate(resolved):
            skipped.append(f"{path.name}: non-text type skipped")
            return
        try:
            size = resolved.stat().st_size
        except OSError as exc:
            skipped.append(f"{path.name}: unreadable ({exc.__class__.__name__})")
            return
        if size > max_bytes:
            skipped.append(f"{path.name}: larger than {max_file_mb:g} MiB skipped")
            return
        files.append(resolved)

    for raw in targets:
        target = Path(raw)
        if not target.is_absolute():
            target = (cwd / target)
        if not target.exists():
            raise FileNotFoundError(f"target does not exist: {raw}")
        if target.is_file():
            add(target)
            continue
        for root, dirs, names in os.walk(target):
            dirs[:] = sorted(d for d in dirs if d not in exclude_dirs)
            for name in sorted(names):
                add(Path(root) / name)
    return sorted(files, key=lambda p: str(p).lower()), skipped


def decode_text(data: bytes) -> Optional[str]:
    if not data:
        return ""
    try:
        if data.startswith(codecs.BOM_UTF8):
            return data.decode("utf-8-sig")
        if data.startswith(codecs.BOM_UTF16_LE) or data.startswith(codecs.BOM_UTF16_BE):
            return data.decode("utf-16")
        sample = data[:4096]
        if b"\x00" in sample:
            return None  # binary-looking content, even if extension lies
        return data.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return data.decode("gb18030")
        except UnicodeDecodeError:
            return None


def display_path(path: Path, cwd: Path) -> str:
    """Never expose the operator's absolute home path in the report."""
    try:
        return path.resolve().relative_to(cwd.resolve()).as_posix()
    except (ValueError, OSError):
        parts = path.resolve().parts
        return "<external>/" + "/".join(parts[-2:]) if len(parts) >= 2 else path.name


# ---------------------------------------------------------------------------
# Detection helpers
# ---------------------------------------------------------------------------

def local_identity_terms() -> list[tuple[str, str, re.Pattern[str]]]:
    """Derive local account/host tokens at runtime; never hard-code a user."""
    terms: list[tuple[str, str, re.Pattern[str]]] = []
    seen: set[str] = set()
    raw_values: list[str] = []
    for env_name in ("USERNAME", "USER", "LOGNAME"):
        val = os.environ.get(env_name)
        if val:
            raw_values.append(val)
    try:
        raw_values.append(getpass.getuser())
    except Exception:
        pass
    try:
        home_name = Path.home().name
        if home_name:
            raw_values.append(home_name)
    except Exception:
        pass
    for val in raw_values:
        candidates = {val}
        for part in re.split(r"[.\\/@_-]+", val):
            if len(part) >= 4:
                candidates.add(part)
        for candidate in candidates:
            c = candidate.strip()
            if len(c) < 4 or c.lower() in {"user", "admin", "root", "runner", "ubuntu"}:
                continue
            low = c.lower()
            if low in seen:
                continue
            seen.add(low)
            pat = re.compile(r"(?i)(?<![A-Za-z0-9])" + re.escape(c) + r"(?![A-Za-z0-9])")
            terms.append(("local_username", "os_account_name", pat))
    host_vals = [os.environ.get(n, "") for n in ("COMPUTERNAME", "HOSTNAME")]
    for val in host_vals:
        h = val.strip()
        if len(h) < 5 or h.lower() in {"localhost"}:
            continue
        low = h.lower()
        if low in seen:
            continue
        seen.add(low)
        terms.append(("local_hostname", "os_hostname", re.compile(
            r"(?i)(?<![A-Za-z0-9])" + re.escape(h) + r"(?![A-Za-z0-9])")))
    return terms


def scan_text(text: str, rel_path: str, rules: list[RegexRule],
              private_terms: list[PrivateTerm]) -> list[Finding]:
    findings: list[Finding] = []

    def add(line_no: int, col: int, severity: str, category: str, rule: str) -> None:
        findings.append(Finding(rel_path, line_no, col + 1, severity, category, rule))

    identity_rules = local_identity_terms()
    for line_no, line in enumerate(text.splitlines(), 1):
        for rule in rules:
            for m in rule.pattern.finditer(line):
                if rule.category == "auth_header":
                    tok = m.groupdict().get("tok")
                    if tok is not None and _is_placeholder(tok):
                        continue
                add(line_no, m.start(), rule.severity, rule.category, rule.rule)

        for m in EMAIL_RE.finditer(line):
            add(line_no, m.start(), "high", "email_address", "email_literal")
        for m in FEISHU_RE.finditer(line):
            add(line_no, m.start(), "high", "feishu_or_lark_domain", "feishu_domain")
        for m in INTERNAL_DOMAIN_RE.finditer(line):
            # Do not double-count a Feishu/internal domain already covered above.
            if FEISHU_RE.fullmatch(m.group(0)):
                continue
            add(line_no, m.start(), "high", "internal_or_private_domain", "private_tld")
        for m in IPV4_CANDIDATE_RE.finditer(line):
            try:
                ip = ipaddress.IPv4Address(m.group(0))
            except ValueError:
                continue
            if ip.is_global or ip.is_unspecified or ip.is_multicast:
                continue
            add(line_no, m.start(), "high", "internal_or_nonpublic_ip", "ipv4_non_global")

        for regex, category, rule_name in (
            (WIN_ABS_RE, "local_absolute_path", "windows_drive_path"),
            (UNC_PATH_RE, "local_absolute_path", "unc_network_path"),
            (POSIX_HOME_RE, "local_absolute_path", "posix_user_home_path"),
        ):
            for m in regex.finditer(line):
                add(line_no, m.start(), "medium", category, rule_name)

        for category, rule_name, pat in identity_rules:
            for m in pat.finditer(line):
                add(line_no, m.start(), "medium", category, rule_name)

        for m in ASSIGNMENT_RE.finditer(line):
            val = m.group("val")
            if not _is_placeholder(val):
                add(line_no, m.start("val"), "critical", "credential_assignment", "inline_secret_value")
        for m in ZH_ASSIGN_RE.finditer(line):
            name = m.group("name")
            val = m.group("val")
            if _is_placeholder(val):
                continue
            if name in {"用户名", "账号", "账户"}:
                add(line_no, m.start("val"), "high", "account_identifier_assignment", "inline_account_value")
            else:
                add(line_no, m.start("val"), "critical", "credential_assignment", "inline_zh_secret_value")

        for term in private_terms:
            for m in term.regex.finditer(line):
                if m.start() == m.end():
                    continue
                add(line_no, m.start(), term.severity, "private_denylist:" + term.bucket,
                    f"denylist[{term.index:02d}]")

    # Merge equal findings on the same line/rule (e.g. the same name twice).
    merged: dict[tuple[str, int, str, str, str], Finding] = {}
    for f in findings:
        k = f.key
        if k in merged:
            merged[k].count += 1
        else:
            merged[k] = f
    return sorted(merged.values(), key=lambda f: (f.path, f.line, f.column, -SEVERITY_RANK[f.severity], f.category))


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="scan_sensitive.py",
        description="Local-only leak gate for manga text deliverables (no network; no file changes).",
        epilog=("Exit codes: 0 = clean at gate threshold; 1 = findings at/above threshold; "
                "2 = usage/config/read error. Without a private denylist, names/accounts "
                "cannot be considered checked; use --require-denylist for final sign-off."),
    )
    p.add_argument("paths", nargs="+", help="Files and/or directories to scan (images/binaries are skipped)")
    p.add_argument("--denylist", metavar="PATH",
                   help="Local-only JSON/TXT list of real names, accounts and internal domains; keep outside repo")
    p.add_argument("--require-denylist", action="store_true",
                   help="Return exit 2 unless a usable private denylist is loaded")
    p.add_argument("--fail-on", choices=("critical", "high", "medium", "low", "none"), default="medium",
                   help="Lowest severity that fails the gate (default: medium)")
    p.add_argument("--exclude-dir", action="append", default=[], metavar="NAME",
                   help="Extra directory name to skip (repeatable); common dependency/cache dirs are skipped by default")
    p.add_argument("--max-file-mb", type=float, default=DEFAULT_MAX_FILE_MB,
                   help=f"Skip text files larger than this many MiB (default: {DEFAULT_MAX_FILE_MB:g})")
    p.add_argument("--quiet", action="store_true", help="Only print summary/findings, not skipped-file notes")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = build_parser().parse_args(argv)
    cwd = Path.cwd()

    if args.max_file_mb <= 0:
        print("ERROR: --max-file-mb must be positive", file=sys.stderr)
        return 2

    denylist_path = args.denylist or os.environ.get(ENV_DENYLIST)
    private_terms: list[PrivateTerm] = []
    if denylist_path:
        try:
            private_terms = load_private_denylist(Path(denylist_path))
        except Exception as exc:
            # Do not echo the path (it may contain a username); exception text
            # from parsing is safe and contains no term values.
            print(f"ERROR: private denylist could not be loaded: {exc}", file=sys.stderr)
            return 2
    elif args.require_denylist:
        print("ERROR: --require-denylist set but no --denylist / MANGA_SENSITIVE_DENYLIST provided", file=sys.stderr)
        return 2

    try:
        files, skipped = discover_files(
            args.paths, cwd, DEFAULT_EXCLUDE_DIRS | set(args.exclude_dir), args.max_file_mb)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if not files:
        print("ERROR: no text-like files found to scan", file=sys.stderr)
        return 2

    rules = KNOWN_SECRET_RULES
    all_findings: list[Finding] = []
    unreadable: list[str] = []
    scanned: list[str] = []
    for path in files:
        rel = display_path(path, cwd)
        try:
            data = path.read_bytes()
        except OSError as exc:
            unreadable.append(f"{rel}: {exc.__class__.__name__}")
            continue
        text = decode_text(data)
        if text is None:
            skipped.append(f"{rel}: binary/undecodable, skipped")
            continue
        scanned.append(rel)
        all_findings.extend(scan_text(text, rel, rules, private_terms))

    print("=" * 78)
    print("MANGA LOCAL SENSITIVE-INFORMATION SCAN  (report values are redacted)")
    print("=" * 78)
    shown_roots = []
    for raw in args.paths:
        p = Path(raw)
        if not p.is_absolute():
            p = cwd / p
        shown_roots.append(display_path(p, cwd) if p.is_file() else display_path(p, cwd))
    print("Targets          : " + ", ".join(shown_roots))
    print(f"Files scanned    : {len(scanned)}")
    print(f"Files skipped    : {len(skipped) + len(unreadable)}")
    print(f"Private denylist : {'loaded ' + str(len(private_terms)) + ' terms' if private_terms else 'NOT LOADED - real names/accounts unchecked'}")
    print(f"Gate threshold   : {args.fail_on}")
    if not private_terms and not args.quiet:
        print("WARNING          : no local private denylist was loaded; use --denylist or "
              f"{ENV_DENYLIST} before signing off.")
    if not args.quiet and (skipped or unreadable):
        print("Notes:")
        for note in skipped + unreadable:
            print("  - " + note)

    counts_sev = {s: 0 for s in SEVERITY_ORDER}
    counts_cat: dict[str, int] = {}
    for f in all_findings:
        counts_sev[f.severity] += f.count
        counts_cat[f.category] = counts_cat.get(f.category, 0) + f.count

    print("-" * 78)
    if not all_findings:
        print("FINDINGS: NONE")
    else:
        print(f"FINDINGS: {sum(f.count for f in all_findings)} occurrence(s) in {len(set(f.path for f in all_findings))} file(s)")
        for f in all_findings:
            suffix = f" x{f.count}" if f.count > 1 else ""
            print(f"[{f.severity.upper():8}] {f.category:34} {f.path}:{f.line}:{f.column}  ({f.rule}{suffix})  <redacted>")
    print("-" * 78)
    print("By severity      : " + ", ".join(f"{s}={counts_sev[s]}" for s in SEVERITY_ORDER))
    if counts_cat:
        print("By category      : " + ", ".join(f"{k}={v}" for k, v in sorted(counts_cat.items())))

    if args.fail_on == "none":
        gate_failed = False
        threshold_rank = 99
    else:
        threshold_rank = SEVERITY_RANK[args.fail_on]
        gate_failed = any(SEVERITY_RANK[f.severity] >= threshold_rank for f in all_findings)
    if unreadable:
        print("ERROR            : some files could not be read; rerun with permissions", file=sys.stderr)
        print("EXIT 2")
        return 2
    if gate_failed:
        print("RESULT: FAIL - findings meet or exceed gate threshold")
        print("EXIT 1")
        return 1
    print("RESULT: PASS - no finding at/above gate threshold")
    if not private_terms:
        print("         (names/accounts were NOT checked: private denylist absent)")
    print("EXIT 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
