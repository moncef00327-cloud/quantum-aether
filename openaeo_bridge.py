"""Import OpenAEO scores and serve a read-only, owner-only MCP summary."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

from flask import Response, current_app, jsonify, request


PRODUCTS = {"crypto-check": "فحص العملات الرقمية", "mcp-audit": "تدقيق TLS لخوادم MCP"}
PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26")
RATIO = re.compile(r"[0-9]{1,6}/[0-9]{1,6}")
MAX_BYTES = 5_000_000
TOOL = {
    "name": "get_openaeo_summary",
    "description": "Read the latest imported OpenAEO results for a Quantum Aether product.",
    "inputSchema": {
        "type": "object",
        "properties": {"product": {"type": "string", "enum": list(PRODUCTS)}},
        "required": ["product"],
        "additionalProperties": False,
    },
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}


def _load(path):
    with path.open("rb") as stream:
        contents = stream.read(MAX_BYTES + 1)
    if len(contents) > MAX_BYTES:
        raise ValueError("OpenAEO JSON exceeds the import limit.")
    return json.loads(contents)


def _ratio(value):
    if not isinstance(value, str) or not RATIO.fullmatch(value):
        return None
    numerator, denominator = map(int, value.split("/"))
    return value if numerator <= denominator else None


def normalize(document):
    if not isinstance(document, dict) or not isinstance(document.get("summary"), dict):
        raise ValueError("Expected an OpenAEO results.json document with a summary.")
    brand = document.get("brand")
    summary = document["summary"]
    answers = summary.get("answers")
    named = _ratio(summary.get("brand_named"))
    cited = _ratio(summary.get("own_site_cited"))
    if (not isinstance(brand, str) or not brand.strip() or type(answers) is not int
            or not 0 <= answers <= 999999 or not named or not cited
            or any(int(ratio.split("/")[1]) != answers for ratio in (named, cited))):
        raise ValueError("Invalid OpenAEO brand or discovery counts.")
    engines = {}
    raw_engines = summary.get("by_engine")
    if isinstance(raw_engines, dict):
        for engine, row in list(raw_engines.items())[:25]:
            if isinstance(row, dict):
                engines[engine[:50]] = {
                    "mentioned": _ratio(row.get("named")),
                    "cited": _ratio(row.get("own_site_cited")),
                    "recommended": _ratio(row.get("recommended")),
                }
    reviewed = _ratio(summary.get("recommended_lists_filled"))
    return {
        "brand": brand.strip()[:120],
        "imported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "answers": answers,
        "mentioned": named,
        "cited": cited,
        "reviewed": reviewed,
        "recommended": _ratio(summary.get("brand_recommended")),
        "engines": engines,
    }


def _path(data_dir, product):
    if product not in PRODUCTS:
        raise ValueError("Unknown OpenAEO product.")
    return Path(data_dir) / f"openaeo-{product}.json"


def latest(data_dir, product):
    try:
        snapshot = _load(_path(data_dir, product))
    except (OSError, ValueError):
        return None
    return snapshot if isinstance(snapshot, dict) else None


def import_results(source, data_dir, product):
    snapshot = normalize(_load(source))
    destination = _path(data_dir, product)
    with NamedTemporaryFile(dir=destination.parent, mode="w", encoding="utf-8", delete=False) as output:
        temporary = Path(output.name)
        try:
            json.dump(snapshot, output, ensure_ascii=False)
            output.flush()
            temporary.chmod(0o644)
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)
    return snapshot


def mcp_response(data_dir):
    origin = request.headers.get("Origin")
    public = urlsplit(current_app.config["PUBLIC_URL"])
    if origin and origin != f"{public.scheme}://{public.netloc}":
        return Response(status=403)
    if not request.is_json:
        return Response(status=415)
    msg = request.get_json(silent=True)

    def reply(result=None, *, code=None, message=None, request_id=None):
        data = {"jsonrpc": "2.0", "id": request_id}
        if code is None:
            data["result"] = result
        else:
            data["error"] = {"code": code, "message": message}
        return jsonify(data)

    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return reply(code=-32600, message="Invalid JSON-RPC request")
    if "id" not in msg:
        return Response(status=202)
    request_id = msg["id"]
    if type(request_id) not in (str, int):
        return reply(code=-32600, message="Invalid request ID")
    version = request.headers.get("MCP-Protocol-Version")
    if version and version not in PROTOCOLS:
        return Response(status=400)
    method = msg["method"]
    params = msg.get("params", {})
    if not isinstance(params, dict):
        return reply(code=-32602, message="Expected a params object", request_id=request_id)
    if method == "initialize":
        proposed = params.get("protocolVersion")
        result = {"protocolVersion": proposed if proposed in PROTOCOLS else PROTOCOLS[0],
                  "capabilities": {"tools": {"listChanged": False}},
                  "serverInfo": {"name": "quantum-aether-openaeo", "version": "1.0.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call":
        args = params.get("arguments")
        if (params.get("name") != TOOL["name"] or not isinstance(args, dict)
                or set(args) != {"product"} or not isinstance(args["product"], str)
                or args["product"] not in PRODUCTS):
            return reply(code=-32602, message="Expected get_openaeo_summary and a known product", request_id=request_id)
        product = args["product"]
        snapshot = latest(data_dir, product)
        payload = {"product": product, "status": "ready" if snapshot else "awaiting_import", "summary": snapshot}
        result = {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                  "structuredContent": payload}
    else:
        return reply(code=-32601, message="Method not found", request_id=request_id)
    return reply(result, request_id=request_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--product", choices=PRODUCTS, required=True)
    parser.add_argument("--data-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        summary = import_results(args.results, args.data_dir, args.product)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
