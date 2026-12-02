"""Static checker comparing documented skill CLI commands with script argparse ASTs."""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path
import re
import shlex


PYTHON_TOKEN_RE = re.compile(r"^(?:.*/)?python3?$")
FK_RUN_TOKEN_RE = re.compile(r"^(?:.*/)?fk-run$")
SCRIPT_TOKEN_RE = re.compile(r"^(?:.+/)?scripts/.+\.py$")
FENCE_OPEN_RE = re.compile(r"^\s*(```+|~~~+)(.*)$")
CODE_SPAN_RE = re.compile(r"(`+)([^`\n]+?)\1")
NUMBER_RE = re.compile(r"^-\d+(?:\.\d+)?(?:[eE][+-]?\d+)?$")
ENV_VAR_RE = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?")
CLAUDE_PLUGIN_ROOT_RE = re.compile(r"^\$\{?CLAUDE_PLUGIN_ROOT\}?(?:/(.*))?$")

SHELL_STOP_TOKENS = {"|", "||", "&&", ";", ">", ">>", "<", "&", "2>&1", "1>&2", "&>"}
ZERO_ARG_ACTIONS = {
    "store_true",
    "store_false",
    "store_const",
    "append_const",
    "count",
    "help",
    "version",
}
PYTHON_ZERO_ARG_FLAGS = set("bBdEiIOqsSuvVxRhV")
PYTHON_LONG_ZERO_ARG_FLAGS = {
    "--version",
    "--help",
    "--help-env",
    "--help-xoptions",
    "--help-all",
}
MANUAL_CLI_MODULES = {"getopt", "click", "typer", "docopt"}


@dataclass(frozen=True)
class Command:
    file: Path
    line: int
    script_rel: str
    argv: list[str]
    tokenize_error: str | None = None
    launcher: str = "python"
    plugin: str | None = None


@dataclass(frozen=True)
class OptionSpec:
    flags: tuple[str, ...]
    required: bool = False
    min_args: int = 1
    max_args: int | None = 1


@dataclass(frozen=True)
class PositionalSpec:
    name: str
    min_args: int = 1
    max_args: int | None = 1


@dataclass(frozen=True)
class MutexGroupSpec:
    options: tuple[OptionSpec, ...]
    required: bool = False


@dataclass
class ParserSpec:
    options: list[OptionSpec] = field(default_factory=list)
    positionals: list[PositionalSpec] = field(default_factory=list)
    mutex_groups: list[MutexGroupSpec] = field(default_factory=list)
    add_help: bool = True
    has_cli: bool = True
    allow_abbrev: bool = True

    def option_map(self) -> dict[str, OptionSpec]:
        mapping: dict[str, OptionSpec] = {}
        if self.add_help:
            help_opt = OptionSpec(flags=("-h", "--help"), required=False, min_args=0, max_args=0)
            mapping["-h"] = help_opt
            mapping["--help"] = help_opt
        for opt in self.options:
            for flag in opt.flags:
                mapping[flag] = opt
        return mapping


@dataclass(frozen=True)
class Finding:
    file: Path
    line: int
    script_rel: str
    kind: str  # "error", "warning", or "unparsed"
    message: str

    def format(self, root: Path | None = None) -> str:
        display = self.file
        if root is not None:
            try:
                display = self.file.resolve().relative_to(root.resolve())
            except ValueError:
                display = self.file
        return f"{display}:{self.line}: {self.script_rel}: {self.kind}: {self.message}"


def _is_shell_stop(token: str) -> bool:
    return (
        token in SHELL_STOP_TOKENS
        or token.startswith(">>")
        or (token.startswith(">") and not token.startswith("><"))
        or token.startswith("2>")
        or token.startswith("1>")
        or token.startswith("&>")
    )


def _consume_python_flags(tokens: list[str], py_idx: int) -> int | None:
    """Return index of candidate script token after python interpreter flags, or None if -c/-m/-."""
    k = py_idx + 1
    while k < len(tokens):
        tok = tokens[k]
        if _is_shell_stop(tok):
            return None
        if tok == "--":
            return k + 1
        if tok in {"-W", "-X", "--check-hash-based-pycs"}:
            k += 2
            continue
        if tok.startswith(("-W", "-X", "--check-hash-based-pycs=")):
            k += 1
            continue
        if tok in {"-c", "-m", "-"}:
            return None
        if tok.startswith("-") and not tok.startswith("--") and len(tok) >= 2:
            if any(ch in ("c", "m") for ch in tok[1:]):
                return None
            if all(ch in PYTHON_ZERO_ARG_FLAGS for ch in tok[1:]):
                k += 1
                continue
        if tok in PYTHON_LONG_ZERO_ARG_FLAGS:
            k += 1
            continue
        return k
    return None


def _extract_unparsed_commands(
    md_path: Path, line_no: int, stripped: str
) -> list[Command]:
    """Fallback whitespace scan when shlex.split fails (e.g. unclosed quote)."""
    raw_tokens = stripped.split()
    cleaned = [t.strip("\"'") for t in raw_tokens]
    commands: list[Command] = []
    i = 0
    while i < len(cleaned) - 1:
        if FK_RUN_TOKEN_RE.match(cleaned[i]) and i + 2 < len(cleaned) and SCRIPT_TOKEN_RE.match(cleaned[i + 2]):
            commands.append(
                Command(
                    file=md_path,
                    line=line_no,
                    script_rel=cleaned[i + 2],
                    argv=[],
                    tokenize_error="could not tokenize",
                    launcher="fk-run",
                    plugin=cleaned[i + 1],
                )
            )
            i += 3
            continue
        if PYTHON_TOKEN_RE.match(cleaned[i]):
            script_idx = _consume_python_flags(cleaned, i)
            if script_idx is not None and script_idx < len(cleaned) and SCRIPT_TOKEN_RE.match(cleaned[script_idx]):
                commands.append(
                    Command(
                        file=md_path,
                        line=line_no,
                        script_rel=cleaned[script_idx],
                        argv=[],
                        tokenize_error="could not tokenize",
                    )
                )
                i = script_idx + 1
                continue
        i += 1
    return commands


def _extract_commands_from_snippet(
    md_path: Path, line_no: int, text: str
) -> list[Command]:
    stripped = text.strip()
    if not stripped or stripped.startswith("#"):
        return []
    if stripped.startswith("$ "):
        stripped = stripped[2:].lstrip()
    if "scripts/" not in stripped or ("python" not in stripped and "fk-run" not in stripped):
        return []

    try:
        tokens = shlex.split(stripped, comments=True)
    except ValueError:
        return _extract_unparsed_commands(md_path, line_no, stripped)

    commands: list[Command] = []
    i = 0
    while i < len(tokens) - 1:
        if FK_RUN_TOKEN_RE.match(tokens[i]) and i + 2 < len(tokens) and SCRIPT_TOKEN_RE.match(tokens[i + 2]):
            plugin_tok = tokens[i + 1]
            script_rel = tokens[i + 2]
            j = i + 3
            argv: list[str] = []
            while j < len(tokens) and not _is_shell_stop(tokens[j]):
                argv.append(tokens[j])
                j += 1
            commands.append(
                Command(
                    file=md_path,
                    line=line_no,
                    script_rel=script_rel,
                    argv=argv,
                    launcher="fk-run",
                    plugin=plugin_tok,
                )
            )
            i = j + 1
            continue
        if PYTHON_TOKEN_RE.match(tokens[i]):
            script_idx = _consume_python_flags(tokens, i)
            if script_idx is not None and script_idx < len(tokens) and SCRIPT_TOKEN_RE.match(tokens[script_idx]):
                script_rel = tokens[script_idx]
                j = script_idx + 1
                argv = []
                while j < len(tokens) and not _is_shell_stop(tokens[j]):
                    argv.append(tokens[j])
                    j += 1
                commands.append(Command(file=md_path, line=line_no, script_rel=script_rel, argv=argv))
                i = j + 1
                continue
        i += 1
    return commands


def _ends_with_continuation(line: str) -> bool:
    stripped = line.rstrip()
    if not stripped.endswith("\\"):
        return False
    backslashes = len(stripped) - len(stripped.rstrip("\\"))
    return backslashes % 2 == 1


def doc_commands(md_path: Path) -> list[Command]:
    """Extract documented python scripts/... commands from code spans and fenced blocks."""
    md_path = Path(md_path)
    lines = md_path.read_text(encoding="utf-8", errors="replace").splitlines()
    commands: list[Command] = []

    in_fence_char = ""
    in_fence_len = 0
    fence_lang = ""
    buf_lines: list[str] = []
    buf_start_line = 0

    def flush_buf() -> None:
        nonlocal buf_lines, buf_start_line
        if buf_lines:
            joined = " ".join(buf_lines)
            commands.extend(_extract_commands_from_snippet(md_path, buf_start_line, joined))
            buf_lines = []
            buf_start_line = 0

    for line_no, line in enumerate(lines, 1):
        if in_fence_char:
            close_match = re.match(rf"^\s*{re.escape(in_fence_char)}{{{in_fence_len},}}\s*$", line)
            if close_match:
                flush_buf()
                in_fence_char = ""
                in_fence_len = 0
                fence_lang = ""
                continue

            if fence_lang == "mermaid":
                continue

            if not buf_lines:
                stripped = line.lstrip()
                if not stripped or stripped.startswith("#"):
                    continue
                buf_start_line = line_no

            if _ends_with_continuation(line):
                buf_lines.append(line.rstrip()[:-1])
            else:
                buf_lines.append(line)
                flush_buf()
            continue

        open_match = FENCE_OPEN_RE.match(line)
        if open_match:
            marker = open_match.group(1)
            in_fence_char = marker[0]
            in_fence_len = len(marker)
            fence_lang = open_match.group(2).strip().lower()
            continue

        for span_match in CODE_SPAN_RE.finditer(line):
            commands.extend(_extract_commands_from_snippet(md_path, line_no, span_match.group(2)))

    flush_buf()
    return commands


def _nargs_bounds(nargs_val: object, action: str) -> tuple[int, int | None] | None:
    if action in ZERO_ARG_ACTIONS:
        return (0, 0)
    if nargs_val is None:
        return (1, 1)
    if nargs_val == "?":
        return (0, 1)
    if nargs_val == "*":
        return (0, None)
    if nargs_val == "+":
        return (1, None)
    if isinstance(nargs_val, int) and not isinstance(nargs_val, bool):
        return (nargs_val, nargs_val)
    return None


def _positional_bounds(nargs_val: object) -> tuple[int, int | None] | None:
    if nargs_val is None:
        return (1, 1)
    if nargs_val == "?":
        return (0, 1)
    if nargs_val == "*":
        return (0, None)
    if nargs_val == "+":
        return (1, None)
    if isinstance(nargs_val, int) and not isinstance(nargs_val, bool):
        return (nargs_val, nargs_val)
    return None


def _is_attr_call(node: ast.AST, attr_name: str) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == attr_name
    )


def _is_boolean_optional_action(node: ast.AST) -> bool:
    if isinstance(node, ast.Name) and node.id == "BooleanOptionalAction":
        return True
    if isinstance(node, ast.Attribute) and node.attr == "BooleanOptionalAction":
        return True
    return False


def _has_main_guard(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            left = node.test.left
            comparators = node.test.comparators
            if len(node.test.ops) == 1 and isinstance(node.test.ops[0], ast.Eq) and len(comparators) == 1:
                right = comparators[0]
                is_name_main = (
                    isinstance(left, ast.Name)
                    and left.id == "__name__"
                    and isinstance(right, ast.Constant)
                    and right.value == "__main__"
                )
                is_main_name = (
                    isinstance(right, ast.Name)
                    and right.id == "__name__"
                    and isinstance(left, ast.Constant)
                    and left.value == "__main__"
                )
                if is_name_main or is_main_name:
                    return True
    return False


def _uses_manual_cli(tree: ast.AST) -> bool:
    sys_aliases: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in MANUAL_CLI_MODULES:
                    return True
                if alias.name == "sys":
                    sys_aliases.add(alias.asname or "sys")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root_mod = node.module.split(".")[0]
            if root_mod in MANUAL_CLI_MODULES:
                return True
            if node.module == "sys" and any(alias.name == "argv" for alias in node.names):
                return True
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id in sys_aliases
            and node.attr == "argv"
        ):
            return True
    return False


def _imported_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "argparse":
                    continue
                names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module == "argparse":
                continue
            for alias in node.names:
                names.add(alias.asname or alias.name)
    return names


def _uses_helper_parser(
    tree: ast.AST,
    parser_vars: set[str],
    has_ap_ctor: bool,
    has_add_arg: bool,
) -> bool:
    imported = _imported_names(tree)
    has_parse_args = any(_is_attr_call(n, "parse_args") for n in ast.walk(tree))
    if has_parse_args and not has_ap_ctor and not has_add_arg:
        return True
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func_name: str | None = None
        root_name: str | None = None
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            root_name = node.func.id
        elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
            func_name = node.func.attr
            root_name = node.func.value.id
        if root_name in imported:
            for arg in node.args:
                if isinstance(arg, ast.Name) and arg.id in parser_vars:
                    return True
            if (
                not has_ap_ctor
                and not has_add_arg
                and func_name
                and any(
                    tok in func_name.lower()
                    for tok in ("build_parser", "create_parser", "make_parser", "get_parser", "setup_parser", "add_arg", "add_common")
                )
            ):
                return True
    return False


def parser_spec(py_path: Path) -> ParserSpec | None:
    """Parse argparse add_argument calls from a Python script AST without executing it."""
    py_path = Path(py_path)
    try:
        source = py_path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(py_path))
    except (OSError, SyntaxError):
        return None

    add_help = True
    allow_abbrev = True
    has_ap_ctor = False
    has_argparse_import = False
    parser_vars: set[str] = set()
    mutex_vars: dict[str, tuple[bool, list[OptionSpec]]] = {}
    add_arg_calls: list[ast.Call] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(a.name == "argparse" for a in node.names):
            has_argparse_import = True
        elif isinstance(node, ast.ImportFrom) and node.module == "argparse":
            has_argparse_import = True

        if _is_attr_call(node, "add_subparsers"):
            return None
        if _is_attr_call(node, "parse_known_args") or _is_attr_call(
            node, "parse_known_intermixed_args"
        ):
            return None
        if isinstance(node, ast.Call):
            is_ap = (
                isinstance(node.func, ast.Attribute) and node.func.attr == "ArgumentParser"
            ) or (isinstance(node.func, ast.Name) and node.func.id == "ArgumentParser")
            if is_ap:
                has_ap_ctor = True
                for kw in node.keywords:
                    if kw.arg == "add_help" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                        add_help = False
                    if kw.arg == "allow_abbrev" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                        allow_abbrev = False
            if _is_attr_call(node, "add_argument"):
                add_arg_calls.append(node)

        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name = node.targets[0].id
            if isinstance(node.value, ast.Call):
                is_ap_val = (
                    isinstance(node.value.func, ast.Attribute) and node.value.func.attr == "ArgumentParser"
                ) or (isinstance(node.value.func, ast.Name) and node.value.func.id == "ArgumentParser")
                if is_ap_val:
                    parser_vars.add(target_name)
            if _is_attr_call(node.value, "add_mutually_exclusive_group"):
                req = False
                for kw in node.value.keywords:
                    if kw.arg == "required" and isinstance(kw.value, ast.Constant):
                        req = bool(kw.value.value)
                mutex_vars[target_name] = (req, [])

    if _uses_helper_parser(tree, parser_vars, has_ap_ctor, bool(add_arg_calls)):
        return None

    if not add_arg_calls:
        if _uses_manual_cli(tree):
            return None
        main_guard = _has_main_guard(tree)
        if not has_argparse_import and not has_ap_ctor and not main_guard:
            return ParserSpec(options=[], positionals=[], mutex_groups=[], add_help=False, has_cli=False)
        return ParserSpec(
            options=[],
            positionals=[],
            mutex_groups=[],
            add_help=add_help if has_ap_ctor else False,
            has_cli=True,
            allow_abbrev=allow_abbrev,
        )

    add_arg_calls.sort(key=lambda n: (n.lineno, n.col_offset))
    options: list[OptionSpec] = []
    positionals: list[PositionalSpec] = []

    for call in add_arg_calls:
        if not call.args:
            return None
        names: list[str] = []
        for arg in call.args:
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                names.append(arg.value)
            else:
                return None

        kw_map: dict[str, ast.AST] = {}
        for kw in call.keywords:
            if kw.arg is not None:
                kw_map[kw.arg] = kw.value

        nargs_val: object = None
        if "nargs" in kw_map:
            n_node = kw_map["nargs"]
            if not isinstance(n_node, ast.Constant):
                return None
            nargs_val = n_node.value

        if any(name.startswith("-") for name in names):
            action = "store"
            bool_optional = False
            if "action" in kw_map:
                act_node = kw_map["action"]
                if isinstance(act_node, ast.Constant) and isinstance(act_node.value, str):
                    action = act_node.value
                elif _is_boolean_optional_action(act_node):
                    bool_optional = True
                    action = "store_true"
            required = False
            if "required" in kw_map:
                r_node = kw_map["required"]
                if not isinstance(r_node, ast.Constant):
                    return None
                required = bool(r_node.value)
            bounds = _nargs_bounds(nargs_val, action)
            if bounds is None:
                return None

            flags_list = list(names)
            if bool_optional:
                for flag in names:
                    if flag.startswith("--"):
                        neg = f"--no-{flag[2:]}"
                        if neg not in flags_list:
                            flags_list.append(neg)

            opt = OptionSpec(
                flags=tuple(flags_list),
                required=required,
                min_args=bounds[0],
                max_args=bounds[1],
            )
            options.append(opt)
            if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name):
                recv = call.func.value.id
                if recv in mutex_vars:
                    mutex_vars[recv][1].append(opt)
        else:
            bounds = _positional_bounds(nargs_val)
            if bounds is None:
                return None
            positionals.append(
                PositionalSpec(
                    name=names[0],
                    min_args=bounds[0],
                    max_args=bounds[1],
                )
            )

    mutex_groups = [
        MutexGroupSpec(options=tuple(opts), required=req)
        for req, opts in mutex_vars.values()
        if opts
    ]
    return ParserSpec(
        options=options,
        positionals=positionals,
        mutex_groups=mutex_groups,
        add_help=add_help,
        has_cli=True,
        allow_abbrev=allow_abbrev,
    )


def infer_roots(
    skill_dir: Path | None,
    *,
    plugin_dir: Path | None = None,
    repo_root: Path | None = None,
) -> tuple[Path | None, Path | None]:
    """Infer plugin_dir and repo_root from plugins/<plugin>/skills/<skill> when omitted."""
    if skill_dir is not None:
        resolved = skill_dir.resolve()
        if plugin_dir is None and resolved.parent.name == "skills":
            plugin_dir = resolved.parent.parent
    if repo_root is None and plugin_dir is not None:
        p_resolved = plugin_dir.resolve()
        if p_resolved.parent.name == "plugins":
            repo_root = p_resolved.parent.parent
    return plugin_dir, repo_root


def resolve_script_path(
    cmd: Command,
    *,
    skill_dir: Path | None = None,
    plugin_dir: Path | None = None,
    repo_root: Path | None = None,
) -> tuple[Path | None, Finding | None]:
    """Resolve cmd.script_rel from skill_dir, plugin_dir, repo_root, or special prefixes."""
    plugin_dir, repo_root = infer_roots(skill_dir, plugin_dir=plugin_dir, repo_root=repo_root)
    rel = cmd.script_rel

    def _within_repo(candidate: Path) -> bool:
        if repo_root is None:
            return True
        try:
            return candidate.is_relative_to(repo_root.resolve())
        except ValueError:
            return False

    if cmd.launcher == "fk-run":
        target_plugin_dir: Path | None = None
        if repo_root is not None and cmd.plugin:
            target_plugin_dir = (repo_root / "plugins" / cmd.plugin).resolve()
        elif plugin_dir is not None and (not cmd.plugin or plugin_dir.name == cmd.plugin):
            target_plugin_dir = plugin_dir.resolve()
        if target_plugin_dir is None or not target_plugin_dir.is_dir():
            return None, Finding(
                cmd.file,
                cmd.line,
                cmd.script_rel,
                "error",
                f"fk-run plugin does not resolve: {cmd.plugin!r}",
            )
        candidate = (target_plugin_dir / rel).resolve()
        if candidate.is_relative_to(target_plugin_dir) and candidate.is_file():
            return candidate, None
        return None, Finding(
            cmd.file,
            cmd.line,
            cmd.script_rel,
            "error",
            f"fk-run script does not resolve in plugin '{cmd.plugin}': {rel}",
        )

    cpr_match = CLAUDE_PLUGIN_ROOT_RE.match(rel)
    if cpr_match:
        sub_rel = cpr_match.group(1) or ""
        if "$" in sub_rel:
            m = ENV_VAR_RE.search(sub_rel)
            var_name = m.group(1) if m else "ENV"
            return None, Finding(
                cmd.file,
                cmd.line,
                cmd.script_rel,
                "unparsed",
                f"script path uses environment variable ${var_name}",
            )
        if plugin_dir is None:
            return None, Finding(
                cmd.file,
                cmd.line,
                cmd.script_rel,
                "unparsed",
                "script path uses environment variable $CLAUDE_PLUGIN_ROOT (plugin root unknown)",
            )
        candidate = (plugin_dir / sub_rel).resolve()
        if _within_repo(candidate) and candidate.is_file():
            return candidate, None
        return None, Finding(
            cmd.file,
            cmd.line,
            cmd.script_rel,
            "error",
            f"script path does not resolve from plugin root: {cmd.script_rel}",
        )

    var_match = ENV_VAR_RE.search(rel)
    if var_match:
        return None, Finding(
            cmd.file,
            cmd.line,
            cmd.script_rel,
            "unparsed",
            f"script path uses environment variable ${var_match.group(1)}",
        )

    if rel.startswith(".understory/"):
        sub = rel[len(".understory/"):]
        if repo_root is None:
            return None, Finding(
                cmd.file,
                cmd.line,
                cmd.script_rel,
                "unparsed",
                "script path uses .understory projection (repo root unknown)",
            )
        candidates = [
            (repo_root / "plugins" / "vault" / sub).resolve(),
            (repo_root.parent / "understory" / sub).resolve(),
        ]
        for candidate in candidates:
            if candidate.is_file():
                return candidate, None
        return None, Finding(
            cmd.file,
            cmd.line,
            cmd.script_rel,
            "unparsed",
            f"script path uses standalone understory projection (not checked out beside repo): {cmd.script_rel}",
        )

    bases: list[tuple[str, Path]] = []
    if skill_dir is not None:
        bases.append(("skill directory", skill_dir))
    if plugin_dir is not None:
        bases.append(("plugin root", plugin_dir))
    if repo_root is not None:
        bases.append(("repo root", repo_root))

    if not bases:
        return None, None

    for _, base in bases:
        candidate = (base / rel).resolve()
        if _within_repo(candidate) and candidate.is_file():
            return candidate, None

    tried = ", ".join(label for label, _ in bases)
    return None, Finding(
        cmd.file,
        cmd.line,
        cmd.script_rel,
        "error",
        f"script path does not resolve (tried {tried}): {cmd.script_rel}",
    )


def _is_option_like(token: str, flag_map: dict[str, OptionSpec]) -> bool:
    if token == "-" or NUMBER_RE.match(token):
        return False
    if token in flag_map:
        return True
    return token.startswith("-") and len(token) >= 2


def _lookup_long_option(
    flag_name: str,
    flag_map: dict[str, OptionSpec],
    allow_abbrev: bool,
) -> tuple[OptionSpec | None, str | None, str | None]:
    """Return (OptionSpec, warning_msg, error_msg) for a long --flag lookup."""
    opt = flag_map.get(flag_name)
    if opt is not None:
        return opt, None, None
    if allow_abbrev and flag_name.startswith("--") and len(flag_name) > 2:
        matches = sorted(
            k for k in flag_map if k.startswith("--") and k.startswith(flag_name)
        )
        if len(matches) == 1:
            matched_flag = matches[0]
            return flag_map[matched_flag], f"abbreviation of {matched_flag}", None
        if len(matches) > 1:
            return None, None, f"ambiguous option {flag_name} (matches {', '.join(matches)})"
    return None, None, f"unknown option {flag_name}"


def _parse_short_bundle(
    tok: str,
    flag_map: dict[str, OptionSpec],
) -> tuple[list[OptionSpec], OptionSpec | None, str | None, int] | None:
    """Parse a short-flag bundle like -vo or -ofile or -vofile.

    Returns (zero_arg_opts, tail_value_opt, inline_val, help_seen) or None if invalid.
    """
    zero_opts: list[OptionSpec] = []
    chars = tok[1:]
    for idx, ch in enumerate(chars):
        short = f"-{ch}"
        opt = flag_map.get(short)
        if opt is None:
            return None
        if opt.max_args == 0:
            zero_opts.append(opt)
            continue
        inline_val = chars[idx + 1 :] if idx + 1 < len(chars) else None
        return (zero_opts, opt, inline_val, 1 if short == "-h" else 0)
    return (zero_opts, None, None, 1 if "h" in chars else 0)


def check(
    cmd: Command,
    spec: ParserSpec | None,
    *,
    skill_dir: Path | None = None,
    plugin_dir: Path | None = None,
    repo_root: Path | None = None,
) -> list[Finding]:
    """Compare a documented command against its parsed argparse spec."""
    if cmd.tokenize_error is not None:
        return [
            Finding(
                file=cmd.file,
                line=cmd.line,
                script_rel=cmd.script_rel,
                kind="unparsed",
                message=cmd.tokenize_error,
            )
        ]

    _, path_finding = resolve_script_path(
        cmd,
        skill_dir=skill_dir,
        plugin_dir=plugin_dir,
        repo_root=repo_root,
    )
    if path_finding is not None:
        return [path_finding]

    if spec is None:
        return [
            Finding(
                file=cmd.file,
                line=cmd.line,
                script_rel=cmd.script_rel,
                kind="unparsed",
                message="script parser could not be statically extracted (manual check required)",
            )
        ]

    if not spec.has_cli:
        return [
            Finding(
                file=cmd.file,
                line=cmd.line,
                script_rel=cmd.script_rel,
                kind="error",
                message="script has no CLI",
            )
        ]

    findings: list[Finding] = []
    flag_map = spec.option_map()
    help_opt = flag_map.get("--help") or flag_map.get("-h")
    seen_options: set[OptionSpec] = set()
    saw_help = False
    positionals: list[str] = []
    after_double_dash = False

    i = 0
    argv = cmd.argv
    while i < len(argv):
        tok = argv[i]
        if not after_double_dash and tok == "--":
            after_double_dash = True
            i += 1
            continue

        if not after_double_dash and _is_option_like(tok, flag_map):
            if "=" in tok and (tok.startswith("--") or (len(tok) > 2 and tok[2] == "=")):
                flag_name, _, _ = tok.partition("=")
                if flag_name.startswith("--"):
                    opt, warn_msg, err_msg = _lookup_long_option(flag_name, flag_map, spec.allow_abbrev)
                else:
                    opt = flag_map.get(flag_name)
                    warn_msg = None
                    err_msg = None if opt is not None else f"unknown option {flag_name}"
                if warn_msg is not None:
                    findings.append(Finding(cmd.file, cmd.line, cmd.script_rel, "warning", warn_msg))
                if opt is None:
                    findings.append(
                        Finding(cmd.file, cmd.line, cmd.script_rel, "error", err_msg or f"unknown option {flag_name}")
                    )
                    i += 1
                    continue
                seen_options.add(opt)
                if help_opt is not None and opt == help_opt:
                    saw_help = True
                if opt.max_args == 0:
                    findings.append(
                        Finding(
                            cmd.file,
                            cmd.line,
                            cmd.script_rel,
                            "error",
                            f"option {flag_name} does not take a value",
                        )
                    )
                    i += 1
                    continue
                needed_more = max(0, opt.min_args - 1)
                i += 1
                consumed = 0
                while consumed < needed_more and i < len(argv) and not _is_option_like(argv[i], flag_map):
                    consumed += 1
                    i += 1
                if consumed < needed_more:
                    findings.append(
                        Finding(
                            cmd.file,
                            cmd.line,
                            cmd.script_rel,
                            "error",
                            f"option {flag_name} requires {opt.min_args} value(s)",
                        )
                    )
                continue

            opt = flag_map.get(tok)
            if opt is None and tok.startswith("-") and not tok.startswith("--") and len(tok) > 2:
                bundle = _parse_short_bundle(tok, flag_map)
                if bundle is not None:
                    zero_opts, tail_opt, inline_val, help_hit = bundle
                    for z_opt in zero_opts:
                        seen_options.add(z_opt)
                        if help_opt is not None and z_opt == help_opt:
                            saw_help = True
                    if help_hit:
                        saw_help = True
                    if tail_opt is None:
                        i += 1
                        continue
                    seen_options.add(tail_opt)
                    if help_opt is not None and tail_opt == help_opt:
                        saw_help = True
                    if inline_val is not None:
                        needed_more = max(0, tail_opt.min_args - 1)
                        i += 1
                        consumed = 0
                        while consumed < needed_more and i < len(argv) and not _is_option_like(argv[i], flag_map):
                            consumed += 1
                            i += 1
                        if consumed < needed_more:
                            findings.append(
                                Finding(
                                    cmd.file,
                                    cmd.line,
                                    cmd.script_rel,
                                    "error",
                                    f"option {tail_opt.flags[0]} requires {tail_opt.min_args} value(s)",
                                )
                            )
                        continue
                    i += 1
                    consumed = 0
                    while i < len(argv):
                        if tail_opt.max_args is not None and consumed >= tail_opt.max_args:
                            break
                        if _is_option_like(argv[i], flag_map) or argv[i] == "--":
                            break
                        consumed += 1
                        i += 1
                    if consumed < tail_opt.min_args:
                        findings.append(
                            Finding(
                                cmd.file,
                                cmd.line,
                                cmd.script_rel,
                                "error",
                                f"option {tail_opt.flags[0]} requires {tail_opt.min_args} value(s)",
                            )
                        )
                    continue

            if opt is None and tok.startswith("--"):
                opt, warn_msg, err_msg = _lookup_long_option(tok, flag_map, spec.allow_abbrev)
                if warn_msg is not None:
                    findings.append(Finding(cmd.file, cmd.line, cmd.script_rel, "warning", warn_msg))
                if opt is None:
                    findings.append(
                        Finding(cmd.file, cmd.line, cmd.script_rel, "error", err_msg or f"unknown option {tok}")
                    )
                    i += 1
                    if i < len(argv) and argv[i] != "--" and not _is_option_like(argv[i], flag_map):
                        i += 1
                    continue

            if opt is None:
                findings.append(
                    Finding(cmd.file, cmd.line, cmd.script_rel, "error", f"unknown option {tok}")
                )
                i += 1
                if i < len(argv) and argv[i] != "--" and not _is_option_like(argv[i], flag_map):
                    i += 1
                continue

            seen_options.add(opt)
            if help_opt is not None and opt == help_opt:
                saw_help = True
            i += 1
            if opt.max_args == 0:
                continue

            consumed = 0
            while i < len(argv):
                if opt.max_args is not None and consumed >= opt.max_args:
                    break
                if _is_option_like(argv[i], flag_map) or argv[i] == "--":
                    break
                consumed += 1
                i += 1
            if consumed < opt.min_args:
                findings.append(
                    Finding(
                        cmd.file,
                        cmd.line,
                        cmd.script_rel,
                        "error",
                        f"option {tok} requires {opt.min_args} value(s)",
                    )
                )
            continue

        positionals.append(tok)
        i += 1

    if not saw_help:
        for opt in spec.options:
            if opt.required and opt not in seen_options:
                flags_label = "/".join(opt.flags)
                findings.append(
                    Finding(
                        cmd.file,
                        cmd.line,
                        cmd.script_rel,
                        "error",
                        f"missing required option {flags_label}",
                    )
                )

    for group in spec.mutex_groups:
        matched = [opt for opt in group.options if opt in seen_options]
        if group.required and not matched and not saw_help:
            choices = ", ".join(opt.flags[0] for opt in group.options)
            findings.append(
                Finding(
                    cmd.file,
                    cmd.line,
                    cmd.script_rel,
                    "error",
                    f"missing required mutually exclusive option (one of {choices})",
                )
            )
        elif len(matched) > 1:
            used = ", ".join(opt.flags[0] for opt in matched)
            findings.append(
                Finding(
                    cmd.file,
                    cmd.line,
                    cmd.script_rel,
                    "error",
                    f"mutually exclusive options used together: {used}",
                )
            )

    if not saw_help:
        min_pos = sum(p.min_args for p in spec.positionals)
        if len(positionals) < min_pos:
            remaining = len(positionals)
            missing_names: list[str] = []
            for pos in spec.positionals:
                if remaining >= pos.min_args:
                    remaining -= pos.min_args
                else:
                    missing_names.append(pos.name)
                    remaining = 0
            findings.append(
                Finding(
                    cmd.file,
                    cmd.line,
                    cmd.script_rel,
                    "error",
                    f"missing required positional argument(s): {', '.join(missing_names)}",
                )
            )
        elif all(p.max_args is not None for p in spec.positionals):
            max_pos = sum(p.max_args for p in spec.positionals if p.max_args is not None)
            if len(positionals) > max_pos:
                extra = positionals[max_pos:]
                findings.append(
                    Finding(
                        cmd.file,
                        cmd.line,
                        cmd.script_rel,
                        "error",
                        f"unexpected positional argument(s): {' '.join(extra)}",
                    )
                )

    return findings


def skill_markdown_files(skill_dir: Path) -> list[Path]:
    """Return every .md file inside a skill directory."""
    skill_dir = Path(skill_dir)
    if not skill_dir.is_dir():
        return []
    return sorted(p for p in skill_dir.rglob("*.md") if p.is_file())


def portability_finding(cmd: Command, py_path: Path | None, plugin_dir: Path | None) -> Finding | None:
    """Enforce cross-harness fk-run invocation in skill Markdown (ADR-0038).

    Relative script paths and raw ${CLAUDE_PLUGIN_ROOT} shell invocations fail
    outside Claude Code or outside the plugin directory. Scripts must be called
    via `fk-run <plugin> <path in plugin>`. Vault runtime projections
    (.understory/scripts) run inside the vault and are exempt.
    """
    rel = cmd.script_rel
    if cmd.launcher == "fk-run":
        return None
    if py_path is None or plugin_dir is None or rel.startswith(".understory/"):
        return None
    cpr_match = CLAUDE_PLUGIN_ROOT_RE.match(rel)
    if "$" in rel and not cpr_match:
        return None
    try:
        inside = py_path.resolve().relative_to(plugin_dir.resolve()).as_posix()
    except ValueError:
        return None
    plugin_name = plugin_dir.resolve().name
    if cpr_match:
        return Finding(
            cmd.file,
            cmd.line,
            rel,
            "error",
            f'Claude-only ${{CLAUDE_PLUGIN_ROOT}} path; call via "fk-run {plugin_name} {inside}"',
        )
    return Finding(
        cmd.file,
        cmd.line,
        rel,
        "error",
        f'relative script path; run from the project directory and call "fk-run {plugin_name} {inside}"',
    )


_SHELL_FENCE_LANGS = frozenset({"", "bash", "sh", "zsh", "shell"})
_NON_PY_LAUNCHERS = frozenset({"bash", "sh", "zsh", "node"})
_REL_INVOCATION_PREFIXES = ("plugins/", "scripts/", "bin/")
_SEGMENT_SEPS = frozenset({"&&", "||", ";", "|"})


def _split_shell_segments(snippet: str) -> list[list[str]]:
    stripped = snippet.strip()
    if not stripped or stripped.startswith("#"):
        return []
    if stripped.startswith("$ "):
        stripped = stripped[2:].lstrip()
    try:
        tokens = shlex.split(stripped, comments=True)
    except ValueError:
        tokens = stripped.split()
    segments: list[list[str]] = []
    cur: list[str] = []
    for tok in tokens:
        if tok in _SEGMENT_SEPS:
            if cur:
                segments.append(cur)
                cur = []
        else:
            cur.append(tok)
    if cur:
        segments.append(cur)
    return segments


def _resolve_repo_tool(
    token: str,
    *,
    skill_dir: Path,
    plugin_dir: Path | None,
    repo_root: Path | None,
) -> tuple[str, str] | None:
    """If `token` resolves to a real file in repo bin/ or plugins/<p>/, return (target, rel)."""
    if not token or token.endswith("/") or "$" in token or "<" in token or ">" in token:
        return None
    if not token.startswith(_REL_INVOCATION_PREFIXES):
        return None
    if repo_root is None:
        return None
    real_repo = repo_root.resolve()
    bases: list[Path] = []
    if token.startswith("scripts/"):
        bases.append(skill_dir)
        if plugin_dir is not None:
            bases.append(plugin_dir)
    else:
        bases.append(real_repo)

    for base in bases:
        candidate = (base / token).resolve()
        try:
            rel_repo = candidate.relative_to(real_repo)
        except ValueError:
            continue
        if not candidate.is_file():
            continue
        parts = rel_repo.parts
        if len(parts) >= 2 and parts[0] == "bin":
            return "bin", Path(*parts[1:]).as_posix()
        if len(parts) >= 3 and parts[0] == "plugins":
            return parts[1], Path(*parts[2:]).as_posix()
    return None


def _check_fk_run_segment(
    md_path: Path,
    line_no: int,
    seg: list[str],
    *,
    repo_root: Path | None,
) -> Finding | None:
    if len(seg) < 3 or not FK_RUN_TOKEN_RE.match(seg[0]):
        return None
    idx = 1
    if seg[idx] in ("--print-cmd", "--path"):
        idx += 1
    if idx + 1 >= len(seg) or repo_root is None:
        return None
    target_ns, rel = seg[idx], seg[idx + 1]
    if "<" in target_ns or ">" in target_ns or "<" in rel or ">" in rel or "$" in rel or "..." in rel or "…" in rel:
        return None
    # Python scripts are already resolved and AST-checked by check_skill.
    if rel.endswith(".py") and target_ns != "bin":
        return None
    real_repo = repo_root.resolve()
    base = (real_repo / "bin") if target_ns == "bin" else (real_repo / "plugins" / target_ns)
    candidate = (base / rel).resolve()
    try:
        candidate.relative_to(base.resolve())
    except ValueError:
        return Finding(md_path, line_no, rel, "error", f"fk-run path escapes root '{target_ns}': {rel}")
    if not candidate.exists():
        return Finding(
            md_path,
            line_no,
            rel,
            "error",
            f"fk-run target does not resolve in '{target_ns}': {rel}",
        )
    return None


def non_portable_invocations(
    md_path: Path,
    *,
    skill_dir: Path,
    plugin_dir: Path | None,
    repo_root: Path | None,
) -> list[Finding]:
    """Catch non-portable relative script/bin invocations beyond python .py commands (ADR-0038)."""
    findings: list[Finding] = []
    lines = md_path.read_text(encoding="utf-8", errors="replace").splitlines()
    in_fence_char = ""
    in_fence_len = 0
    fence_lang = ""
    buf_lines: list[str] = []
    buf_start = 0

    def inspect(snippet: str, line_no: int, *, in_fence: bool) -> None:
        for seg in _split_shell_segments(snippet):
            if not seg:
                continue
            fk_err = _check_fk_run_segment(md_path, line_no, seg, repo_root=repo_root)
            if fk_err is not None:
                findings.append(fk_err)
                continue
            if FK_RUN_TOKEN_RE.match(seg[0]) or PYTHON_TOKEN_RE.match(seg[0]):
                continue
            launcher = ""
            cmd_idx = 0
            if seg[0] in _NON_PY_LAUNCHERS and len(seg) >= 2:
                launcher = seg[0]
                cmd_idx = 1
            tok = seg[cmd_idx]
            # In prose inline spans (outside shell fences), ignore bare filename references
            # with no launcher and no arguments (e.g. `scripts/paginate.py` in a table).
            if not in_fence and not launcher and len(seg) == 1:
                continue
            resolved = _resolve_repo_tool(
                tok,
                skill_dir=skill_dir,
                plugin_dir=plugin_dir,
                repo_root=repo_root,
            )
            if resolved is not None:
                ns, rel = resolved
                findings.append(
                    Finding(
                        md_path,
                        line_no,
                        tok,
                        "error",
                        f'non-portable relative command; call via "fk-run {ns} {rel}"',
                    )
                )

    def flush() -> None:
        nonlocal buf_lines, buf_start
        if buf_lines:
            inspect(" ".join(buf_lines), buf_start, in_fence=True)
            buf_lines = []
            buf_start = 0

    for line_no, line in enumerate(lines, 1):
        if in_fence_char:
            if re.match(rf"^\s*{re.escape(in_fence_char)}{{{in_fence_len},}}\s*$", line):
                flush()
                in_fence_char = ""
                in_fence_len = 0
                fence_lang = ""
                continue
            if fence_lang not in _SHELL_FENCE_LANGS:
                continue
            if not buf_lines:
                stripped = line.lstrip()
                if not stripped or stripped.startswith("#"):
                    continue
                buf_start = line_no
            if _ends_with_continuation(line):
                buf_lines.append(line.rstrip()[:-1])
            else:
                buf_lines.append(line)
                flush()
            continue

        open_match = FENCE_OPEN_RE.match(line)
        if open_match:
            marker = open_match.group(1)
            in_fence_char = marker[0]
            in_fence_len = len(marker)
            fence_lang = open_match.group(2).strip().lower()
            continue

        for span_match in CODE_SPAN_RE.finditer(line):
            inspect(span_match.group(2), line_no, in_fence=False)

    flush()
    return findings


def check_skill(
    skill_dir: Path,
    *,
    spec_cache: dict[Path, ParserSpec | None] | None = None,
    plugin_dir: Path | None = None,
    repo_root: Path | None = None,
    require_plugin_root: bool = False,
) -> list[Finding]:
    """Check all documented commands in a skill directory.

    With require_plugin_root, a script called by a relative path is an error.
    """
    skill_dir = Path(skill_dir)
    plugin_dir, repo_root = infer_roots(skill_dir, plugin_dir=plugin_dir, repo_root=repo_root)
    cache = spec_cache if spec_cache is not None else {}
    findings: list[Finding] = []
    for md_path in skill_markdown_files(skill_dir):
        if require_plugin_root:
            findings.extend(
                non_portable_invocations(
                    md_path,
                    skill_dir=skill_dir,
                    plugin_dir=plugin_dir,
                    repo_root=repo_root,
                )
            )
        for cmd in doc_commands(md_path):
            if cmd.tokenize_error is not None:
                findings.extend(
                    check(cmd, None, skill_dir=skill_dir, plugin_dir=plugin_dir, repo_root=repo_root)
                )
                continue
            py_path, path_finding = resolve_script_path(
                cmd,
                skill_dir=skill_dir,
                plugin_dir=plugin_dir,
                repo_root=repo_root,
            )
            if path_finding is not None:
                findings.append(path_finding)
                continue
            if require_plugin_root:
                portable = portability_finding(cmd, py_path, plugin_dir)
                if portable is not None:
                    findings.append(portable)
            spec: ParserSpec | None = None
            if py_path is not None and py_path.is_file():
                if py_path not in cache:
                    cache[py_path] = parser_spec(py_path)
                spec = cache[py_path]
            findings.extend(
                check(cmd, spec, skill_dir=skill_dir, plugin_dir=plugin_dir, repo_root=repo_root)
            )
    return findings

