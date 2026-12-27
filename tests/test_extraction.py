"""Unit tests for ExtractionAgent (phone/upi/email/url/wallet/alias/location)."""

from app.agents.extraction_agent import ExtractionAgent


def test_extract_all_core_indicator_types() -> None:
    agent = ExtractionAgent()
    text = (
        "My name is Rajesh Kumar from Bengaluru. Reach me on +91 9876543210 or "
        "desk@example-fraud.test. Pay via demo.pay@ybl or send USDT to "
        "0x71C7656EC7ab88b098defB751B7401B5f6d8976F. "
        "Track here: https://fake-shop.example/order?id=42"
    )
    items = agent.extract(text, source_message_id=99, use_llm=False)
    by_type: dict[str, list[dict]] = {}
    for item in items:
        by_type.setdefault(item["indicator_type"], []).append(item)

    assert "phone" in by_type
    assert any(i["normalized_value"] == "9876543210" for i in by_type["phone"])

    assert "upi" in by_type
    assert any(i["normalized_value"] == "demo.pay@ybl" for i in by_type["upi"])

    assert "email" in by_type
    assert any(i["normalized_value"] == "desk@example-fraud.test" for i in by_type["email"])
    # Ensure email is NOT duplicated as a UPI ID
    assert not any(i["value"].lower() == "desk@example-fraud" for i in by_type.get("upi", []))

    assert "url" in by_type
    assert any("fake-shop.example/order?id=42" in i["value"] for i in by_type["url"])

    assert "wallet" in by_type
    assert any(i["value"] == "0x71C7656EC7ab88b098defB751B7401B5f6d8976F" for i in by_type["wallet"])

    assert "alias" in by_type
    assert "location" in by_type

    # Every indicator must carry source_message_id and valid classification
    for item in items:
        assert item["source_message_id"] == 99
        assert item["classification"] in {"observed", "claim", "inference"}


def test_extract_tron_and_btc_wallets() -> None:
    agent = ExtractionAgent()
    text = "TRX wallet: TNPeeaaFB7K9cmo4uQpcU32zGK8G1NYqeL and BTC: bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"
    items = agent.extract(text, source_message_id=7, use_llm=False)
    wallets = [i["value"] for i in items if i["indicator_type"] == "wallet"]
    assert "TNPeeaaFB7K9cmo4uQpcU32zGK8G1NYqeL" in wallets
    assert "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4" in wallets
