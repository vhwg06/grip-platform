#!/usr/bin/env python3
"""Export individual Page 1 Screen, State, foundation, and surface frames."""

from __future__ import annotations

import base64
import binascii
import json
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
META = ROOT / "meta"
PREVIOUS_ROOT = Path(r"C:\Users\hien.vm.CMCTI\code\figma-exports\grip-website-design")
FIGMA_EXE = Path(
    r"C:\Users\hien.vm.CMCTI\AppData\Local\npm-cache\_npx\ae527a30157df656\node_modules\@vkhanhqui\figma-mcp-go\bin\windows-amd64\figma-mcp-go.exe"
)
PAGE_ID = "514:557"
PAGE_2_ID = "1144:89"
EXPECTED_SCREEN_COUNT = 246
EXPECTED_STATE_COUNT = 271
SAFE_PATH_LENGTH = 234
MAX_FILENAME_LABEL = 80
MAX_USE_CASE_SLUG = 48
SVG_FORMAT = "SVG"
PDF_FORMAT = "PDF"
MAX_BATCH_SIZE = 3
SVG_RETRIES = 3
DEFAULT_TIMEOUT = 180
LARGE_TIMEOUT = 600

MODULE_FOLDERS = {
    "Module: Catalog Admin": "01-module-catalog-admin",
    "Module: Account": "02-module-account",
    "Module: Content": "03-module-content",
    "Module: Catalog Public": "04-module-catalog-public",
    "Module: Checkout": "05-module-checkout",
    "Module: Order": "06-module-order",
    "Module: Aftersales": "07-module-aftersales",
    "Module: Engagement": "08-module-engagement",
    "Module: Business Solutions": "09-module-business-solutions",
}
ALL_OUTPUT_FOLDERS = [
    "00-foundation",
    *MODULE_FOLDERS.values(),
    "10-standalone",
]
META_FILES = ("metadata.json", "tokens.json", "tokens.css", "styles.json")
SURFACE_NAME = re.compile(
    r"popup|dialog|modal|overlay|product\s*(?:card|tile)|context:|tab\s+content|standalone",
    re.IGNORECASE,
)


class FigmaError(RuntimeError):
    pass


class FigmaMcp:
    """Minimal stdio JSON-RPC client for the specified read-only Figma calls."""

    def __init__(self, executable: Path) -> None:
        if not executable.is_file():
            raise FigmaError(f"Figma MCP binary not found: {executable}")
        self.process = subprocess.Popen(
            [str(executable)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self.lines: queue.Queue[str | None] = queue.Queue()
        self.stderr_lines: list[str] = []
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=self._read_stderr, daemon=True).start()
        self.next_id = 1
        self.request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "codex-export-screens", "version": "1.0"},
            },
        )
        self.notify("notifications/initialized")

    def _read_stdout(self) -> None:
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def _read_stderr(self) -> None:
        assert self.process.stderr is not None
        for line in self.process.stderr:
            self.stderr_lines.append(line.rstrip())

    def notify(self, method: str) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method}) + "\n")
        self.process.stdin.flush()

    def request(
        self, method: str, params: dict[str, Any], timeout_seconds: int | None = None
    ) -> dict[str, Any]:
        request_id = self.next_id
        self.next_id += 1
        assert self.process.stdin is not None
        payload = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
        self.process.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self.process.stdin.flush()
        timeout = timeout_seconds or DEFAULT_TIMEOUT
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise FigmaError(f"Timed out waiting for {method} after {timeout}s")
            try:
                line = self.lines.get(timeout=remaining)
            except queue.Empty as exc:
                raise FigmaError(f"Timed out waiting for {method} after {timeout}s") from exc
            if line is None:
                detail = "\n".join(self.stderr_lines[-10:])
                raise FigmaError(f"Figma MCP closed its stdio stream. {detail}".strip())
            try:
                response = json.loads(line)
            except json.JSONDecodeError:
                continue
            if response.get("id") == request_id:
                if "error" in response:
                    raise FigmaError(json.dumps(response["error"], ensure_ascii=False))
                return response.get("result", {})

    def call(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        timeout_seconds: int | None = None,
    ) -> Any:
        result = self.request(
            "tools/call",
            {"name": name, "arguments": arguments or {}},
            timeout_seconds=timeout_seconds,
        )
        if result.get("isError"):
            content = result.get("content", [])
            text = "\n".join(x.get("text", "") for x in content if x.get("type") == "text")
            raise FigmaError(text or f"Figma tool {name} returned an error")
        if "structuredContent" in result:
            return result["structuredContent"]
        content = result.get("content", [])
        texts = [x.get("text", "") for x in content if x.get("type") == "text"]
        if not texts:
            return result
        text = "\n".join(texts)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text

    def close(self) -> None:
        if self.process.stdin and not self.process.stdin.closed:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            # The MCP helper may stay attached; never terminate it or other processes.
            pass


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def copy_metadata_files() -> None:
    source = PREVIOUS_ROOT / "meta"
    META.mkdir(parents=True, exist_ok=True)
    for filename in META_FILES:
        source_path = source / filename
        target_path = META / filename
        if not source_path.is_file() or source_path.stat().st_size == 0:
            raise FigmaError(f"Required previous metadata file is missing or empty: {source_path}")
        if not target_path.is_file() or target_path.stat().st_size == 0:
            shutil.copy2(source_path, target_path)


def safe_component(value: str, max_length: int) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "-", value)
    cleaned = re.sub(r"\s+", "-", cleaned)
    cleaned = re.sub(r"-+", "-", cleaned).strip(" .-")
    cleaned = cleaned[:max_length].rstrip(" .-") or "node"
    if cleaned.upper() in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}:
        cleaned = "_" + cleaned
    return cleaned


def folder_slug(value: str, max_length: int = MAX_USE_CASE_SLUG) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")
    return slug[:max_length].strip("-") or "use-case"


def node_info(node: dict[str, Any]) -> dict[str, Any]:
    return {"id": node.get("id"), "name": node.get("name"), "type": node.get("type")}


def is_screen_or_state(node: dict[str, Any]) -> str | None:
    if node.get("type") != "FRAME":
        return None
    name = str(node.get("name", ""))
    if name.startswith("Screen:"):
        return "screen"
    if name.startswith("State:"):
        return "state"
    return None


def is_empty_placeholder(node: dict[str, Any]) -> bool:
    bounds = node.get("bounds") or {}
    children = node.get("children") or []
    child_count = node.get("childCount")
    empty = child_count == 0 if child_count is not None else not children
    return (
        node.get("type") == "FRAME"
        and str(node.get("name", "")) == "Frame"
        and empty
        and bounds.get("width") == 100
        and bounds.get("height") == 100
    )


def is_extra_surface(node: dict[str, Any]) -> tuple[bool, str | None]:
    if node.get("type") not in {"FRAME", "COMPONENT"}:
        return False, None
    name = str(node.get("name", ""))
    if is_screen_or_state(node) or name.startswith("Use Case:"):
        return False, None
    if is_empty_placeholder(node):
        return False, None
    if SURFACE_NAME.search(name):
        return True, "direct overlay, card, context, or standalone surface name"
    bounds = node.get("bounds") or {}
    children = node.get("children") or []
    child_count = node.get("childCount")
    nonempty = child_count > 0 if isinstance(child_count, int) else bool(children)
    width = float(bounds.get("width", 0) or 0)
    height = float(bounds.get("height", 0) or 0)
    if nonempty and width >= 300 and height >= 500:
        return True, "direct non-empty frame with standalone-surface dimensions"
    return False, None


def module_folder_for_section(section_name: str) -> str:
    try:
        return MODULE_FOLDERS[section_name]
    except KeyError as exc:
        raise FigmaError(f"Unmapped module section: {section_name}") from exc


def module_for_page_target(name: str) -> tuple[str, str]:
    lower = name.casefold()
    for section_name, folder in MODULE_FOLDERS.items():
        label = section_name.split(":", 1)[1].strip().casefold()
        if label in lower:
            return section_name, folder
    return "Page root", "10-standalone"


def ensure_inside_root(path: Path) -> None:
    try:
        path.resolve().relative_to(ROOT.resolve())
    except ValueError as exc:
        raise FigmaError(f"Output path escaped requested root: {path}") from exc


def output_path(folder: str, name: str, node_id: str, extension: str) -> Path:
    suffix = f"__{node_id.replace(':', '-')}.{extension.lower()}"
    parent = ROOT / Path(folder)
    candidate_parent_length = len(str(parent))
    label_budget = min(
        MAX_FILENAME_LABEL,
        SAFE_PATH_LENGTH - candidate_parent_length - 1 - len(suffix),
    )
    if label_budget < 4:
        raise FigmaError(f"Cannot keep output path under {SAFE_PATH_LENGTH} characters: {parent / suffix}")
    label = safe_component(name, label_budget)
    path = parent / f"{label}{suffix}"
    if len(str(path)) > SAFE_PATH_LENGTH:
        raise FigmaError(f"Output path exceeds {SAFE_PATH_LENGTH} characters: {path}")
    ensure_inside_root(path)
    return path


def use_case_slugs(section_tree: dict[str, Any], module_folder: str) -> dict[str, str]:
    slugs: dict[str, str] = {}
    used: set[str] = set()
    for child in section_tree.get("children", []) or []:
        name = str(child.get("name", ""))
        if child.get("type") != "FRAME" or not name.startswith("Use Case:"):
            continue
        label = name.split(":", 1)[1].strip()
        slug = folder_slug(label)
        if slug in used:
            suffix = child.get("id", "node").replace(":", "-")
            slug = f"{slug[: MAX_USE_CASE_SLUG - len(suffix) - 2]}__{suffix}"
        used.add(slug)
        slugs[str(child.get("id"))] = slug
    return slugs


def make_target(
    node: dict[str, Any],
    category: str,
    section: str | None,
    section_id: str | None,
    folder: str,
    parent_id: str,
    ancestor_chain: list[dict[str, Any]],
    use_case: dict[str, Any] | None = None,
    selection_reason: str | None = None,
    scan_row: dict[str, Any] | None = None,
) -> dict[str, Any]:
    node_id = str(node.get("id", ""))
    if not node_id:
        raise FigmaError(f"Target node has no id: {node.get('name')}")
    bounds = node.get("bounds") or (scan_row or {}).get("bbox")
    path = output_path(folder, str(node.get("name", "node")), node_id, "svg")
    return {
        "id": node_id,
        "name": node.get("name"),
        "section": section,
        "sectionId": section_id,
        "sectionFolder": folder,
        "type": node.get("type"),
        "category": category,
        "bounds": bounds,
        "parentId": parent_id,
        "parentName": ancestor_chain[-1].get("name") if ancestor_chain else None,
        "ancestorChain": ancestor_chain + [node_info(node)],
        "useCaseId": use_case.get("id") if use_case else None,
        "useCaseName": use_case.get("name") if use_case else None,
        "selectionReason": selection_reason,
        "format": None,
        "outputPath": path.relative_to(ROOT).as_posix(),
        "sizeBytes": 0,
        "status": "pending",
        "source": None,
        "error": None,
        "attempts": [],
    }


def make_skipped(
    node: dict[str, Any],
    reason: str,
    section: str | None,
    section_id: str | None,
    folder: str,
    parent_id: str,
    ancestor_chain: list[dict[str, Any]],
    category: str,
) -> dict[str, Any]:
    return {
        "id": node.get("id"),
        "name": node.get("name"),
        "section": section,
        "sectionId": section_id,
        "sectionFolder": folder,
        "type": node.get("type"),
        "category": category,
        "bounds": node.get("bounds"),
        "parentId": parent_id,
        "parentName": ancestor_chain[-1].get("name") if ancestor_chain else None,
        "ancestorChain": ancestor_chain + [node_info(node)],
        "useCaseId": None,
        "useCaseName": None,
        "selectionReason": None,
        "format": None,
        "outputPath": None,
        "sizeBytes": 0,
        "status": "skipped",
        "source": None,
        "error": None,
        "attempts": [],
        "skipReason": reason,
    }


def discover_targets(
    client: FigmaMcp,
    metadata: dict[str, Any],
    page_tree: dict[str, Any],
    scan: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    page = next(
        (root for root in page_tree.get("context", []) if root.get("id") == PAGE_ID),
        None,
    )
    if page is None:
        raise FigmaError(f"get_design_context did not return Page 1 {PAGE_ID}")
    page_info = node_info(page)
    scan_rows = scan.get("matchingNodes", [])
    if scan.get("count") != len(scan_rows):
        raise FigmaError(
            f"scan_nodes_by_types count mismatch: count={scan.get('count')}, rows={len(scan_rows)}"
        )
    screen_state_rows = {
        str(row["id"]): row
        for row in scan_rows
        if row.get("type") == "FRAME"
        and str(row.get("name", "")).startswith(("Screen:", "State:"))
    }
    screen_scan_count = sum(str(row.get("name", "")).startswith("Screen:") for row in screen_state_rows.values())
    state_scan_count = sum(str(row.get("name", "")).startswith("State:") for row in screen_state_rows.values())
    if screen_scan_count != EXPECTED_SCREEN_COUNT or state_scan_count != EXPECTED_STATE_COUNT:
        raise FigmaError(
            "Live Screen/State scan differed from the requested baseline: "
            f"Screen={screen_scan_count}, State={state_scan_count}"
        )

    targets: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    section_stats: list[dict[str, Any]] = []
    found_screen_state_ids: set[str] = set()

    def add_target(record: dict[str, Any]) -> None:
        node_id = str(record["id"])
        if node_id in by_id:
            existing = by_id[node_id]
            if existing["category"] != record["category"]:
                raise FigmaError(
                    f"Node {node_id} was discovered in two target categories: "
                    f"{existing['category']} and {record['category']}"
                )
            return
        by_id[node_id] = record
        targets.append(record)
        if record["category"] in {"screen", "state"}:
            found_screen_state_ids.add(node_id)

    sections = [node for node in page.get("children", []) or [] if node.get("type") == "SECTION"]
    page_children = page.get("children", []) or []
    foundation_stub = next(
        (
            node
            for node in page_children
            if node.get("type") == "FRAME"
            and str(node.get("name", "")).startswith("FOUNDATION")
        ),
        None,
    )

    if foundation_stub is None or foundation_stub.get("id") != "561:2":
        raise FigmaError("Page 1 did not contain expected foundation board 561:2")
    foundation = client.call("get_node", {"nodeId": "561:2"}, timeout_seconds=240)
    foundation_chain = [page_info, node_info(foundation)]
    foundation_folder = "00-foundation"
    foundation_children = foundation.get("children", []) or []
    for child in foundation_children:
        if child.get("type") == "FRAME":
            add_target(
                make_target(
                    child,
                    "foundation",
                    str(foundation.get("name")),
                    str(foundation.get("id")),
                    foundation_folder,
                    str(foundation.get("id")),
                    foundation_chain,
                    selection_reason="direct child frame of FOUNDATION v0 / Validated primitives",
                )
            )

    # Foundation descendants are also walked for any Screen/State node included in the scan.
    def walk_foundation(node: dict[str, Any], parent_id: str, chain: list[dict[str, Any]]) -> None:
        next_chain = chain + [node_info(node)]
        kind = is_screen_or_state(node)
        if kind:
            scan_row = screen_state_rows.get(str(node.get("id")))
            if scan_row:
                add_target(
                    make_target(
                        node,
                        kind,
                        str(foundation.get("name")),
                        str(foundation.get("id")),
                        foundation_folder,
                        parent_id,
                        chain,
                        scan_row=scan_row,
                    )
                )
        for child in node.get("children", []) or []:
            walk_foundation(child, str(node.get("id")), next_chain)

    walk_foundation(foundation, PAGE_ID, [page_info])

    for section_stub in sections:
        section_name = str(section_stub.get("name", ""))
        section_id = str(section_stub.get("id", ""))
        module_folder = module_folder_for_section(section_name)
        section_tree = client.call("get_node", {"nodeId": section_id}, timeout_seconds=240)
        slug_by_use_case = use_case_slugs(section_tree, module_folder)
        section_chain = [page_info]
        before_count = len(found_screen_state_ids)
        use_case_ids: set[str] = set()

        for direct in section_tree.get("children", []) or []:
            if direct.get("type") == "FRAME" and str(direct.get("name", "")).startswith("Use Case:"):
                use_case_ids.add(str(direct.get("id")))
                skipped.append(
                    make_skipped(
                        direct,
                        "giant Use Case wrapper board; preserved in the previous export",
                        section_name,
                        section_id,
                        module_folder,
                        section_id,
                        section_chain + [node_info(section_tree)],
                        "use_case_wrapper",
                    )
                )

        def walk_section(
            node: dict[str, Any],
            parent_id: str,
            chain: list[dict[str, Any]],
            active_use_case: dict[str, Any] | None,
        ) -> None:
            current_info = node_info(node)
            next_chain = chain + [current_info]
            is_board = (
                parent_id == section_id
                and node.get("type") == "FRAME"
                and str(node.get("name", "")).startswith("Use Case:")
            )
            child_use_case = node if is_board else active_use_case

            kind = is_screen_or_state(node)
            if kind:
                scan_row = screen_state_rows.get(str(node.get("id")))
                if scan_row:
                    folder = module_folder
                    if active_use_case:
                        slug = slug_by_use_case.get(str(active_use_case.get("id")))
                        if not slug:
                            raise FigmaError(f"Missing slug for Use Case board {active_use_case.get('id')}")
                        folder = f"{module_folder}/{slug}"
                    add_target(
                        make_target(
                            node,
                            kind,
                            section_name,
                            section_id,
                            folder,
                            parent_id,
                            chain,
                            use_case=active_use_case,
                            scan_row=scan_row,
                        )
                    )

            direct_under_section = parent_id == section_id
            direct_under_use_case = active_use_case is not None and parent_id == str(active_use_case.get("id"))
            if (
                (direct_under_section or direct_under_use_case)
                and node.get("type") in {"FRAME", "COMPONENT"}
                and not kind
                and not is_board
            ):
                selected, reason = is_extra_surface(node)
                if selected:
                    folder = module_folder
                    use_case_for_record = None
                    if direct_under_use_case and active_use_case:
                        slug = slug_by_use_case.get(str(active_use_case.get("id")))
                        if not slug:
                            raise FigmaError(f"Missing slug for Use Case board {active_use_case.get('id')}")
                        folder = f"{module_folder}/{slug}"
                        use_case_for_record = active_use_case
                    add_target(
                        make_target(
                            node,
                            "overlay_other",
                            section_name,
                            section_id,
                            folder,
                            parent_id,
                            chain,
                            use_case=use_case_for_record,
                            selection_reason=reason,
                        )
                    )

            for child in node.get("children", []) or []:
                walk_section(child, str(node.get("id")), next_chain, child_use_case)

        walk_section(section_tree, PAGE_ID, section_chain, None)
        section_stats.append(
            {
                "id": section_id,
                "name": section_name,
                "folder": module_folder,
                "useCaseBoards": len(use_case_ids),
                "screenStateNodes": len(found_screen_state_ids) - before_count,
            }
        )

    # Page-level Screen/State frames are outside the module SECTION nodes in this file.
    for stub in page_children:
        kind = is_screen_or_state(stub)
        if not kind:
            continue
        node = client.call("get_node", {"nodeId": str(stub.get("id"))}, timeout_seconds=180)
        module_hint, folder = module_for_page_target(str(node.get("name", "")))
        chain = [page_info]

        def walk_page_target(current: dict[str, Any], parent_id: str, ancestors: list[dict[str, Any]]) -> None:
            current_kind = is_screen_or_state(current)
            if current_kind:
                row = screen_state_rows.get(str(current.get("id")))
                if row:
                    add_target(
                        make_target(
                            current,
                            current_kind,
                            "Page root",
                            None,
                            folder,
                            parent_id,
                            ancestors,
                            scan_row=row,
                        )
                    )
                    if module_hint != "Page root":
                        by_id[str(current.get("id"))]["moduleHint"] = module_hint
            next_ancestors = ancestors + [node_info(current)]
            for child in current.get("children", []) or []:
                walk_page_target(child, str(current.get("id")), next_ancestors)

        walk_page_target(node, PAGE_ID, chain)

    # Direct page-level product cards are standalone surfaces; the small system icon is not.
    for stub in page_children:
        if stub.get("type") == "SECTION" or stub.get("id") == foundation_stub.get("id"):
            continue
        if is_screen_or_state(stub) or is_empty_placeholder(stub):
            continue
        selected, reason = is_extra_surface(stub)
        if not selected:
            continue
        node = client.call("get_node", {"nodeId": str(stub.get("id"))}, timeout_seconds=180)
        add_target(
            make_target(
                node,
                "overlay_other",
                "Standalone",
                PAGE_ID,
                "10-standalone",
                PAGE_ID,
                [page_info],
                selection_reason=reason,
            )
        )

    # The eight empty 100x100 placeholders are explicit skips in the requested scope.
    for stub in page_children:
        if is_empty_placeholder(stub):
            skipped.append(
                make_skipped(
                    stub,
                    "empty 100x100 placeholder frame",
                    "Standalone",
                    PAGE_ID,
                    "10-standalone",
                    PAGE_ID,
                    [page_info],
                    "placeholder",
                )
            )

    missing = sorted(set(screen_state_rows) - found_screen_state_ids)
    unexpected = sorted(found_screen_state_ids - set(screen_state_rows))
    if missing or unexpected:
        detail = [screen_state_rows[node_id] for node_id in missing]
        raise FigmaError(
            "Screen/State discovery did not match scan_nodes_by_types exactly. "
            f"Missing={json.dumps(detail, ensure_ascii=False)}; unexpected={unexpected}"
        )
    if len(found_screen_state_ids) != EXPECTED_SCREEN_COUNT + EXPECTED_STATE_COUNT:
        raise FigmaError(f"Discovered only {len(found_screen_state_ids)} Screen/State frames")

    # Preserve deterministic folder counts and detect accidental duplicate targets.
    if len({str(row["id"]) for row in targets}) != len(targets):
        raise FigmaError("Duplicate target node IDs were discovered")
    discovery = {
        "pageId": PAGE_ID,
        "currentPageId": metadata.get("currentPageId"),
        "scanFrameCount": scan.get("count"),
        "screenScanCount": screen_scan_count,
        "stateScanCount": state_scan_count,
        "screenStateIdsMatched": len(found_screen_state_ids),
        "sectionStats": section_stats,
        "useCaseBoardCount": sum(section["useCaseBoards"] for section in section_stats),
        "pageRootScreenStateCount": sum(
            row.get("category") in {"screen", "state"}
            and row.get("parentId") == PAGE_ID
            and len(row.get("ancestorChain", [])) == 2
            for row in targets
        ),
        "foundationDirectFrameCount": sum(
            row.get("category") == "foundation" for row in targets
        ),
    }
    if discovery["useCaseBoardCount"] != 31:
        raise FigmaError(f"Expected 31 Use Case wrapper boards, found {discovery['useCaseBoardCount']}")
    if discovery["foundationDirectFrameCount"] != 7:
        raise FigmaError(
            "Expected seven direct Foundation child frames, "
            f"found {discovery['foundationDirectFrameCount']}"
        )
    return targets, skipped, discovery


def valid_header(data: bytes, fmt: str) -> bool:
    if fmt == SVG_FORMAT:
        header = data[:512].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
        return header.startswith(b"<svg") or header.startswith(b"<?xml")
    if fmt == PDF_FORMAT:
        return data.startswith(b"%PDF-")
    return False


def valid_export(path: Path, fmt: str) -> tuple[bool, int]:
    try:
        data = path.read_bytes()
    except OSError:
        return False, 0
    return bool(data) and valid_header(data, fmt), len(data)


def previous_svg_lookup() -> dict[str, Path]:
    manifest_path = PREVIOUS_ROOT / "meta" / "manifest.json"
    if not manifest_path.is_file():
        raise FigmaError(f"Previous export manifest not found: {manifest_path}")
    manifest = read_json(manifest_path)
    lookup: dict[str, Path] = {}
    for row in manifest.get("nodes", []) or []:
        if row.get("status") != "exported" or row.get("format") != SVG_FORMAT:
            continue
        if str(row.get("name", "")).startswith("Use Case:"):
            continue
        node_id = str(row.get("id", ""))
        relative = row.get("outputPath")
        if not node_id or not isinstance(relative, str):
            continue
        source = (PREVIOUS_ROOT / Path(relative)).resolve()
        try:
            source.relative_to(PREVIOUS_ROOT.resolve())
        except ValueError:
            continue
        valid, size = valid_export(source, SVG_FORMAT)
        if valid and size > 0:
            lookup[node_id] = source
    return lookup


def local_previous_rows() -> dict[str, dict[str, Any]]:
    path = META / "manifest.json"
    if not path.is_file():
        return {}
    try:
        manifest = read_json(path)
    except (OSError, json.JSONDecodeError):
        return {}
    return {
        str(row.get("id")): row
        for row in manifest.get("nodes", []) or []
        if row.get("id") is not None
    }


def local_valid_output(
    row: dict[str, Any],
    old_row: dict[str, Any] | None,
    source_lookup: dict[str, Path],
) -> bool:
    candidates: list[tuple[Path, str]] = []
    if old_row:
        old_fmt = old_row.get("format")
        relative = old_row.get("outputPath")
        if old_fmt in {SVG_FORMAT, PDF_FORMAT} and isinstance(relative, str):
            candidates.append(((ROOT / Path(relative)).resolve(), old_fmt))
    candidates.extend(
        [
            (output_path(str(row["sectionFolder"]), str(row["name"]), str(row["id"]), "svg"), SVG_FORMAT),
            (output_path(str(row["sectionFolder"]), str(row["name"]), str(row["id"]), "pdf"), PDF_FORMAT),
        ]
    )
    for path, fmt in candidates:
        try:
            path.relative_to(ROOT.resolve())
        except ValueError:
            continue
        valid, size = valid_export(path, fmt)
        if not valid or size <= 0:
            continue
        source = (old_row or {}).get("source")
        if source not in {"reused", "fetched"}:
            source = "reused" if fmt == SVG_FORMAT and str(row["id"]) in source_lookup else "fetched"
        row.update(
            format=fmt,
            outputPath=path.relative_to(ROOT).as_posix(),
            sizeBytes=size,
            status="exported",
            source=source,
            error=None,
            attempts=list((old_row or {}).get("attempts") or []),
        )
        if fmt == PDF_FORMAT:
            row["fallbackFrom"] = SVG_FORMAT
        return True
    return False


def prepare_targets(
    targets: list[dict[str, Any]],
    skipped: list[dict[str, Any]],
    discovery: dict[str, Any],
    metadata: dict[str, Any],
) -> tuple[dict[str, Path], list[dict[str, Any]]]:
    source_lookup = previous_svg_lookup()
    old_rows = local_previous_rows()
    pending: list[dict[str, Any]] = []
    for row in targets:
        old_row = old_rows.get(str(row["id"]))
        if local_valid_output(row, old_row, source_lookup):
            continue
        reused_path = source_lookup.get(str(row["id"]))
        if reused_path:
            destination = output_path(
                str(row["sectionFolder"]), str(row["name"]), str(row["id"]), "svg"
            )
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(reused_path, destination)
            valid, size = valid_export(destination, SVG_FORMAT)
            if valid and size > 0:
                row.update(
                    format=SVG_FORMAT,
                    outputPath=destination.relative_to(ROOT).as_posix(),
                    sizeBytes=size,
                    status="exported",
                    source="reused",
                    error=None,
                    attempts=[{"format": SVG_FORMAT, "error": None, "note": "copied valid individual SVG"}],
                )
                continue
            row["attempts"].append({"format": SVG_FORMAT, "error": "copied source failed destination verification"})
        row["source"] = "fetched"
        pending.append(row)
    save_manifest(targets, skipped, discovery, metadata)
    return pending


def is_large(row: dict[str, Any]) -> bool:
    bounds = row.get("bounds") or {}
    width = float(bounds.get("width", 0) or 0)
    height = float(bounds.get("height", 0) or 0)
    return width > 2000 or height > 2000


def batches(rows: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    result: list[list[dict[str, Any]]] = []
    small: list[dict[str, Any]] = []
    for row in rows:
        if is_large(row):
            if small:
                result.append(small)
                small = []
            result.append([row])
            continue
        small.append(row)
        if len(small) == MAX_BATCH_SIZE:
            result.append(small)
            small = []
    if small:
        result.append(small)
    return result


def path_for_format(row: dict[str, Any], fmt: str) -> Path:
    extension = "svg" if fmt == SVG_FORMAT else "pdf"
    return output_path(str(row["sectionFolder"]), str(row["name"]), str(row["id"]), extension)


def write_export(row: dict[str, Any], fmt: str, data: bytes) -> tuple[bool, str | None, int]:
    if not data or not valid_header(data, fmt):
        return False, f"returned {fmt} data failed local header/size verification", len(data)
    path = path_for_format(row, fmt)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    except OSError as exc:
        return False, f"could not write export under output folder: {exc}", 0
    valid, size = valid_export(path, fmt)
    if not valid or size <= 0:
        return False, f"written {fmt} data failed local header/size verification", size
    row.update(
        format=fmt,
        outputPath=path.relative_to(ROOT).as_posix(),
        sizeBytes=size,
        status="exported",
        source="fetched",
        error=None,
    )
    if fmt == PDF_FORMAT:
        row["fallbackFrom"] = SVG_FORMAT
    else:
        row.pop("fallbackFrom", None)
    return True, None, size


def screenshot_batch(
    client: FigmaMcp, rows: list[dict[str, Any]], fmt: str
) -> dict[str, tuple[bool, str | None]]:
    if not rows:
        return {}
    timeout = LARGE_TIMEOUT if any(is_large(row) for row in rows) else DEFAULT_TIMEOUT
    try:
        response = client.call(
            "get_screenshot",
            {"nodeIds": [str(row["id"]) for row in rows], "format": fmt},
            timeout_seconds=timeout,
        )
    except Exception as exc:
        message = str(exc) or repr(exc)
        return {str(row["id"]): (False, message) for row in rows}
    exports = response.get("exports", []) if isinstance(response, dict) else []
    by_id = {
        str(item.get("nodeId")): item
        for item in exports
        if isinstance(item, dict) and item.get("nodeId") is not None
    }
    results: dict[str, tuple[bool, str | None]] = {}
    for row in rows:
        node_id = str(row["id"])
        item = by_id.get(node_id)
        if item is None:
            results[node_id] = (False, f"get_screenshot {fmt} response omitted node {node_id}")
            continue
        if item.get("error"):
            results[node_id] = (False, str(item["error"]))
            continue
        encoded = item.get("base64")
        if not isinstance(encoded, str) or not encoded:
            results[node_id] = (False, f"get_screenshot {fmt} response had no base64 data for {node_id}")
            continue
        if encoded.startswith("data:") and "," in encoded:
            encoded = encoded.split(",", 1)[1]
        try:
            data = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            results[node_id] = (False, f"invalid base64 {fmt} data: {exc}")
            continue
        success, error, _ = write_export(row, fmt, data)
        results[node_id] = (success, error)
    return results


def save_manifest(
    targets: list[dict[str, Any]],
    skipped: list[dict[str, Any]],
    discovery: dict[str, Any],
    metadata: dict[str, Any],
) -> None:
    all_rows = targets + skipped
    exported = [row for row in targets if row.get("status") == "exported"]
    failed = [row for row in targets if row.get("status") == "failed"]
    by_category = {
        category: sum(row.get("category") == category for row in targets)
        for category in ("screen", "state", "foundation", "overlay_other")
    }
    write_json(
        META / "manifest.json",
        {
            "fileName": metadata.get("fileName"),
            "pageId": PAGE_ID,
            "pageName": metadata.get("currentPageName"),
            "currentPageIdAtDiscovery": metadata.get("currentPageId"),
            "scan": discovery,
            "categoryCounts": by_category,
            "totals": {
                "targetCount": len(targets),
                "exported": len(exported),
                "failed": len(failed),
                "skipped": len(skipped),
                "reused": sum(row.get("source") == "reused" for row in exported),
                "newlyFetched": sum(row.get("source") == "fetched" for row in exported),
                "svg": sum(row.get("format") == SVG_FORMAT for row in exported),
                "pdfFallback": sum(row.get("format") == PDF_FORMAT for row in exported),
                "totalBytes": sum(int(row.get("sizeBytes", 0) or 0) for row in exported),
            },
            "nodes": all_rows,
        },
    )


def export_pending(
    client: FigmaMcp,
    targets: list[dict[str, Any]],
    skipped: list[dict[str, Any]],
    discovery: dict[str, Any],
    metadata: dict[str, Any],
    pending: list[dict[str, Any]],
) -> None:
    groups = batches(pending)
    svg_failed: list[dict[str, Any]] = []
    for group_index, group in enumerate(groups, 1):
        remaining = list(group)
        for attempt_number in range(1, SVG_RETRIES + 1):
            results = screenshot_batch(client, remaining, SVG_FORMAT)
            retry: list[dict[str, Any]] = []
            for row in remaining:
                success, error = results.get(str(row["id"]), (False, "get_screenshot result missing"))
                row.setdefault("attempts", []).append(
                    {"format": SVG_FORMAT, "attempt": attempt_number, "error": error}
                )
                if not success:
                    row["status"] = "pending"
                    row["error"] = error
                    retry.append(row)
            remaining = retry
            save_manifest(targets, skipped, discovery, metadata)
            if not remaining or attempt_number == SVG_RETRIES:
                break
            time.sleep(attempt_number)
        svg_failed.extend(remaining)
        print(
            f"SVG group {group_index}/{len(groups)} complete; "
            f"exported={sum(row.get('status') == 'exported' for row in targets)}; "
            f"SVG retries exhausted={len(svg_failed)}",
            flush=True,
        )

    pdf_groups = batches(svg_failed)
    for group_index, group in enumerate(pdf_groups, 1):
        results = screenshot_batch(client, group, PDF_FORMAT)
        for row in group:
            success, error = results.get(str(row["id"]), (False, "PDF fallback result missing"))
            row.setdefault("attempts", []).append({"format": PDF_FORMAT, "attempt": 1, "error": error})
            if success:
                row["error"] = None
            else:
                svg_error = next(
                    (
                        attempt.get("error")
                        for attempt in reversed(row.get("attempts", []))
                        if attempt.get("format") == SVG_FORMAT
                    ),
                    "SVG export failed",
                )
                row.update(
                    format=None,
                    outputPath=path_for_format(row, SVG_FORMAT).relative_to(ROOT).as_posix(),
                    sizeBytes=0,
                    status="failed",
                    error=f"SVG: {svg_error}; PDF: {error}",
                )
        save_manifest(targets, skipped, discovery, metadata)
        print(
            f"PDF fallback group {group_index}/{len(pdf_groups)} complete; "
            f"exported={sum(row.get('status') == 'exported' for row in targets)}",
            flush=True,
        )


def per_folder_counts(targets: list[dict[str, Any]], skipped: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    counts = {
        folder: {
            "exported": 0,
            "failed": 0,
            "skipped": 0,
            "screen": 0,
            "state": 0,
            "foundation": 0,
            "overlay_other": 0,
            "reused": 0,
            "newlyFetched": 0,
            "bytes": 0,
        }
        for folder in ALL_OUTPUT_FOLDERS
    }
    for row in targets + skipped:
        top_folder = str(row.get("sectionFolder", "unknown")).split("/", 1)[0]
        stats = counts.setdefault(top_folder, {key: 0 for key in next(iter(counts.values()))})
        status = row.get("status")
        if status in {"exported", "failed", "skipped"}:
            stats[status] += 1
        category = row.get("category")
        if category in {"screen", "state", "foundation", "overlay_other"}:
            stats[category] += 1
        if status == "exported":
            stats["bytes"] += int(row.get("sizeBytes", 0) or 0)
            if row.get("source") == "reused":
                stats["reused"] += 1
            elif row.get("source") == "fetched":
                stats["newlyFetched"] += 1
    return counts


def render_summary(
    targets: list[dict[str, Any]],
    skipped: list[dict[str, Any]],
    discovery: dict[str, Any],
    metadata: dict[str, Any],
    disk_bytes: int,
) -> str:
    exported = [row for row in targets if row.get("status") == "exported"]
    failed = [row for row in targets if row.get("status") == "failed"]
    pdf_rows = [row for row in exported if row.get("format") == PDF_FORMAT]
    category_counts = {
        category: sum(row.get("category") == category for row in targets)
        for category in ("screen", "state", "foundation", "overlay_other")
    }
    reused = sum(row.get("source") == "reused" for row in exported)
    fetched = sum(row.get("source") == "fetched" for row in exported)
    total_bytes = sum(int(row.get("sizeBytes", 0) or 0) for row in exported)
    nested = sum(
        any(str(ancestor.get("name", "")).startswith(("Screen:", "State:")) for ancestor in row.get("ancestorChain", [])[:-1])
        for row in targets
        if row.get("category") in {"screen", "state"}
    )
    folders = per_folder_counts(targets, skipped)
    lines = [
        "# Page 1 individual frame exports",
        "",
        f"Source: **{metadata.get('fileName', 'GRIP-Website Design')}**, Page 1 `{PAGE_ID}` — {metadata.get('currentPageName', '')}.",
        "",
        "## Totals",
        "",
        f"- Screen frames selected: **{category_counts['screen']}** (live scan expected {discovery['screenScanCount']}).",
        f"- State frames selected: **{category_counts['state']}** (live scan expected {discovery['stateScanCount']}).",
        f"- Foundation direct child frames: **{category_counts['foundation']}**.",
        f"- Overlay/Other direct surfaces: **{category_counts['overlay_other']}**.",
        f"- Total selected export targets: **{len(targets)}**.",
        f"- Exported: **{len(exported)}** ({sum(row.get('format') == SVG_FORMAT for row in exported)} SVG, {len(pdf_rows)} PDF fallback).",
        f"- Reused from the previous export: **{reused}**; newly fetched from Figma: **{fetched}**.",
        f"- Failed: **{len(failed)}**; skipped: **{len(skipped)}** ({sum(row.get('category') == 'use_case_wrapper' for row in skipped)} Use Case wrapper boards and {sum(row.get('category') == 'placeholder' for row in skipped)} empty placeholders).",
        f"- Screen/State scan cross-check: **{discovery['scanFrameCount']:,} FRAME nodes** total; **{discovery['screenStateIdsMatched']} of {discovery['screenScanCount'] + discovery['stateScanCount']} Screen/State IDs matched**, with **{nested} nested Screen/State frames** retained and parent IDs recorded.",
        f"- Exported files size: **{total_bytes:,} bytes ({total_bytes / (1024 * 1024):.2f} MiB)**.",
        f"- Total output directory size: **{disk_bytes:,} bytes ({disk_bytes / (1024 * 1024):.2f} MiB)**.",
        "",
        "## Per-folder counts",
        "",
        "| Folder | Screen | State | Foundation | Overlay/Other | Exported | Reused | Newly fetched | Failed | Skipped | Exported bytes |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for folder in ALL_OUTPUT_FOLDERS:
        stats = folders[folder]
        lines.append(
            f"| `{folder}/` | {stats['screen']} | {stats['state']} | {stats['foundation']} | {stats['overlay_other']} | {stats['exported']} | {stats['reused']} | {stats['newlyFetched']} | {stats['failed']} | {stats['skipped']} | {stats['bytes']:,} |"
        )
    lines.extend(["", "## Failures and PDF fallbacks", ""])
    lines.append("Failed nodes:")
    if failed:
        lines.extend(f"- `{row['id']}` {row['name']}: {row.get('error')}" for row in failed)
    else:
        lines.append("- None.")
    lines.append("")
    lines.append("PDF fallback nodes:")
    if pdf_rows:
        lines.extend(f"- `{row['id']}` {row['name']}" for row in pdf_rows)
    else:
        lines.append("- None.")
    lines.extend(
        [
            "",
            "## Scope and provenance",
            "",
            f"- The 31 full `Use Case:` boards remain preserved in `{PREVIOUS_ROOT}`; their individual child frames are exported here.",
            f"- Page 2 (`{PAGE_2_ID}`, approximately 7,347 frames) was excluded.",
            "- Page 1 stayed active. Discovery used `scan_nodes_by_types`, `get_design_context`, and `get_node`; exports used `get_screenshot` with SVG, with one PDF fallback attempt only after SVG retries failed.",
            "- The previous export directory was read only. Metadata/token/style files and valid individual SVGs were copied into this directory.",
            "- The eight empty 100x100 `Frame` placeholders and 31 giant wrapper boards are listed as skipped in `meta/manifest.json`; tiny layout subframes and the system icon component were outside the selected target rules.",
            "",
        ]
    )
    return "\n".join(lines)


def verify_and_finish(
    targets: list[dict[str, Any]],
    skipped: list[dict[str, Any]],
    discovery: dict[str, Any],
    metadata: dict[str, Any],
    client: FigmaMcp,
) -> None:
    for row in targets:
        if row.get("status") == "pending":
            row.update(status="failed", error="export ended without a result")
        if row.get("status") != "exported":
            continue
        path = ROOT / Path(str(row["outputPath"]))
        valid, size = valid_export(path, str(row.get("format")))
        if not path.is_file() or size <= 0 or not valid:
            row.update(
                status="failed",
                error=f"final verification failed: exists={path.is_file()}, sizeBytes={size}, validHeader={valid}",
                sizeBytes=size,
            )
    live_final = client.call("get_metadata")
    if live_final.get("currentPageId") != PAGE_ID:
        raise FigmaError(
            f"Active page changed during export: expected {PAGE_ID}, got {live_final.get('currentPageId')}"
        )
    save_manifest(targets, skipped, discovery, metadata)
    summary_path = ROOT / "SUMMARY.md"
    disk_bytes = 0
    for _ in range(6):
        summary_path.write_text(
            render_summary(targets, skipped, discovery, metadata, disk_bytes), encoding="utf-8"
        )
        measured = sum(path.stat().st_size for path in ROOT.rglob("*") if path.is_file())
        if measured == disk_bytes:
            break
        disk_bytes = measured
    summary_path.write_text(
        render_summary(targets, skipped, discovery, metadata, disk_bytes), encoding="utf-8"
    )
    save_manifest(targets, skipped, discovery, metadata)


def main() -> int:
    ROOT.mkdir(parents=True, exist_ok=True)
    META.mkdir(parents=True, exist_ok=True)
    copy_metadata_files()
    client: FigmaMcp | None = None
    try:
        client = FigmaMcp(FIGMA_EXE)
        metadata = client.call("get_metadata")
        if metadata.get("currentPageId") != PAGE_ID:
            raise FigmaError(
                f"Expected active Page 1 {PAGE_ID}; Figma reports {metadata.get('currentPageId')!r}. "
                "No page switch was attempted."
            )
        page_tree = client.call("get_design_context", {"depth": 2, "detail": "minimal"})
        scan = client.call("scan_nodes_by_types", {"nodeId": PAGE_ID, "types": ["FRAME"]})
        targets, skipped, discovery = discover_targets(client, metadata, page_tree, scan)
        discovery["targetCount"] = len(targets)
        discovery["skippedCount"] = len(skipped)
        print(
            f"Discovered {len(targets)} targets: "
            f"{sum(row['category'] == 'screen' for row in targets)} Screen, "
            f"{sum(row['category'] == 'state' for row in targets)} State, "
            f"{sum(row['category'] == 'foundation' for row in targets)} Foundation, "
            f"{sum(row['category'] == 'overlay_other' for row in targets)} Overlay/Other; "
            f"{len(skipped)} skipped.",
            flush=True,
        )
        pending = prepare_targets(targets, skipped, discovery, metadata)
        print(
            f"Reused {sum(row.get('source') == 'reused' for row in targets)} valid SVGs; "
            f"{len(pending)} require Figma export.",
            flush=True,
        )
        export_pending(client, targets, skipped, discovery, metadata, pending)
        verify_and_finish(targets, skipped, discovery, metadata, client)
        exported = sum(row.get("status") == "exported" for row in targets)
        failed = sum(row.get("status") == "failed" for row in targets)
        reused = sum(row.get("status") == "exported" and row.get("source") == "reused" for row in targets)
        fetched = sum(row.get("status") == "exported" and row.get("source") == "fetched" for row in targets)
        print(
            f"Finished: exported={exported}, failed={failed}, skipped={len(skipped)}, "
            f"reused={reused}, newlyFetched={fetched}.",
            flush=True,
        )
        return 0 if not failed else 2
    except Exception as exc:
        print(f"Export stopped: {exc}", file=sys.stderr, flush=True)
        return 1
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
