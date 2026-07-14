# Meridian Capital — IT Security Policy

**Effective date:** February 1, 2026
**Owner:** Information Security (CISO: Priya Raman)

## Scope

This policy applies to all employees, contractors, and interns who access Meridian Capital systems or data, on any device, from any location.

## Authentication

- Multi-factor authentication (MFA) is mandatory on every firm system, no exceptions.
- Access to finance and fund administration systems (Allvue, Investran, and the wire platform) additionally requires a firm-issued YubiKey hardware token. SMS-based codes are not accepted for these systems.
- Passwords must be at least 16 characters and must be rotated every 90 days. Password reuse across firm systems is prohibited and enforced by the identity provider.

## Devices

- All firm laptops are encrypted with BitLocker and enrolled in Intune device management. Personal laptops may never access firm systems directly.
- Screens must auto-lock after 5 minutes of inactivity. This setting is enforced centrally and may not be changed by the user.
- USB mass storage is disabled on all firm devices. Exceptions require written approval from the CISO, Priya Raman, and expire after 30 days.

## Remote access

All access from outside a Meridian office must go through the GlobalProtect VPN. Split tunneling is disabled. Public Wi-Fi may be used only with the VPN active.

## Phishing and incident reporting

- Suspected phishing emails must be reported to security@meridiancap.com within 1 hour of receipt using the "Report Phish" button in Outlook. Do not forward the email to colleagues.
- Any suspected security incident — lost device, credential compromise, unusual account activity — must be reported to the Information Security team within 24 hours. The CISO leads all incident response and decides whether to notify regulators and limited partners.
- The firm runs simulated phishing campaigns monthly. Employees who fail three simulations in a rolling 12-month period must complete remedial training within 10 business days.

## Data handling

- Fund and portfolio company data is classified as Confidential by default. Confidential data may only be shared externally through the firm's virtual data room (Datasite), never as email attachments.
- Client personally identifiable information must never be stored on local drives; it lives only in approved systems of record.

## Enforcement

Violations of this policy are reported to the Compliance Committee. Intentional circumvention of security controls is grounds for termination.
