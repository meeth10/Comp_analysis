from backend.app.providers.fx import FrankfurterFXProvider

def test_identity_fx_conversion_is_deterministic_without_network():
    rate = FrankfurterFXProvider().get_rate("USD", "USD")
    assert rate["rate"] == 1.0
    assert rate["source"] == "identity"
