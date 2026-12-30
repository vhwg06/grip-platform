//! Validate only the delivery address required by the server-owned fulfillment method.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum AddressError { MissingDelivery, InvalidMethod }

pub(super) fn accepted_address<'a>(method: Option<&str>, address: &'a str) -> Result<&'a str, AddressError> {
    match method {
        Some("pickup") => Ok(""),
        Some("delivery") if (1..=550).contains(&address.trim().chars().count()) && !address.contains('\0') => Ok(address.trim()),
        Some("delivery") => Err(AddressError::MissingDelivery),
        _ => Err(AddressError::InvalidMethod),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn pickup_ignores_delivery_address() {
        assert_eq!(accepted_address(Some("pickup"), ""), Ok(""));
        assert_eq!(accepted_address(Some("pickup"), "not a delivery"), Ok(""));
    }
    #[test]
    fn delivery_requires_a_bounded_real_value() {
        assert_eq!(accepted_address(Some("delivery"), ""), Err(AddressError::MissingDelivery));
        assert_eq!(accepted_address(Some("delivery"), "  "), Err(AddressError::MissingDelivery));
        assert_eq!(accepted_address(Some("delivery"), "  Đường mẫu  "), Ok("Đường mẫu"));
        assert_eq!(accepted_address(Some("delivery"), &"a".repeat(551)), Err(AddressError::MissingDelivery));
        assert_eq!(accepted_address(Some("delivery"), "a\0b"), Err(AddressError::MissingDelivery));
    }
    #[test]
    fn unknown_method_cannot_choose_a_default() {
        assert_eq!(accepted_address(None, "123"), Err(AddressError::InvalidMethod));
        assert_eq!(accepted_address(Some("other"), "123"), Err(AddressError::InvalidMethod));
    }
}
