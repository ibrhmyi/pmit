import csv
import json
from pathlib import Path

import pytest

from pmit_app.build import DISCLAIMER, GRADES, REPO, independence, json_script, public_wallets, safe_url


def test_wallets_require_explicit_address_claim_not_just_public_url(tmp_path):
    (tmp_path / "claims.csv").write_text("claim_id,url\nc1,https://example.org/report\n")
    (tmp_path / "claim_wallet_links.csv").write_text("case_id,wallet,claim_id,link_type\ncase,0x" + "a" * 40 + ",c1,address_in_claim\ncase,0x" + "b" * 40 + ",c1,resolved_handle\ncase,0x" + "c" * 40 + ",c1,source_url\n")
    assert set(public_wallets(tmp_path)) == {("case", "0x" + "a" * 40)}


def test_json_cannot_close_script_and_urls_are_allowlisted():
    result = json_script({"title": '</script><script>alert("x")</script>'})
    assert "<" not in result
    assert json.loads(result)["title"].startswith("</script>")
    assert safe_url("javascript:alert(1)") == ""
    assert safe_url("https://example.org/report")
    assert safe_url("https://user:password@example.org") == ""


def test_independent_unit_is_group_not_row():
    cases = [dict(case_id="a", benchmark_group_id="bubblemaps-military-cluster"),
             dict(case_id="b", benchmark_group_id="bubblemaps-military-cluster"),
             dict(case_id="c", benchmark_group_id="independent")]
    assert independence(cases) == {"all": 2, "without_two_groups": 1}


def test_release_is_read_only_and_app_has_no_live_public_runtime():
    workflow = (REPO / ".github/workflows/pmit-app.yml").read_text()
    assert "path: app/dist" in workflow
    assert "pmit_app.forward" not in workflow and "pmit_app.resolve" not in workflow
    for path in (REPO / "app/static").glob("*.js"):
        assert "fetch(" not in path.read_text()
        assert "WebSocket" not in path.read_text()
