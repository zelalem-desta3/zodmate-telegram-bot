# Zodmate – AI Companion & Soulmate Finder (Telegram Bot)

Multilingual (**English, አማርኛ, Español, العربية, 中文, Français**) Telegram bot combining:
1. **Zodmate AI Romantic Companion** powered by Google Gemini (`google-genai`).
2. **Privacy-First Real-Person Discovery & Matchmaking** with mandatory 10-step onboarding and 5-second video selfie verification.
3. **Section 25 Safety, Evidence & Permanent Ban System** including 12-category reporting, multi-file evidence, underage protection holds, audited Safety & Reports Dashboard, `banned_identifiers` re-registration blocks, `/appeal`, and Emergency Safety Controls.
4. **Targeted Admin Announcements** supporting **All Users** (`/announce`), **Single User** (`/announce_user`), **Selected Users** (`/announce_selected`), and **Filtered Users** (`/announce_filter`), plus interactive `/admin` wizard.

## Quick Start (All-in-One Setup)

1. Create a bot with `@BotFather` in Telegram (`/newbot`) and copy your HTTP API token.
2. Run the all-in-one setup wizard (or simply start the launcher script below, which runs it automatically on first launch):
   ```bash
   python3 setup_bot.py
   ```
   `setup_bot.py` writes `.env`, verifies your token with Telegram (`getMe`), syncs public member commands + descriptions (keeping admin/safety commands hidden), initializes all 23 SQLite tables in `data/zodmate.db`, and runs the unit test suite.
3. Start the bot:
   - **Windows:** double-click `start_windows.bat`
   - **Linux/macOS:** `chmod +x start_linux.sh && ./start_linux.sh`
4. Run unit tests manually anytime:
   ```bash
   python3 -m unittest discover -s tests -v
   ```

## Core Architecture & Safety Guarantees

- **Dual-Layer Identity Privacy:** Public profiles (`get_public_profile`) strictly hide Telegram account IDs, `@username`, and phone numbers. Private identity access (`get_private_identity_for_admin`) requires `identity` RBAC capability and writes to `audit_logs`.
- **Honest Verification Disclosures:** Telegram's Bot API does not prove whether a submitted video was recorded live using the camera vs. uploaded from the device gallery. Automated format/duration checks pass submissions to human administrators (`verification_admin` / `admin` / `super_admin`). Automated biometric liveness is never claimed unless an external provider is integrated.
- **Consent-Based Matchmaking & VIP Fairness:** VIP membership enhances discovery ranking only; it never guarantees a match or overrides reciprocal preferences, age limits, blocks, safety holds, or consent.
- **Section 25 Safety & Enforcement:**
  - `safety_admin`, `moderator`, `admin`, and `super_admin` roles investigate reports in `/safety`.
  - Evidence retrieval logs every access to `evidence_access_logs` and prevents auto-forwarding of suspected minor/CSAM media.
  - Permanent banning (`permanent_ban` capability) is restricted to `super_admin` and `safety_admin`, requires a written reason, terminates active matches/requests, blocks re-registration via `banned_identifiers`, locks out the AI companion, and supports `/appeal` review without auto-restoration.
