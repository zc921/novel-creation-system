import pytest

from src.compliance.gateway import ComplianceGateway


@pytest.fixture
def gateway():
    return ComplianceGateway()


def test_compliance_pass(gateway):
    result = gateway.quick_scan("这是一段正常的文字内容，没有任何违规信息")
    assert result["passed"] is True


def test_forbidden_patterns(gateway):
    result = gateway.check_forbidden_patterns("这段内容包含色情低俗信息")
    assert result["passed"] is False


def test_content_length_check(gateway):
    result = gateway.check_content_length("短文", min_len=100, max_len=10000)
    assert result["passed"] is False
    assert "过短" in result["issues"][0]


def test_content_length_pass(gateway):
    result = gateway.check_content_length("a" * 500, min_len=100, max_len=10000)
    assert result["passed"] is True
