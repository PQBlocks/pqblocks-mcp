"""Robustness and honesty tests: hostile stdio input, bounded checker, no compliance claim."""

import json
import re
import subprocess
import sys

import pytest

from pqblocks_mcp import catalog
from pqblocks_mcp.server import check_config

INSTALL_ALLOWED = re.compile(r"^(pip install pqblocks[\w-]*|npm install @pqblocks/[\w-]+)$")


def _serve(raw: bytes):
    proc = subprocess.run([sys.executable, "-I", "-m", "pqblocks_mcp.server", "--stdio-fallback"],
                          input=raw, capture_output=True, timeout=60)
    return proc, [json.loads(line) for line in proc.stdout.decode().splitlines()]


def test_stdio_survives_hostile_input_and_keeps_serving():
    raw = (b"[1,2]\n5\n\"x\"\nnot json\n\xff\xfe\n" + b"[" * 100000 + b"\n"
           + b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":"x"}\n'
           + b'{"jsonrpc":"2.0","id":2,"method":"ping"}\n')
    proc, replies = _serve(raw)
    assert proc.returncode == 0, proc.stderr.decode()[-400:]
    by_id = {r.get("id"): r for r in replies}
    assert by_id[2]["result"] == {}
    assert by_id[1]["error"]["code"] == -32602
    codes = [r["error"]["code"] for r in replies if r.get("id") is None]
    assert -32700 in codes and -32600 in codes


@pytest.mark.parametrize("args", [{"code_or_config": 5}, None, [1], {"code_or_config": None}])
def test_tool_arguments_are_validated_not_crashed(args):
    msg = {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
           "params": {"name": "check_config", "arguments": args}}
    proc, replies = _serve((json.dumps(msg) + "\n").encode())
    assert proc.returncode == 0
    assert replies[0]["error"]["code"] == -32602
    assert "object has no attribute" not in replies[0]["error"]["message"]


def test_check_config_makes_no_compliance_claim():
    for text in ("", "x=1", "RC4 and TLS 1.0", "openssl genrsa 2048"):
        res = check_config(text)
        assert "compliant" not in res
        assert "no_known_patterns_found" in res


def test_check_config_rejects_oversized_input():
    res = check_config("a" * 300_000)
    assert "error" in res and res["findings"] == []


def test_check_config_caps_findings():
    res = check_config("RSA\n" * 5000)
    assert len(res["findings"]) <= 200
    assert res["truncated"] is True and res["findings_count"] == 5000


@pytest.mark.parametrize("text,label", [
    ('alg = "RS256"', "RSA"), ('alg = "PS384"', "RSA"), ("openssl genrsa 2048", "RSA"),
    ('alg = "EdDSA"', "Ed25519 / Ed448 (alone)"), ("TLS_AES_128_GCM_SHA256", "AES-128"),
    ("hashlib.new('sha_1')", "SHA-1"),
])
def test_check_config_catches_common_spellings(text, label):
    assert label in {f["algorithm"] for f in check_config(text)["findings"]}


@pytest.mark.parametrize("text", ['sig = "Ed25519+ML-DSA-65"', 'kem = "X25519+Kyber768"', 'k = "x25519-mlkem768"'])
def test_check_config_does_not_flag_the_hybrids_it_recommends(text):
    assert check_config(text)["findings"] == []


def test_catalog_install_lines_are_allowlisted():
    for p in catalog.packages():
        assert INSTALL_ALLOWED.match(p["install"]), (p["package"], p["install"])


@pytest.mark.parametrize("text,label", [
    ('kex="X25519"; sig="ML-DSA-65"', "X25519 (alone)"),
    ('kem="ML-KEM-768" legacy_sig="Ed25519"', "Ed25519 / Ed448 (alone)"),
    ('{"kex":"X25519","kem2":"Kyber"}', "X25519 (alone)"),
])
def test_check_config_still_flags_classical_next_to_an_unrelated_pq_name(text, label):
    assert label in {f["algorithm"] for f in check_config(text)["findings"]}


@pytest.mark.parametrize("text", ["ML-DSA-65+Ed25519", "Ed25519+ML-DSA-65", "ML-KEM-768 + X25519",
                                  "X25519MLKEM768", "x25519_kyber768"])
def test_check_config_accepts_adjacent_hybrids_in_either_order(text):
    assert check_config(text)["findings"] == []


def test_check_config_jwt_algorithm_names_are_case_sensitive_prose_is_not_flagged():
    assert check_config("the ps512 and rs256 variables")["findings"] == []


def test_get_snippet_accepts_a_null_framework():
    msg = {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
           "params": {"name": "get_snippet", "arguments": {"package": "pqblocks-core", "framework": None}}}
    _, replies = _serve((json.dumps(msg) + "\n").encode())
    assert "error" not in replies[0] and replies[0]["result"]["isError"] is False


def test_oversized_line_is_refused_and_the_next_message_is_still_served():
    raw = b"a" * 1_000_001 + b"\n" + b'{"jsonrpc":"2.0","id":9,"method":"ping"}\n'
    proc, replies = _serve(raw)
    assert proc.returncode == 0
    assert replies[0]["error"]["code"] == -32600
    assert replies[1] == {"jsonrpc": "2.0", "id": 9, "result": {}}
