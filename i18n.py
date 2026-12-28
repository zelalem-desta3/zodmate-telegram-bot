"""Multilingual (English, Amharic, Spanish, Arabic, Chinese, French) localization strings for Zodmate."""

from __future__ import annotations

from typing import Dict

SUPPORTED_LANGUAGES = ("en", "am", "es", "ar", "zh", "fr")

LANGUAGE_NAMES: Dict[str, str] = {
    "en": "English",
    "am": "አማርኛ",
    "es": "Español",
    "ar": "العربية",
    "zh": "中文",
    "fr": "Français",
}

PURPOSE_CODES = (
    "serious_relationship",
    "blind_date",
    "sex_only",
    "online_talking_friend",
    "friend_zone",
    "like_like",
)

GENDER_CODES = ("woman", "man", "non_binary")
INTEREST_CODES = ("women", "men", "everyone")
HOBBY_PRESETS = (
    "Coffee",
    "Music",
    "Travel",
    "Sports",
    "Cooking",
    "Movies",
    "Books",
    "Art",
)

REPORT_CATEGORIES = (
    "scam_fraud",
    "underage",
    "sexual_exploitation",
    "sexual_harassment",
    "fake_impersonation",
    "catfishing",
    "threats_blackmail",
    "abusive_content",
    "harassment_stalking",
    "suspicious_money",
    "illegal_dangerous",
    "other_safety",
)

STRINGS: Dict[str, Dict[str, str]] = {
    "en": {
        "choose_language": (
            "Welcome to <b>Zodmate — AI Companion &amp; Soulmate Finder</b>.\n\n"
            "Please select your preferred language (English · አማርኛ · Español · العربية · 中文 · Français):"
        ),
        "privacy_notice": (
            "<b>Privacy, Safety &amp; 18+ Policy</b>\n\n"
            "Before you begin, please review and accept our rules:\n"
            "• <b>18+ Only:</b> You must be at least 18 years old. Underage accounts are strictly prohibited.\n"
            "• <b>Identity Protection:</b> Other members never see your Telegram username, "
            "phone number, or Telegram ID. Private identity data is accessible strictly to authorized administrators and audited.\n"
            "• <b>Mandatory Verification:</b> Real-person discovery unlocks only after completing "
            "your profile and passing the 5-second video selfie review.\n"
            "• <b>Safety &amp; Zero Exploitation:</b> Scams, threats, blackmail, impersonation, and sexual exploitation lead to permanent banning.\n"
            "• <b>AI Transparency:</b> Zodmate AI Companion is an artificial intelligence, not a human.\n\n"
            "Do you confirm you are 18+ and accept these terms?"
        ),
        "btn_accept_privacy": "I am 18+ & Accept",
        "btn_decline_privacy": "Decline",
        "privacy_declined": (
            "Registration cancelled. You can return anytime with /start when you are ready to accept."
        ),
        "ask_photo": (
            "<b>Step 1/10 — Profile Photo</b>\n"
            "Please send a clear photo of yourself for your profile."
        ),
        "invalid_photo": "Please send an image photo (not a file or text).",
        "ask_name": (
            "<b>Step 2/10 — Display Name</b>\n"
            "What name would you like other members to see? (2–40 characters)"
        ),
        "invalid_name": "Please enter a valid display name between 2 and 40 characters.",
        "ask_age": (
            "<b>Step 3/10 — Your Age</b>\n"
            "Please type your age in years (must be <b>18 or older</b>)."
        ),
        "underage_error": (
            "Zodmate is strictly for adults aged 18 and older. You cannot register if you are under 18."
        ),
        "invalid_age": "Please enter a valid age between 18 and 99.",
        "ask_gender": "<b>Step 4/10 — Your Gender</b>\nSelect how you identify:",
        "gender_woman": "Woman",
        "gender_man": "Man",
        "gender_non_binary": "Non-binary",
        "ask_interested_in": (
            "<b>Step 5/10 — Who You Want to Meet</b>\n"
            "Select the gender of people you are interested in meeting:"
        ),
        "interest_women": "Women",
        "interest_men": "Men",
        "interest_everyone": "Everyone",
        "ask_city": (
            "<b>Step 6/10 — City / Location</b>\n"
            "Type your city or general area (e.g., Addis Ababa, Bole, or London). "
            "Never share your exact home address."
        ),
        "invalid_city": "Please enter a city or general area (2–60 characters).",
        "ask_bio": (
            "<b>Step 7/10 — Short Personal Bio</b>\n"
            "Write a short introduction about yourself (10–300 characters)."
        ),
        "invalid_bio": "Please write a bio between 10 and 300 characters.",
        "ask_purposes": (
            "<b>Step 8/10 — Relationship Purpose</b>\n"
            "Select one or more purposes you are looking for, then tap <b>Confirm Purposes</b>:"
        ),
        "purpose_need_one": "Please select at least one relationship purpose.",
        "btn_confirm_purposes": "Confirm Purposes",
        "purpose_serious_relationship": "Serious relationship",
        "purpose_blind_date": "Blind date",
        "purpose_sex_only": "Sex only (18+ consensual)",
        "purpose_online_talking_friend": "Online talking friend",
        "purpose_friend_zone": "Friend zone / friendship",
        "purpose_like_like": "Like-like / let's see where it goes",
        "ask_min_age": (
            "<b>Step 9/10 — Preferred Minimum Age</b>\n"
            "Enter the minimum age you want to discover (18–99):"
        ),
        "ask_max_age": (
            "<b>Step 9/10 — Preferred Maximum Age</b>\n"
            "Enter the maximum age you want to discover ({min_age}–99):"
        ),
        "invalid_age_range": "Please enter a valid age between {min_val} and {max_val}.",
        "ask_video_selfie": (
            "<b>Step 10/10 — 5-Second Video Selfie Verification</b>\n\n"
            "Please record a short <b>video selfie (~5 seconds)</b> using Telegram's camera "
            "(either a round video message or a short camera video).\n\n"
            "<i>Honesty note:</i> Recording directly with your camera is strongly preferred. "
            "Because Telegram's Bot API does not prove whether a video was captured live vs. uploaded, "
            "submitted videos pass automated format/duration checks and then go to an administrator "
            "for review. Automated biometric liveness is not claimed unless a dedicated third-party "
            "provider is connected."
        ),
        "invalid_video": (
            "Please send a video or Telegram video note (round video) around 3–12 seconds long."
        ),
        "video_too_short_or_long": (
            "Your video is {duration}s. Please send a short selfie video between 3 and 12 seconds "
            "(target ~5 seconds)."
        ),
        "verification_submitted": (
            "<b>Profile Complete &amp; Verification Submitted!</b>\n\n"
            "Automated format checks: <b>Passed</b> ({duration}s).\n"
            "Status: <b>Pending Review</b>.\n\n"
            "Real-person discovery will unlock as soon as your verification is approved. "
            "In the meantime, you can already chat with <b>Zodmate AI Companion</b> or contact Admin!"
        ),
        "verification_approved_dm": (
            "<b>Verification Approved!</b>\n"
            "Your profile is now verified. You can open <b>Discover People</b> from the main menu."
        ),
        "verification_rejected_dm": (
            "<b>Verification Rejected</b>\n"
            "Reason: {reason}\n\n"
            "Please tap /verify to submit a fresh ~5-second video selfie."
        ),
        "main_menu": (
            "<b>Zodmate Main Menu</b>\n"
            "Verification: <b>{ver_status}</b> · Membership: <b>{vip_label}</b>\n"
            "Choose an option below:"
        ),
        "menu_ai": "AI Companion",
        "menu_discover": "Discover People",
        "menu_manual_match": "Manual Matchmaking",
        "menu_my_profile": "My Profile",
        "menu_likes": "Likes",
        "menu_mutual_likes": "Mutual Likes",
        "menu_matches": "My Matches",
        "menu_requests": "Message Requests",
        "menu_private_messages": "Private Messages",
        "menu_contact_admin": "Contact Admin",
        "menu_vip": "VIP Membership",
        "menu_subscription": "My Subscription",
        "menu_settings": "Settings",
        "menu_help": "Privacy and Safety",
        "menu_blocked": "Blocked Users",
        "menu_report_user": "Report a User",
        "menu_emergency_safety": "Emergency Safety Controls",
        "menu_verify": "Resubmit Video Verification",
        "discovery_locked": (
            "<b>Real-Person Discovery Locked</b>\n"
            "You must complete registration and pass video selfie verification before browsing profiles.\n"
            "Current verification status: <b>{ver_status}</b>."
        ),
        "suspended_notice": (
            "Your account is currently restricted/suspended for safety review. Reason: {reason}"
        ),
        "banned_notice": (
            "<b>Account Permanently Banned</b>\n"
            "Your Zodmate account has been permanently removed for violating platform safety rules.\n"
            "Reason: {reason}\n\n"
            "Re-registration with this Telegram account is blocked. If eligible, you may submit one appeal via /appeal."
        ),
        "discovery_empty": (
            "No compatible verified profiles are available right now.\n"
            "Matches require reciprocal age preferences, gender preferences, and recent activity. "
            "Check back soon or adjust your filters."
        ),
        "profile_card": (
            "<b>{name}, {age}</b>{vip_tag}\n"
            "City: {city}\n"
            "Verification: {verified_label}\n"
            "Activity: {activity_label}\n"
            "Looking for: {purposes}\n"
            "Hobbies: {interests}\n\n"
            "{bio}"
        ),
        "verified_yes": "Verified Video Selfie",
        "verified_no": "Unverified",
        "activity_recent": "Active recently",
        "activity_today": "Active today",
        "activity_week": "Active this week",
        "activity_inactive": "Inactive",
        "btn_like": "Like",
        "btn_dislike": "Dislike",
        "btn_pass": "Pass",
        "btn_msg_request": "Send Message Request",
        "btn_why_match": "Why this match?",
        "why_match_header": "Compatibility: {score}% (confidence {confidence}%)\n\n{reasons}",
        "btn_block": "Block",
        "btn_report": "Report User",
        "btn_back_menu": "Main Menu",
        "liked_recorded": "Like sent privately. Moving to next profile...",
        "disliked_recorded": "Passed on profile. Moving to next profile...",
        "passed_recorded": "Skipped for now. Moving to next profile...",
        "mutual_match_notify": (
            "<b>It's a Mutual Match!</b>\n\n"
            "You and <b>{peer_name}, {peer_age}</b> ({peer_city}) liked each other.\n"
            "Your Telegram identities remain completely hidden — tap below to chat privately via Zodmate."
        ),
        "btn_open_chat": "Open Private Conversation",
        "ask_request_media": (
            "<b>Pre-Match Message Request to {peer_name}</b>\n\n"
            "Send a <b>text message</b>, <b>voice message</b>, or <b>video message</b> now.\n"
            "Your identity stays hidden. {peer_name} must accept before a conversation opens.\n\n"
            "Send /cancel to abort."
        ),
        "request_sent": "Message request delivered privately to {peer_name}.",
        "request_incoming": (
            "<b>New Message Request</b>\n"
            "From: <b>{sender_name}, {sender_age}</b> ({sender_city})\n"
            "Looking for: {purposes}\n"
            "Type: {media_type}\n\n"
            "Accept to open an anonymous private conversation via Zodmate, or Decline."
        ),
        "btn_accept_req": "Accept Request",
        "btn_decline_req": "Decline",
        "request_accepted_recipient": (
            "Request accepted! You can now chat privately with <b>{peer_name}</b>."
        ),
        "request_accepted_sender": (
            "<b>Message Request Accepted!</b>\n"
            "<b>{peer_name}</b> accepted your request. Tap below to chat privately via Zodmate."
        ),
        "request_declined": "Message request declined.",
        "chat_started": (
            "<b>Private Relay Chat with {peer_name}</b>\n"
            "Type and send your <b>text, voice, or video message</b> right below — Zodmate will "
            "deliver it privately to {peer_name}.\n\n"
            "Your Telegram username, ID, and phone number stay hidden unless you tap "
            "<b>Share My Telegram Link</b> below.\n"
            "Tap <b>Report User</b> if anything feels unsafe, or <b>Leave Chat</b> when done."
        ),
        "btn_share_tg_link": "Share My Telegram Link",
        "btn_open_telegram_dm": "Message {handle} on Telegram",
        "tg_link_shared_self": (
            "Your Telegram contact link (<b>{handle}</b>) has been shared with <b>{peer_name}</b>."
        ),
        "tg_link_shared_peer": (
            "<b>{peer_name}</b> shared their Telegram contact link (<b>{handle}</b>).\n"
            "Tap the button below to open a direct Telegram chat!"
        ),
        "btn_leave_chat": "Leave Chat",
        "chat_relayed_prefix": "<b>{sender_name}:</b> ",
        "chat_peer_unavailable": "This conversation is no longer active or messaging is paused.",
        "no_matches": "You don't have any active conversations yet. Try Discover People!",
        "no_pending_requests": "You have no pending incoming message requests.",
        "choose_conversation": "<b>Your Private Conversations</b>\nTap a match or accepted chat to reply:",
        "blocked_confirmed": "User blocked. They will no longer appear in discovery or message you.",
        # Section 25: Reporting & Evidence
        "report_choose_category": (
            "<b>Report User — Select Safety Category</b>\n"
            "Your identity stays strictly confidential and is never shared with the reported user."
        ),
        "rep_cat_scam_fraud": "1. Suspected scam or fraud",
        "rep_cat_underage": "2. Underage user (below 18)",
        "rep_cat_sexual_exploitation": "3. Suspected sexual offender / exploitation",
        "rep_cat_sexual_harassment": "4. Sexual harassment / unwanted sexual messages",
        "rep_cat_fake_impersonation": "5. Fake profile or impersonation",
        "rep_cat_catfishing": "6. Catfishing or misleading identity",
        "rep_cat_threats_blackmail": "7. Threats, intimidation, or blackmail",
        "rep_cat_abusive_content": "8. Sharing inappropriate or abusive content",
        "rep_cat_harassment_stalking": "9. Harassment or stalking",
        "rep_cat_suspicious_money": "10. Asking for money suspiciously",
        "rep_cat_illegal_dangerous": "11. Sharing illegal or dangerous content",
        "rep_cat_other_safety": "12. Other safety concerns",
        "ask_report_reason": (
            "<b>Describe What Happened</b>\n"
            "Please explain the incident in your own words (minimum 10 characters, or /cancel)."
        ),
        "ask_report_evidence": (
            "<b>Attach Supporting Evidence (Optional, Multiple Allowed)</b>\n\n"
            "You may now send screenshots, photos, short videos, voice/audio recordings, documents, "
            "forwarded bot messages, or extra text notes.\n"
            "<i>Important: Never send explicit images as evidence of age or involving minors.</i>\n\n"
            "When finished, tap <b>Submit Report</b>."
        ),
        "evidence_added": "Evidence item #{count} attached privately. Send another item or tap Submit Report.",
        "btn_submit_report": "Submit Report",
        "report_submitted_ref": (
            "<b>Report Submitted Privately</b>\n"
            "Reference: <code>{ref}</code>\n"
            "Priority: <b>{severity}</b> · Evidence items: <b>{count}</b>\n\n"
            "Your identity is hidden from the reported user. Authorized Zodmate safety administrators have been notified."
        ),
        "report_rate_limited": "You have reached the 24-hour report limit. Contact Admin if this is an emergency.",
        "report_duplicate": "You already submitted a recent report for this user and category. Our safety team is reviewing it.",
        "emergency_menu": (
            "<b>Emergency Safety Controls</b>\n"
            "Immediate protective options:\n"
            "• Incoming messages paused: <b>{paused}</b>\n"
            "• Profile hidden from discovery: <b>{hidden}</b>"
        ),
        "ai_intro": (
            "<b>Zodmate — AI Romantic Companion</b>\n\n"
            "<i>Disclosure: I am Zodmate, an AI companion powered by Gemini — I am not a real person.</i>\n\n"
            "I'm here whenever you want warm, playful, romantic, or thoughtful conversation in "
            "English or Amharic. What's on your mind tonight?\n\n"
            "Send /menu anytime to return to the main menu, or /reset_ai to start a fresh topic."
        ),
        "ai_missing_key": (
            "Zodmate AI Companion requires GEMINI_API_KEY to be configured in the server environment."
        ),
        "ai_reset_done": "Our AI conversation memory has been cleared. Let's start fresh!",
        "settings_menu": (
            "<b>Settings</b>\n"
            "Name: {name} ({age})\n"
            "City: {city}\n"
            "Age Range: {min_age}–{max_age}\n"
            "Language: {lang}\n"
            "VIP Badge Visible: {vip_badge}\n"
            "Profile Hidden: {hidden}\n"
            "Verification: {ver_status}"
        ),
        "btn_switch_lang": "Language: EN / አማ / ES / AR / 中文 / FR",
        "btn_edit_age_range": "Edit Age Range",
        "btn_edit_bio": "Edit Bio",
        "btn_edit_purposes": "Edit Purposes",
        "btn_edit_interests": "Edit Interests",
        "btn_toggle_vip_badge": "Toggle VIP Badge",
        "btn_toggle_hide_profile": "Hide / Show Profile",
        "btn_delete_account": "Delete My Account",
        "confirm_delete": (
            "<b>Delete Account Permanently?</b>\n"
            "This deletes your profile, matches, messages, and verification records from Zodmate."
        ),
        "btn_confirm_delete": "Yes, Delete Everything",
        "btn_cancel_delete": "Cancel",
        "account_deleted": "Your Zodmate account and data have been permanently deleted. Send /start to join again.",
        "status_unsubmitted": "Not Submitted",
        "status_pending": "Pending Review",
        "status_approved": "Approved",
        "status_rejected": "Rejected",
        "admin_only": "This command is restricted to configured administrators.",
        "cancelled": "Cancelled. Returning to main menu.",
        "contact_admin_intro": (
            "<b>Contact Zodmate Administrator</b>\n\n"
            "Send a private message to report an issue, request help, ask a question, or submit a complaint.\n"
            "Your conversation history with Admin appears below. Type your message now (or /cancel):"
        ),
        "contact_admin_sent": "Message delivered to Zodmate Admin ({timestamp}). Delivery status: Delivered.",
        "admin_reply_banner": "<b>Reply from Zodmate Administrator</b> ({timestamp}):\n\n{text}",
        "admin_announcement_banner": "<b>Official Announcement from Zodmate</b> ({timestamp}):\n\n{text}",
        "vip_overview": (
            "<b>VIP Membership</b>\n\n"
            "VIP enhances your visibility and ranking in discovery, AI-assisted matchmaking, and advanced filters.\n"
            "<i>Note: VIP priority improves ranking only; it never guarantees a match or overrides another member's preferences, age limits, blocks, or consent.</i>\n\n"
            "Current tier: <b>{tier}</b>\n"
            "Select a plan below:"
        ),
        "my_subscription": (
            "<b>My Subscription</b>\n"
            "Tier: <b>{tier}</b>\n"
            "Status: <b>{status}</b>\n"
            "Expires: <b>{expires}</b>\n"
            "VIP Badge: <b>{badge}</b>"
        ),
        "vip_renew_reminder": (
            "<b>VIP Renewal Reminder</b>\n"
            "Your Zodmate VIP membership expires in {days_left} day(s) on {expires_at}. Open VIP Membership to renew."
        ),
        "manual_match_menu": (
            "<b>Manual Matchmaking</b>\n"
            "Explore verified profiles using custom filters (respecting reciprocal preferences, blocks, and consent).\n"
            "Active filters: {filters}"
        ),
        "mutual_likes_header": "<b>Mutual Likes</b>\nProfiles where you and the other member liked each other:",
        "mutual_likes_empty": "No mutual likes yet. Keep exploring Discover People or Manual Matchmaking!",
        "likes_header": "<b>Your Sent Likes</b>\nProfiles you have liked (others' private likes are never exposed):",
        "likes_empty": "You haven't liked any profiles yet.",
        "intro_proposal": (
            "<b>Curated Introduction from Zodmate</b>\n\n"
            "You have been recommended for a private introduction with <b>{peer_name}, {peer_age}</b> ({peer_city}).\n"
            "Looking for: {purposes}\n\n"
            "<i>{note}</i>\n\n"
            "Both members must accept before a private relay chat opens. Your Telegram identity stays hidden."
        ),
        "intro_accepted_wait": "Introduction accepted! Waiting for {peer_name} to respond.",
        "intro_both_accepted": (
            "<b>Introduction Confirmed!</b>\n"
            "Both you and <b>{peer_name}</b> accepted. Tap below to chat privately via Zodmate."
        ),
        "intro_declined": "Introduction declined. Your decision is private.",
        "blocked_list_header": "<b>Blocked Users</b>\nTap a user to unblock:",
        "blocked_list_empty": "You have not blocked any users.",
        "btn_skip_photo": "Skip Photo",
        "ask_photo_verification": "<b>Lightweight Photo Verification</b>\nPlease send one clear selfie photo so an admin can verify your account.",
        "onboarding_fast_completed": "<b>Registration Complete!</b>\nYour profile is now ready. Video verification is currently paused by the administrator.",
        "btn_remove_photo": "Remove My Photo",
        "photo_removed": "Your profile photo has been removed.",
        "btn_edit_photo": "Change / Edit Photo",
        "ask_edit_photo": "<b>Update Profile Photo</b>\nSend a new clear photo of yourself to replace or update your current profile picture (you can edit it anytime, even after verification):",
        "photo_updated": "Your profile photo has been updated.",
        "btn_open_mini_app": "Open Zodmate App",
        "ask_hobbies": (
            "<b>Hobbies &amp; Interests</b>\n"
            "Tap your hobbies below (or type custom comma-separated hobbies, e.g. <i>Jazz, Hiking, Photography</i>):"
        ),
        "btn_confirm_hobbies": "Confirm Hobbies",
    },
    "am": {
        "choose_language": (
            "እንኳን ወደ <b>ዞድሜት (Zodmate) — የAI ፍቅር ጓደኛ እና እውነተኛ የትዳር/ጓደኝነት መገናኛ</b> በደህና መጡ።\n\n"
            "እባክዎ የሚፈልጉትን ቋንቋ ይምረጡ:"
        ),
        "privacy_notice": (
            "<b>የግላዊነት፣ የደህንነት እና 18+ ፖሊሲ</b>\n\n"
            "ከመጀመርዎ በፊት እነዚህን ህጎች ያንብቡ እና ይቀበሉ:\n"
            "• <b>18+ ብቻ:</b> እድሜዎ ቢያንስ 18 ዓመት መሆን አለበት። ከ18 በታች መለያዎች በጥብቅ የተከለከሉ ናቸው።\n"
            "• <b>የማንነት ጥበቃ:</b> ሌሎች አባላት የእርስዎን የቴሌግራም username፣ ስልክ ቁጥር ወይም Telegram ID በፍጹም አያዩም።\n"
            "• <b>ግዴታ ማረጋገጫ:</b> እውነተኛ ሰዎችን ማየት የሚችሉት መገለጫዎን ሲያጠናቅቁ እና የ5 ሰከንድ ቪዲዮ ማረጋገጫ ሲጸድቅ ብቻ ነው።\n"
            "• <b>ደህንነት እና ጥበቃ:</b> ማጭበርበር፣ ማስፈራራት፣ ጥቁር ማስገደድ (blackmail) እና የወሲብ ብዝበዛ በቋሚነት ያሳግዳል።\n"
            "• <b>AI ግልጽነት:</b> ዞድሜት AI ጓደኛ አርቲፊሻል ኢንተለጀንስ ነው እንጂ እውነተኛ ሰው አይደለም።\n\n"
            "18+ መሆንዎን እና እነዚህን ህጎች ይቀበላሉ?"
        ),
        "btn_accept_privacy": "18+ ነኝ እና እቀበላለሁ",
        "btn_decline_privacy": "አልቀበልም",
        "privacy_declined": "ምዝገባው ተሰርዟል። ዝግጁ ሲሆኑ /start ብለው መመለስ ይችላሉ።",
        "ask_photo": (
            "<b>ደረጃ 1/10 — የመገለጫ ፎቶ</b>\n"
            "እባክዎ ለመገለጫዎ ግልጽ የሆነ የራስዎን ፎቶ ይላኩ።"
        ),
        "invalid_photo": "እባክዎ መደበኛ ፎቶ ይላኩ (ጽሑፍ ወይም ፋይል አይሁን)።",
        "ask_name": (
            "<b>ደረጃ 2/10 — የመጠሪያ ስም</b>\n"
            "ሌሎች አባላት እንዲያዩት የሚፈልጉትን ስም ይጻፉ (ከ2–40 ፊደላት)።"
        ),
        "invalid_name": "እባክዎ ከ2 እስከ 40 ፊደላት ያለው ትክክለኛ ስም ያስገቡ።",
        "ask_age": (
            "<b>ደረጃ 3/10 — እድሜ</b>\n"
            "እድሜዎን በቁጥር ይጻፉ (<b>18 ወይም ከዚያ በላይ</b> መሆን አለበት)።"
        ),
        "underage_error": "ዞድሜት ለ18 ዓመት እና ከዚያ በላይ አዋቂዎች ብቻ ነው። ከ18 በታች ከሆኑ መመዝገብ አይችሉም።",
        "invalid_age": "እባክዎ ከ18 እስከ 99 መካከል ትክክለኛ እድሜ ያስገቡ።",
        "ask_gender": "<b>ደረጃ 4/10 — ጾታዎ</b>\nጾታዎን ይምረጡ:",
        "gender_woman": "ሴት",
        "gender_man": "ወንድ",
        "gender_non_binary": "ሌላ / Non-binary",
        "ask_interested_in": (
            "<b>ደረጃ 5/10 — ማግኘት የሚፈልጉት</b>\n"
            "ለመተዋወቅ የሚፈልጉትን የሰዎች ጾታ ይምረጡ:"
        ),
        "interest_women": "ሴቶች",
        "interest_men": "ወንዶች",
        "interest_everyone": "ሁሉም",
        "ask_city": (
            "<b>ደረጃ 6/10 — ከተማ / አካባቢ</b>\n"
            "ከተማዎን ወይም አካባቢዎን ይጻፉ (ለምሳሌ አዲስ አበባ፣ ቦሌ)። ትክክለኛ የቤት አድራሻ አይጻፉ።"
        ),
        "invalid_city": "እባክዎ ከ2–60 ፊደላት ያለው ከተማ ወይም አካባቢ ያስገቡ።",
        "ask_bio": (
            "<b>ደረጃ 7/10 — አጭር መግለጫ (Bio)</b>\n"
            "ስለራስዎ አጭር መግለጫ ይጻፉ (ከ10–300 ፊደላት)።"
        ),
        "invalid_bio": "እባክዎ ከ10 እስከ 300 ፊደላት ያለው መግለጫ ይጻፉ።",
        "ask_purposes": (
            "<b>ደረጃ 8/10 — የግንኙነት ዓላማ</b>\n"
            "የሚፈልጉትን አንድ ወይም ከዚያ በላይ ይምረጡ እና <b>ዓላማዎችን አረጋግጥ</b> ይጫኑ:"
        ),
        "purpose_need_one": "እባክዎ ቢያንስ አንድ የግንኙነት ዓላማ ይምረጡ።",
        "btn_confirm_purposes": "ዓላማዎችን አረጋግጥ",
        "purpose_serious_relationship": "ቁምነገር ያለው ግንኙነት / ትዳር",
        "purpose_blind_date": "ብላይንድ ዴት (Blind date)",
        "purpose_sex_only": "የግብረ-ሥጋ ግንኙነት ብቻ (18+ በፈቃድ)",
        "purpose_online_talking_friend": "በኦንላይን የምንወያይበት ጓደኛ",
        "purpose_friend_zone": "ፍሬንድ ዞን / መደበኛ ጓደኝነት",
        "purpose_like_like": "እንተዋወቅና ወዴት እንደሚሄድ እንይ",
        "ask_min_age": (
            "<b>ደረጃ 9/10 — ዝቅተኛ የዕድሜ ምርጫ</b>\n"
            "ማግኘት የሚፈልጉትን ዝቅተኛ እድሜ ያስገቡ (18–99):"
        ),
        "ask_max_age": (
            "<b>ደረጃ 9/10 — ከፍተኛ የዕድሜ ምርጫ</b>\n"
            "ማግኘት የሚፈልጉትን ከፍተኛ እድሜ ያስገቡ ({min_age}–99):"
        ),
        "invalid_age_range": "እባክዎ ከ {min_val} እስከ {max_val} መካከል ትክክለኛ እድሜ ያስገቡ።",
        "ask_video_selfie": (
            "<b>ደረጃ 10/10 — የ5 ሰከንድ ቪዲዮ ሰልፊ ማረጋገጫ</b>\n\n"
            "እባክዎ የራስዎን አጭር <b>የቪዲዮ ሰልፊ (~5 ሰከንድ)</b> በቴሌግራም ካሜራ ቀርጸው ይላኩ።\n\n"
            "<i>ግልጽ ማሳሰቢያ:</i> በካሜራ በቀጥታ መቅረጽ ይመከራል። የቴሌግራም Bot API ቪዲዮው በቀጥታ መቀረጹን ወይም ከጋለሪ መጫኑን "
            "ማረጋገጥ ስለማይችል፣ ቪዲዮዎ አውቶማቲክ የርዝመት ምርመራ ካለፈ በኋላ በአስተዳዳሪ (Admin) ይገመገማል።"
        ),
        "invalid_video": "እባክዎ ከ3–12 ሰከንድ የሚረዝም ቪዲዮ ወይም ክብ የቴሌግራም ቪዲዮ መልዕክት ይላኩ።",
        "video_too_short_or_long": (
            "የላኩት ቪዲዮ {duration} ሰከንድ ነው። እባክዎ ከ3 እስከ 12 ሰከንድ (በግምት 5 ሰከንድ) የሆነ ቪዲዮ ይላኩ።"
        ),
        "verification_submitted": (
            "<b>ምዝገባዎ ተጠናቋል እና ማረጋገጫዎ ተልኳል!</b>\n\n"
            "አውቶማቲክ ምርመራ: <b>አልፏል</b> ({duration} ሰከንድ)።\n"
            "ሁኔታ: <b>በግምገማ ላይ (Pending)</b>\n\n"
            "ማረጋገጫዎ እንደጸደቀ እውነተኛ ሰዎችን ማየት ይችላሉ። እስከዚያው ድረስ ከ<b>ዞድሜት AI ጓደኛ</b> ጋር መወያየት ይችላሉ!"
        ),
        "verification_approved_dm": (
            "<b>ማረጋገጫዎ ጸድቋል!</b>\n"
            "መገለጫዎ አሁን ተረጋግጧል። ከዋናው ሜኑ <b>ሰዎችን አግኝ</b> የሚለውን መክፈት ይችላሉ።"
        ),
        "verification_rejected_dm": (
            "<b>ማረጋገጫዎ አልጸደቀም</b>\n"
            "ምክንያት: {reason}\n\n"
            "እባክዎ /verify በመላክ አዲስ ~5 ሰከንድ ቪዲዮ ሰልፊ ይላኩ።"
        ),
        "main_menu": (
            "<b>የዞድሜት ዋና ሜኑ</b>\n"
            "ማረጋገጫ: <b>{ver_status}</b> · አባልነት: <b>{vip_label}</b>\n"
            "የሚፈልጉትን አገልግሎት ይምረጡ:"
        ),
        "menu_ai": "AI ጓደኛ (Zodmate)",
        "menu_discover": "ሰዎችን አግኝ (Discover)",
        "menu_manual_match": "በምርጫ ማግኛ (Manual Match)",
        "menu_my_profile": "መገለጫዬ (My Profile)",
        "menu_likes": "የወደድኳቸው (Likes)",
        "menu_mutual_likes": "ሁለቱም የወደዱ (Mutual Likes)",
        "menu_matches": "የተገናኙኝ (Matches)",
        "menu_requests": "የመልዕክት ጥያቄዎች",
        "menu_private_messages": "የግል መልዕክቶች",
        "menu_contact_admin": "አስተዳዳሪን ያነጋግሩ",
        "menu_vip": "VIP አባልነት",
        "menu_subscription": "የእኔ ምዝገባ",
        "menu_settings": "ቅንብሮች (Settings)",
        "menu_help": "ግላዊነት እና ደህንነት",
        "menu_blocked": "የታገዱ ተጠቃሚዎች",
        "menu_report_user": "ተጠቃሚን ሪፖርት አድርግ",
        "menu_emergency_safety": "አስቸኳይ የደህንነት መቆጣጠሪያ",
        "menu_verify": "የቪዲዮ ማረጋገጫ እንደገና ላክ",
        "discovery_locked": (
            "<b>ሰዎችን ማግኘት ተዘግቷል</b>\n"
            "ሰዎችን ከማየትዎ በፊት ምዝገባዎን ማጠናቀቅ እና የቪዲዮ ሰልፊ ማረጋገጫ ማለፍ አለብዎት።\n"
            "የአሁኑ ሁኔታ: <b>{ver_status}</b>"
        ),
        "suspended_notice": "መለያዎ ለደህንነት ግምገማ ለጊዜው ታግዷል። ምክንያት: {reason}",
        "banned_notice": (
            "<b>መለያዎ በቋሚነት ታግዷል</b>\n"
            "የዞድሜት ደህንነት ህጎችን በመጣስ ምክንያት መለያዎ በቋሚነት ተሰርዟል።\n"
            "ምክንያት: {reason}\n\n"
            "በዚህ የቴሌግራም መለያ እንደገና መመዝገብ አይቻልም። የሚፈቀድ ከሆነ በ /appeal ይግባኝ ማቅረብ ይችላሉ።"
        ),
        "discovery_empty": (
            "በአሁኑ ጊዜ ከምርጫዎ ጋር የሚስማሙ የተረጋገጡ መገለጫዎች የሉም።\n"
            "ተዛማጅነት በሁለቱም ወገን እድሜ፣ ጾታ እና ንቁነት ላይ የተመሰረተ ነው። ቆይተው ይሞክሩ።"
        ),
        "profile_card": (
            "<b>{name}, {age}</b>{vip_tag}\n"
            "ከተማ: {city}\n"
            "ማረጋገጫ: {verified_label}\n"
            "ንቁነት: {activity_label}\n"
            "የሚፈልጉት: {purposes}\n"
            "የትርፍ ጊዜ ማሳለፊያ: {interests}\n\n"
            "{bio}"
        ),
        "verified_yes": "በቪዲዮ የተረጋገጠ",
        "verified_no": "ያልተረጋገጠ",
        "activity_recent": "በቅርቡ ንቁ",
        "activity_today": "ዛሬ ንቁ",
        "activity_week": "በዚህ ሳምንት ንቁ",
        "activity_inactive": "ንቁ ያልሆነ",
        "btn_like": "ወደድኩት (Like)",
        "btn_dislike": "አልወደድኩትም",
        "btn_pass": "እለፍ (Pass)",
        "btn_msg_request": "የመልዕክት ጥያቄ ላክ",
        "btn_why_match": "ለምን ይህ ግጥሚያ?",
        "why_match_header": "ተስማሚነት: {score}% (እርግጠኝነት {confidence}%)\n\n{reasons}",
        "btn_block": "አግድ (Block)",
        "btn_report": "ሪፖርት አድርግ",
        "btn_back_menu": "ዋና ሜኑ",
        "liked_recorded": "Like ተመዝግቧል። ወደ ቀጣዩ መገለጫ...",
        "disliked_recorded": "አልተመረጠም። ወደ ቀጣዩ መገለጫ...",
        "passed_recorded": "ለአሁን ታልፏል። ወደ ቀጣዩ መገለጫ...",
        "mutual_match_notify": (
            "<b>እንኳን ደስ አለዎት! ሁለታችሁም ተዋዳችኋል (Match)!</b>\n\n"
            "እርስዎ እና <b>{peer_name}, {peer_age}</b> ({peer_city}) ተመራርጣችኋል።\n"
            "የቴሌግራም ማንነታችሁ ሙሉ በሙሉ የተጠበቀ ነው — በዞድሜት በኩል በሚስጥር ለመወያየት ከታች ይጫኑ።"
        ),
        "btn_open_chat": "የግል ውይይት ክፈት",
        "ask_request_media": (
            "<b>ለ {peer_name} የመልዕክት ጥያቄ ይላኩ</b>\n\n"
            "አሁን <b>የጽሑፍ መልዕክት</b>፣ <b>የድምጽ መልዕክት</b> ወይም <b>የቪዲዮ መልዕክት</b> ይላኩ።\n"
            "ማንነትዎ አይታይም። {peer_name} ሲቀበሉት ውይይቱ ይከፈታል።\n\n"
            "ለመሰረዝ /cancel ይላኩ።"
        ),
        "request_sent": "የመልዕክት ጥያቄዎ ለ {peer_name} በሚስጥር ተልኳል።",
        "request_incoming": (
            "<b>አዲስ የመልዕክት ጥያቄ</b>\n"
            "ከ: <b>{sender_name}, {sender_age}</b> ({sender_city})\n"
            "የሚፈልጉት: {purposes}\n"
            "ዓይነት: {media_type}\n\n"
            "በዞድሜት በኩል በሚስጥር ለመወያየት 'ተቀበል' ይበሉ ወይም 'ውድቅ አድርግ' ይበሉ።"
        ),
        "btn_accept_req": "ጥያቄውን ተቀበል",
        "btn_decline_req": "ውድቅ አድርግ",
        "request_accepted_recipient": "ጥያቄው ተቀባይነት አግኝቷል! አሁን ከ <b>{peer_name}</b> ጋር በሚስጥር መወያየት ይችላሉ።",
        "request_accepted_sender": (
            "<b>የመልዕክት ጥያቄዎ ተቀባይነት አግኝቷል!</b>\n"
            "<b>{peer_name}</b> ጥያቄዎን ተቀብለዋል። በዞድሜት በኩል ለመወያየት ከታች ይጫኑ።"
        ),
        "request_declined": "የመልዕክት ጥያቄው ውድቅ ተደርጓል።",
        "chat_started": (
            "<b>ከ {peer_name} ጋር የግል ውይይት</b>\n"
            "አሁን ከዚህ በታች <b>የጽሑፍ፣ የድምጽ ወይም የቪዲዮ መልዕክት</b> ይጻፉ እና ይላኩ — ዞድሜት ለ {peer_name} ያደርሰዋል።\n\n"
            "ከታች <b>የቴሌግራም ሊንኬን አጋራ</b> ካልተጫኑ በስተቀር የቴሌግራም username፣ ID እና ስልክ ቁጥርዎ አይታይም።\n"
            "አስጊ ነገር ካለ <b>ሪፖርት አድርግ</b> ወይም ሲጨርሱ <b>ውይይቱን ውጣ</b> ይጫኑ።"
        ),
        "btn_share_tg_link": "የቴሌግራም ሊንኬን አጋራ",
        "btn_open_telegram_dm": "በቴሌግራም {handle} ን ያናግሩ",
        "tg_link_shared_self": "የቴሌግራም መገኛ ሊንክዎ (<b>{handle}</b>) ለ <b>{peer_name}</b> ተጋርቷል።",
        "tg_link_shared_peer": "<b>{peer_name}</b> የቴሌግራም መገኛ ሊንካቸውን (<b>{handle}</b>) አጋርተዋል።\nበቀጥታ በቴሌግራም መልዕክት ለመላክ ከታች ያለውን ቁልፍ ይጫኑ!",
        "btn_leave_chat": "ውይይቱን ውጣ",
        "chat_relayed_prefix": "<b>{sender_name}:</b> ",
        "chat_peer_unavailable": "ይህ ውይይት ከአሁን በኋላ ንቁ አይደለም።",
        "no_matches": "እስካሁን ንቁ ውይይቶች የሉም። 'ሰዎችን አግኝ' ይሞክሩ!",
        "no_pending_requests": "ምንም በመጠባበቅ ላይ ያሉ የመልዕክት ጥያቄዎች የሉዎትም።",
        "choose_conversation": "<b>የግል ውይይቶችዎ</b>\nለመመለስ ውይይት ይምረጡ:",
        "blocked_confirmed": "ተጠቃሚው ታግዷል። ከአሁን በኋላ አይታዩዎትም እና መልዕክት መላክ አይችሉም።",
        "report_choose_category": (
            "<b>ተጠቃሚን ሪፖርት ያድርጉ — ምክንያቱን ይምረጡ</b>\n"
            "የእርስዎ ማንነት በሚስጥር ይጠበቃል፤ ለተከሰሰው ሰው በፍጹም አይገለጽም።"
        ),
        "rep_cat_scam_fraud": "1. የማጭበርበር ወይም የስካም ጥርጣሬ",
        "rep_cat_underage": "2. ከ18 ዓመት በታች ተጠቃሚ",
        "rep_cat_sexual_exploitation": "3. የወሲብ ወንጀል ወይም ብዝበዛ ጥርጣሬ",
        "rep_cat_sexual_harassment": "4. የወሲብ ትንኮሳ / ያልተፈለገ የወሲብ መልዕክት",
        "rep_cat_fake_impersonation": "5. ሀሰተኛ መገለጫ / ማንነት መስረቅ",
        "rep_cat_catfishing": "6. አሳሳች ማንነት (Catfishing)",
        "rep_cat_threats_blackmail": "7. ዛቻ፣ ማስፈራራት ወይም ጥቁር ማስገደድ",
        "rep_cat_abusive_content": "8. አግባብ ያልሆነ ወይም ስድብ ይዘት",
        "rep_cat_harassment_stalking": "9. ትንኮሳ ወይም ክትትል (Stalking)",
        "rep_cat_suspicious_money": "10. በአጠራጣሪ ሁኔታ ገንዘብ መጠየቅ",
        "rep_cat_illegal_dangerous": "11. ህገ-ወጥ ወይም አደገኛ ይዘት ማጋራት",
        "rep_cat_other_safety": "12. ሌላ የደህንነት ስጋት",
        "ask_report_reason": (
            "<b>የተፈጠረውን ይግለጹ</b>\n"
            "እባክዎ የተፈጠረውን በራስዎ ቃላት ይጻፉ (ቢያንስ 10 ፊደላት፣ ወይም /cancel)።"
        ),
        "ask_report_evidence": (
            "<b>ደጋፊ ማስረጃ ያያይዙ (አማራጭ፣ ብዙ መላክ ይቻላል)</b>\n\n"
            "ስክሪንሾት፣ ፎቶ፣ አጭር ቪዲዮ፣ የድምጽ መልዕክት፣ ሰነድ ወይም የተላለፉ መልዕክቶችን መላክ ይችላሉ።\n"
            "<i>ማሳሰቢያ: የዕድሜ ማረጋገጫ ወይም ህጻናትን የሚመለከት ግልጽ የወሲብ ምስል አይላኩ።</i>\n\n"
            "ሲጨርሱ <b>ሪፖርቱን ላክ</b> ይጫኑ።"
        ),
        "evidence_added": "ማስረጃ #{count} በሚስጥር ተያይዟል። ሌላ ይላኩ ወይም 'ሪፖርቱን ላክ' ይጫኑ።",
        "btn_submit_report": "ሪፖርቱን ላክ",
        "report_submitted_ref": (
            "<b>ሪፖርትዎ በሚስጥር ተልኳል</b>\n"
            "መለያ ቁጥር: <code>{ref}</code>\n"
            "ደረጃ: <b>{severity}</b> · ማስረጃዎች: <b>{count}</b>\n\n"
            "ማንነትዎ ከተጠቆመው ሰው የተደበቀ ነው። የዞድሜት ደህንነት አስተዳዳሪዎች ማሳወቂያ ደርሷቸዋል።"
        ),
        "report_rate_limited": "የ24 ሰዓት የሪፖርት ገደብ ደርሰዋል። አስቸኳይ ከሆነ አስተዳዳሪን ያነጋግሩ።",
        "report_duplicate": "ለዚህ ተጠቃሚ በዚህ ምድብ በቅርቡ ሪፖርት ልከዋል። የደህንነት ቡድናችን እየገመገመው ነው።",
        "emergency_menu": (
            "<b>አስቸኳይ የደህንነት መቆጣጠሪያዎች</b>\n"
            "• መልዕክቶች ቆመዋል: <b>{paused}</b>\n"
            "• መገለጫ ተደብቋል: <b>{hidden}</b>"
        ),
        "ai_intro": (
            "<b>ዞድሜት — የAI ፍቅር ጓደኛ</b>\n\n"
            "<i>ማሳሰቢያ: እኔ ዞድሜት ነኝ፣ በGemini የሚሰራ AI ጓደኛ እንጂ እውነተኛ ሰው አይደለሁም።</i>\n\n"
            "በአማርኛም ሆነ በእንግሊዝኛ ሞቅ ያለ፣ አፍቃሪ፣ ተጫዋች እና አሳቢ ውይይት ለማድረግ ዝግጁ ነኝ። "
            "ዛሬ ምን እያሰቡ ነው?\n\n"
            "ወደ ዋናው ሜኑ ለመመለስ /menu ወይም አዲስ ውይይት ለመጀመር /reset_ai ይላኩ።"
        ),
        "ai_missing_key": "ዞድሜት AI ጓደኛ እንዲሰራ GEMINI_API_KEY በአገልጋዩ environment variables ውስጥ መቀመጥ አለበት።",
        "ai_reset_done": "የAI ውይይት ማህደረ ትውስታ ተጸድቷል። አዲስ ውይይት እንጀምር!",
        "settings_menu": (
            "<b>ቅንብሮች</b>\n"
            "ስም: {name} ({age})\n"
            "ከተማ: {city}\n"
            "የዕድሜ ምርጫ: {min_age}–{max_age}\n"
            "ቋንቋ: {lang}\n"
            "VIP ባጅ ይታይ: {vip_badge}\n"
            "መገለጫ ተደብቋል: {hidden}\n"
            "ማረጋገጫ: {ver_status}"
        ),
        "btn_switch_lang": "ቋንቋ: EN / አማ / ES / AR / 中文 / FR",
        "btn_edit_age_range": "የዕድሜ ምርጫ አስተካክል",
        "btn_edit_bio": "መግለጫ (Bio) አስተካክል",
        "btn_edit_purposes": "ዓላማዎችን አስተካክል",
        "btn_edit_interests": "ፍላጎቶችን አስተካክል",
        "btn_toggle_vip_badge": "VIP ባጅ አሳይ/ደብቅ",
        "btn_toggle_hide_profile": "መገለጫ ደብቅ / አሳይ",
        "btn_delete_account": "መለያዬን ሰርዝ",
        "confirm_delete": (
            "<b>መለያዎን በቋሚነት ይሰርዙ?</b>\n"
            "ይህ መገለጫዎን፣ ውይይቶችዎን እና የማረጋገጫ መረጃዎን ከዞድሜት ሙሉ በሙሉ ያጠፋል።"
        ),
        "btn_confirm_delete": "አዎ፣ ሁሉንም ሰርዝ",
        "btn_cancel_delete": "ተው",
        "account_deleted": "የዞድሜት መለያዎ እና መረጃዎ በቋሚነት ተሰርዟል። እንደገና ለመቀላቀል /start ይላኩ።",
        "status_unsubmitted": "አልተላከም",
        "status_pending": "በግምገማ ላይ",
        "status_approved": "ጸድቋል",
        "status_rejected": "ውድቅ ተደርጓል",
        "admin_only": "ይህ ትዕዛዝ ለአስተዳዳሪዎች ብቻ የተፈቀደ ነው።",
        "cancelled": "ተሰርዟል። ወደ ዋናው ሜኑ በመመለስ ላይ።",
        "contact_admin_intro": (
            "<b>የዞድሜት አስተዳዳሪን በግል ያነጋግሩ</b>\n\n"
            "ችግር ለማሳወቅ፣ እርዳታ ለመጠየቅ፣ ጥያቄ ለመጠየቅ ወይም ቅሬታ ለማቅረብ መልዕክት ይጻፉ።\n"
            "የውይይት ታሪክዎ ከታች ይታያል። መልዕክትዎን አሁን ይጻፉ (ወይም /cancel):"
        ),
        "contact_admin_sent": "መልዕክትዎ ለዞድሜት አስተዳዳሪ ደርሷል ({timestamp})።",
        "admin_reply_banner": "<b>ከዞድሜት አስተዳዳሪ የተላከ ምላሽ</b> ({timestamp}):\n\n{text}",
        "admin_announcement_banner": "<b>ከዞድሜት የተላለፈ ይፋዊ ማስታወቂያ</b> ({timestamp}):\n\n{text}",
        "vip_overview": (
            "<b>VIP አባልነት</b>\n\n"
            "VIP በመገለጫ ማግኛ (Discovery) እና በAI እገዛ በሚደረግ ማገናኘት ውስጥ ቅድሚያ ደረጃ ይሰጥዎታል።\n"
            "<i>ማሳሰቢያ: VIP ቅድሚያ ደረጃን ያሻሽላል እንጂ Match አያረጋግጥም፤ እንዲሁም የሌሎች ሰዎችን ፈቃድ ወይም ምርጫ አይጥስም።</i>\n\n"
            "የአሁኑ ደረጃ: <b>{tier}</b>\n"
            "እቅድ ይምረጡ:"
        ),
        "my_subscription": (
            "<b>የእኔ ምዝገባ</b>\n"
            "ደረጃ: <b>{tier}</b>\n"
            "ሁኔታ: <b>{status}</b>\n"
            "የሚያበቃበት ቀን: <b>{expires}</b>\n"
            "VIP ባጅ: <b>{badge}</b>"
        ),
        "vip_renew_reminder": (
            "<b>የVIP ማደሻ ማስታወሻ</b>\n"
            "የዞድሜት VIP አባልነትዎ በ {days_left} ቀን ውስጥ ({expires_at}) ያበቃል።"
        ),
        "manual_match_menu": (
            "<b>በምርጫ ማግኛ (Manual Matchmaking)</b>\n"
            "የተረጋገጡ መገለጫዎችን በራስዎ መስፈርት ያስሱ።\n"
            "ንቁ ማጣሪያዎች: {filters}"
        ),
        "mutual_likes_header": "<b>ሁለቱም የወደዱ (Mutual Likes)</b>\nእርስዎ እና ሌላኛው አባል የተመራረጣችሁባቸው መገለጫዎች:",
        "mutual_likes_empty": "እስካሁን ሁለቱም የወደዱ መገለጫዎች የሉም።",
        "likes_header": "<b>የወደዷቸው (Your Sent Likes)</b>\nእርስዎ Like ያደረጉባቸው መገለጫዎች:",
        "likes_empty": "እስካሁን ማንንም Like አላደረጉም።",
        "intro_proposal": (
            "<b>ከዞድሜት የተመረጠ የመተዋወቂያ ግብዣ</b>\n\n"
            "ከ <b>{peer_name}, {peer_age}</b> ({peer_city}) ጋር በግል እንዲተዋወቁ ተመርጠዋል።\n"
            "የሚፈልጉት: {purposes}\n\n"
            "<i>{note}</i>\n\n"
            "ውይይት የሚከፈተው ሁለታችሁም ከተቀበላችሁ ብቻ ነው። የቴሌግራም ማንነትዎ አይጋራም።"
        ),
        "intro_accepted_wait": "ግብዣውን ተቀብለዋል! {peer_name} እስኪመልሱ በመጠበቅ ላይ።",
        "intro_both_accepted": (
            "<b>መተዋወቂያው ተረጋግጧል!</b>\n"
            "እርስዎ እና <b>{peer_name}</b> ተቀብላችኋል። በዞድሜት በኩል ለመወያየት ከታች ይጫኑ።"
        ),
        "intro_declined": "ግብዣው ውድቅ ተደርጓል።",
        "blocked_list_header": "<b>የታገዱ ተጠቃሚዎች</b>\nእገዳውን ለማንሳት ይጫኑ:",
        "blocked_list_empty": "ምንም የታገደ ተጠቃሚ የለም።",
        "btn_skip_photo": "ፎቶውን እለፍ",
        "ask_photo_verification": "<b>ቀላል የፎቶ ማረጋገጫ</b>\nአስተዳዳሪው መለያዎን እንዲያረጋግጥ እባክዎ ግልጽ የራስዎ ፎቶ ይላኩ።",
        "onboarding_fast_completed": "<b>ምዝገባ ተጠናቋል!</b>\nመገለጫዎ ዝግጁ ነው። የቪዲዮ ማረጋገጫ በአስተዳዳሪው ለጊዜው ቆሟል።",
        "btn_remove_photo": "ፎቶዬን አስወግድ",
        "photo_removed": "የመገለጫ ፎቶዎ ተወግዷል።",
        "btn_edit_photo": "ፎቶ ቀይር / አስተካክል",
        "ask_edit_photo": "<b>የመገለጫ ፎቶ ያዘምኑ</b>\nነባሩን የመገለጫ ፎቶዎን ለመቀየር ወይም ለማስተካከል አዲስ ግልጽ ፎቶ ይላኩ (ከማረጋገጫ በኋላም መቀየር ይችላሉ):",
        "photo_updated": "የመገለጫ ፎቶዎ በተሳካ ሁኔታ ተዘምኗል።",
        "btn_open_mini_app": "Zodmate መተግበሪያን ክፈት",
        "ask_hobbies": (
            "<b>የትርፍ ጊዜ ማሳለፊያዎች</b>\n"
            "ከታች ያሉትን ይምረጡ ወይም የራስዎን በኮማ ለይተው ይጻፉ (ለምሳሌ <i>ቡና, ሙዚቃ, ጉዞ</i>):"
        ),
        "btn_confirm_hobbies": "ማሳለፊያዎችን አረጋግጥ",
    },
    "es": {
        "choose_language": (
            "Bienvenido a <b>Zodmate — Compañero de IA y Buscador de Pareja</b>.\n\n"
            "Por favor selecciona tu idioma preferido:"
        ),
        "privacy_notice": (
            "<b>Política de Privacidad, Seguridad y +18</b>\n\n"
            "Antes de comenzar, revisa y acepta nuestras normas:\n"
            "• <b>Solo +18:</b> Debes tener al menos 18 años. Las cuentas de menores están estrictamente prohibidas.\n"
            "• <b>Protección de Identidad:</b> Otros miembros nunca ven tu usuario de Telegram, teléfono o ID. "
            "Los datos privados solo son accesibles para administradores autorizados y auditados.\n"
            "• <b>Verificación Obligatoria:</b> El descubrimiento de personas reales se desbloquea tras completar tu perfil y aprobar el video selfie de 5 segundos.\n"
            "• <b>Seguridad y Cero Explotación:</b> Estafas, amenazas, chantaje, suplantación y explotación sexual conllevan expulsión permanente.\n"
            "• <b>Transparencia de IA:</b> El Compañero de IA Zodmate es una inteligencia artificial, no una persona.\n\n"
            "¿Confirmas que eres mayor de 18 años y aceptas estos términos?"
        ),
        "btn_accept_privacy": "Soy +18 y Acepto",
        "btn_decline_privacy": "Rechazar",
        "privacy_declined": "Registro cancelado. Puedes volver en cualquier momento con /start cuando estés listo.",
        "ask_photo": "<b>Paso 1/10 — Foto de Perfil</b>\nEnvía una foto clara de ti mismo para tu perfil.",
        "invalid_photo": "Por favor envía una imagen como foto (no un archivo ni texto).",
        "ask_name": "<b>Paso 2/10 — Nombre Visible</b>\n¿Qué nombre quieres que vean los demás? (2–40 caracteres)",
        "invalid_name": "Ingresa un nombre válido de entre 2 y 40 caracteres.",
        "ask_age": "<b>Paso 3/10 — Tu Edad</b>\nEscribe tu edad en años (debes ser <b>mayor de 18</b>).",
        "underage_error": "Zodmate es estrictamente para mayores de 18 años. No puedes registrarte si eres menor.",
        "invalid_age": "Ingresa una edad válida entre 18 y 99 años.",
        "ask_gender": "<b>Paso 4/10 — Tu Género</b>\nSelecciona cómo te identificas:",
        "gender_woman": "Mujer",
        "gender_man": "Hombre",
        "gender_non_binary": "No binario",
        "ask_interested_in": "<b>Paso 5/10 — A Quién Quieres Conocer</b>\nSelecciona el género de las personas que te interesan:",
        "interest_women": "Mujeres",
        "interest_men": "Hombres",
        "interest_everyone": "Todos",
        "ask_city": "<b>Paso 6/10 — Ciudad / Ubicación</b>\nEscribe tu ciudad o zona general. Nunca compartas tu dirección exacta.",
        "invalid_city": "Ingresa una ciudad o zona válida (2–60 caracteres).",
        "ask_bio": "<b>Paso 7/10 — Biografía Corta</b>\nEscribe una breve presentación sobre ti (10–300 caracteres).",
        "invalid_bio": "Escribe una biografía de entre 10 y 300 caracteres.",
        "ask_purposes": "<b>Paso 8/10 — Propósito de Relación</b>\nSelecciona una o más opciones y pulsa <b>Confirmar Propósitos</b>:",
        "purpose_need_one": "Selecciona al menos un propósito.",
        "btn_confirm_purposes": "Confirmar Propósitos",
        "purpose_serious_relationship": "Relación seria",
        "purpose_blind_date": "Cita a ciegas",
        "purpose_sex_only": "Solo sexo (+18 consensuado)",
        "purpose_online_talking_friend": "Amigo/a para charlar en línea",
        "purpose_friend_zone": "Amistad / zona de amigos",
        "purpose_like_like": "Me gustas / veamos qué pasa",
        "ask_min_age": "<b>Paso 9/10 — Edad Mínima Preferida</b>\nIngresa la edad mínima que buscas (18–99):",
        "ask_max_age": "<b>Paso 9/10 — Edad Máxima Preferida</b>\nIngresa la edad máxima que buscas ({min_age}–99):",
        "invalid_age_range": "Ingresa una edad válida entre {min_val} y {max_val}.",
        "ask_video_selfie": (
            "<b>Paso 10/10 — Verificación por Video Selfie (5s)</b>\n\n"
            "Graba un breve <b>video selfie (~5 segundos)</b> con la cámara de Telegram.\n"
            "<i>Nota de transparencia:</i> La API de Telegram no garantiza si un video se grabó en vivo o se subió de la galería; los videos pasan controles de duración y revisión administrativa."
        ),
        "invalid_video": "Envía un video o nota de video circular de entre 3 y 12 segundos.",
        "video_too_short_or_long": "Tu video dura {duration}s. Envía un video de entre 3 y 12 segundos (~5s).",
        "verification_submitted": (
            "<b>¡Perfil Completo y Verificación Enviada!</b>\n\n"
            "Controles automáticos: <b>Aprobados</b> ({duration}s).\n"
            "Estado: <b>Pendiente de Revisión</b>.\n\n"
            "El descubrimiento se desbloqueará al aprobarse. Mientras tanto, puedes chatear con <b>Zodmate AI</b> o contactar al administrador."
        ),
        "verification_approved_dm": "<b>¡Verificación Aprobada!</b>\nTu perfil ya está verificado. Abre <b>Descubrir Personas</b> desde el menú.",
        "verification_rejected_dm": "<b>Verificación Rechazada</b>\nMotivo: {reason}\n\nUsa /verify para enviar un nuevo video selfie de ~5s.",
        "main_menu": "<b>Menú Principal de Zodmate</b>\nVerificación: <b>{ver_status}</b> · Membresía: <b>{vip_label}</b>\nElige una opción:",
        "menu_ai": "Compañero IA",
        "menu_discover": "Descubrir Personas",
        "menu_manual_match": "Emparejamiento Manual",
        "menu_my_profile": "Mi Perfil",
        "menu_likes": "Me Gusta",
        "menu_mutual_likes": "Me Gusta Mutuos",
        "menu_matches": "Mis Matches",
        "menu_requests": "Solicitudes de Mensaje",
        "menu_private_messages": "Mensajes Privados",
        "menu_contact_admin": "Contactar Admin",
        "menu_vip": "Membresía VIP",
        "menu_subscription": "Mi Suscripción",
        "menu_settings": "Configuración",
        "menu_help": "Privacidad y Seguridad",
        "menu_blocked": "Usuarios Bloqueados",
        "menu_report_user": "Reportar Usuario",
        "menu_emergency_safety": "Controles de Emergencia",
        "menu_verify": "Reenviar Video de Verificación",
        "discovery_locked": "<b>Descubrimiento Bloqueado</b>\nCompleta el registro y aprueba la verificación por video.\nEstado actual: <b>{ver_status}</b>.",
        "suspended_notice": "Tu cuenta está restringida o suspendida temporalmente por seguridad. Motivo: {reason}",
        "banned_notice": "<b>Cuenta Expulsada Permanentemente</b>\nTu cuenta de Zodmate fue eliminada por infringir normas de seguridad.\nMotivo: {reason}\n\nEl re-registro está bloqueado. Si corresponde, envía una apelación con /appeal.",
        "discovery_empty": "No hay perfiles compatibles disponibles en este momento. Vuelve pronto o ajusta tus filtros.",
        "profile_card": (
            "<b>{name}, {age}</b>{vip_tag}\n"
            "Ciudad: {city}\n"
            "Verificación: {verified_label}\n"
            "Actividad: {activity_label}\n"
            "Busca: {purposes}\n"
            "Pasatiempos: {interests}\n\n"
            "{bio}"
        ),
        "verified_yes": "Video Selfie Verificado",
        "verified_no": "No verificado",
        "activity_recent": "Activo recientemente",
        "activity_today": "Activo hoy",
        "activity_week": "Activo esta semana",
        "activity_inactive": "Inactivo",
        "btn_like": "Me gusta",
        "btn_dislike": "No me gusta",
        "btn_pass": "Pasar",
        "btn_msg_request": "Enviar Solicitud de Mensaje",
        "btn_why_match": "¿Por qué esta coincidencia?",
        "why_match_header": "Compatibilidad: {score}% (confianza {confidence}%)\n\n{reasons}",
        "btn_block": "Bloquear",
        "btn_report": "Reportar Usuario",
        "btn_back_menu": "Menú Principal",
        "liked_recorded": "Me gusta enviado en privado. Pasando al siguiente perfil...",
        "disliked_recorded": "Descartado. Pasando al siguiente perfil...",
        "passed_recorded": "Omitido por ahora. Pasando al siguiente perfil...",
        "mutual_match_notify": "<b>¡Es un Match Mutuo!</b>\n\nTú y <b>{peer_name}, {peer_age}</b> ({peer_city}) se gustaron. Tus datos de Telegram permanecen ocultos.",
        "btn_open_chat": "Abrir Chat Privado",
        "ask_request_media": "<b>Solicitud de Mensaje para {peer_name}</b>\n\nEnvía un <b>texto</b>, <b>nota de voz</b> o <b>video</b>. Tu identidad seguirá oculta. Usa /cancel para cancelar.",
        "request_sent": "Solicitud enviada en privado a {peer_name}.",
        "request_incoming": "<b>Nueva Solicitud de Mensaje</b>\nDe: <b>{sender_name}, {sender_age}</b> ({sender_city})\nBusca: {purposes}\nTipo: {media_type}\n\nAcepta para abrir un chat anónimo en Zodmate.",
        "btn_accept_req": "Aceptar Solicitud",
        "btn_decline_req": "Rechazar",
        "request_accepted_recipient": "¡Solicitud aceptada! Ahora puedes chatear en privado con <b>{peer_name}</b>.",
        "request_accepted_sender": "<b>¡Solicitud Aceptada!</b>\n<b>{peer_name}</b> aceptó tu solicitud. Pulsa abajo para chatear en privado.",
        "request_declined": "Solicitud rechazada.",
        "chat_started": "<b>Chat Privado con {peer_name}</b>\nEscribe y envía tu <b>texto, voz o video</b> aquí abajo; Zodmate lo entregará a {peer_name}. Tu usuario, ID y teléfono permanecen ocultos salvo que pulses <b>Compartir Mi Enlace de Telegram</b>.",
        "btn_share_tg_link": "Compartir Mi Enlace de Telegram",
        "btn_open_telegram_dm": "Enviar mensaje a {handle} en Telegram",
        "tg_link_shared_self": "Tu enlace de Telegram (<b>{handle}</b>) ha sido compartido con <b>{peer_name}</b>.",
        "tg_link_shared_peer": "<b>{peer_name}</b> compartió su enlace de Telegram (<b>{handle}</b>). ¡Pulsa abajo para abrir el chat directo en Telegram!",
        "btn_leave_chat": "Salir del Chat",
        "chat_relayed_prefix": "<b>{sender_name}:</b> ",
        "chat_peer_unavailable": "Esta conversación ya no está activa o los mensajes están en pausa.",
        "no_matches": "Aún no tienes conversaciones activas. ¡Prueba Descubrir Personas!",
        "no_pending_requests": "No tienes solicitudes de mensaje pendientes.",
        "choose_conversation": "<b>Tus Conversaciones Privadas</b>\nElige un chat para responder:",
        "blocked_confirmed": "Usuario bloqueado. Ya no aparecerá ni podrá enviarte mensajes.",
        "report_choose_category": "<b>Reportar Usuario — Selecciona Categoría</b>\nTu identidad se mantiene estrictamente confidencial.",
        "rep_cat_scam_fraud": "1. Sospecha de estafa o fraude",
        "rep_cat_underage": "2. Usuario menor de 18 años",
        "rep_cat_sexual_exploitation": "3. Sospecha de delito o explotación sexual",
        "rep_cat_sexual_harassment": "4. Acoso sexual o mensajes sexuales no deseados",
        "rep_cat_fake_impersonation": "5. Perfil falso o suplantación de identidad",
        "rep_cat_catfishing": "6. Catfishing o identidad engañosa",
        "rep_cat_threats_blackmail": "7. Amenazas, intimidación o chantaje",
        "rep_cat_abusive_content": "8. Contenido inapropiado o abusivo",
        "rep_cat_harassment_stalking": "9. Acoso o acecho (stalking)",
        "rep_cat_suspicious_money": "10. Solicitud sospechosa de dinero",
        "rep_cat_illegal_dangerous": "11. Contenido ilegal o peligroso",
        "rep_cat_other_safety": "12. Otros problemas de seguridad",
        "ask_report_reason": "<b>Describe lo Sucedido</b>\nExplica el incidente con tus palabras (mínimo 10 caracteres, o /cancel).",
        "ask_report_evidence": "<b>Adjuntar Pruebas (Opcional, Múltiples)</b>\nEnvía capturas, fotos, videos cortos, audios o documentos.\n<i>Importante: Nunca envíes imágenes explícitas como prueba de edad o que involucren a menores.</i>\nAl terminar pulsa <b>Enviar Reporte</b>.",
        "evidence_added": "Prueba #{count} adjuntada en privado. Envía otra o pulsa Enviar Reporte.",
        "btn_submit_report": "Enviar Reporte",
        "report_submitted_ref": "<b>Reporte Enviado Privadamente</b>\nReferencia: <code>{ref}</code>\nPrioridad: <b>{severity}</b> · Pruebas: <b>{count}</b>\n\nTu identidad está oculta y los administradores de seguridad fueron notificados.",
        "report_rate_limited": "Alcanzaste el límite de reportes en 24h. Usa Contactar Admin si es urgente.",
        "report_duplicate": "Ya enviaste un reporte reciente para este usuario y categoría.",
        "emergency_menu": "<b>Controles de Seguridad de Emergencia</b>\n• Mensajes entrantes en pausa: <b>{paused}</b>\n• Perfil oculto: <b>{hidden}</b>",
        "ai_intro": (
            "<b>Zodmate — Compañero Romántico de IA</b>\n\n"
            "<i>Aviso: Soy Zodmate, una IA impulsada por Gemini — no soy una persona real.</i>\n\n"
            "Estoy aquí para conversar contigo de forma cálida, romántica o reflexiva. ¿Qué tienes en mente hoy?\n\n"
            "Usa /menu para volver o /reset_ai para reiniciar."
        ),
        "ai_missing_key": "Zodmate AI requiere GEMINI_API_KEY configurado en el servidor.",
        "ai_reset_done": "Memoria de conversación borrada. ¡Empecemos de nuevo!",
        "settings_menu": (
            "<b>Configuración</b>\n"
            "Nombre: {name} ({age})\n"
            "Ciudad: {city}\n"
            "Rango de edad: {min_age}–{max_age}\n"
            "Idioma: {lang}\n"
            "Insignia VIP visible: {vip_badge}\n"
            "Perfil oculto: {hidden}\n"
            "Verificación: {ver_status}"
        ),
        "btn_switch_lang": "Idioma: EN / አማ / ES / AR / 中文 / FR",
        "btn_edit_age_range": "Editar Rango de Edad",
        "btn_edit_bio": "Editar Biografía",
        "btn_edit_purposes": "Editar Propósitos",
        "btn_edit_interests": "Editar Intereses",
        "btn_toggle_vip_badge": "Mostrar/Ocultar Insignia VIP",
        "btn_toggle_hide_profile": "Ocultar / Mostrar Perfil",
        "btn_delete_account": "Eliminar Mi Cuenta",
        "confirm_delete": "<b>¿Eliminar Cuenta Permanentemente?</b>\nEsto borra tu perfil, matches, mensajes y registros de Zodmate.",
        "btn_confirm_delete": "Sí, Eliminar Todo",
        "btn_cancel_delete": "Cancelar",
        "account_deleted": "Tu cuenta de Zodmate fue eliminada permanentemente. Envía /start para volver a registrarte.",
        "status_unsubmitted": "No enviado",
        "status_pending": "Pendiente de revisión",
        "status_approved": "Aprobado",
        "status_rejected": "Rechazado",
        "admin_only": "Este comando está restringido a administradores autorizados.",
        "cancelled": "Cancelado. Volviendo al menú principal.",
        "contact_admin_intro": "<b>Contactar al Administrador de Zodmate</b>\nEnvía un mensaje privado para pedir ayuda, reportar un fallo o enviar una queja (o /cancel):",
        "contact_admin_sent": "Mensaje entregado al Administrador de Zodmate ({timestamp}).",
        "admin_reply_banner": "<b>Respuesta del Administrador de Zodmate</b> ({timestamp}):\n\n{text}",
        "admin_announcement_banner": "<b>Anuncio Oficial de Zodmate</b> ({timestamp}):\n\n{text}",
        "vip_overview": "<b>Membresía VIP</b>\nVIP mejora tu posición en descubrimiento y emparejamiento asistido por IA (sin garantizar matches ni anular consentimiento).\nNivel actual: <b>{tier}</b>\nElige un plan:",
        "my_subscription": "<b>Mi Suscripción</b>\nNivel: <b>{tier}</b>\nEstado: <b>{status}</b>\nVence: <b>{expires}</b>\nInsignia VIP: <b>{badge}</b>",
        "vip_renew_reminder": "<b>Recordatorio de Renovación VIP</b>\nTu membresía VIP vence en {days_left} día(s) el {expires_at}.",
        "manual_match_menu": "<b>Emparejamiento Manual</b>\nExplora perfiles verificados con filtros personalizados.\nFiltros activos: {filters}",
        "mutual_likes_header": "<b>Me Gusta Mutuos</b>\nPerfiles donde ambos se gustaron:",
        "mutual_likes_empty": "Aún no hay Me Gusta mutuos.",
        "likes_header": "<b>Tus Me Gusta Enviados</b>",
        "likes_empty": "Aún no has dado Me Gusta a ningún perfil.",
        "intro_proposal": "<b>Presentación Sugerida por Zodmate</b>\n\nTe recomendamos conocer a <b>{peer_name}, {peer_age}</b> ({peer_city}).\nBusca: {purposes}\n<i>{note}</i>\nAmbos deben aceptar antes de abrir el chat privado.",
        "intro_accepted_wait": "¡Presentación aceptada! Esperando respuesta de {peer_name}.",
        "intro_both_accepted": "<b>¡Presentación Confirmada!</b>\nAmbos aceptaron. Pulsa abajo para chatear en privado con <b>{peer_name}</b>.",
        "intro_declined": "Presentación rechazada.",
        "blocked_list_header": "<b>Usuarios Bloqueados</b>\nPulsa un usuario para desbloquear:",
        "blocked_list_empty": "No has bloqueado a ningún usuario.",
        "btn_skip_photo": "Omitir foto",
        "ask_photo_verification": "<b>Verificación rápida con foto</b>\nEnvía una foto selfie clara para que un administrador verifique tu cuenta.",
        "onboarding_fast_completed": "<b>¡Registro completado!</b>\nTu perfil está listo. La verificación por video está pausada temporalmente por el administrador.",
        "btn_remove_photo": "Eliminar mi foto",
        "photo_removed": "Tu foto de perfil ha sido eliminada.",
        "btn_edit_photo": "Cambiar / Editar foto",
        "ask_edit_photo": "<b>Actualizar foto de perfil</b>\nEnvía una nueva foto clara para reemplazar o actualizar tu foto actual (puedes editarla en cualquier momento):",
        "photo_updated": "Tu foto de perfil ha sido actualizada.",
        "btn_open_mini_app": "Abrir Zodmate App",
        "ask_hobbies": (
            "<b>Pasatiempos e Intereses</b>\n"
            "Selecciona tus pasatiempos abajo o escríbelos separados por comas (ej. <i>Café, Música, Viajes</i>):"
        ),
        "btn_confirm_hobbies": "Confirmar pasatiempos",
    },
    "ar": {
        "choose_language": (
            "مرحبًا بك في <b>Zodmate — رفيق الذكاء الاصطناعي والبحث عن شريك الحياة</b>.\n\n"
            "يرجى اختيار لغتك المفضلة:"
        ),
        "privacy_notice": (
            "<b>سياسة الخصوصية والأمان (+18 فقط)</b>\n\n"
            "قبل البدء، يرجى مراجعة قواعدنا والموافقة عليها:\n"
            "• <b>للبالغين +18 فقط:</b> يجب أن يكون عمرك 18 عامًا على الأقل. يُمنع القاصرون منعًا باتًا.\n"
            "• <b>حماية الهوية:</b> لا يرى الأعضاء الآخرون اسم مستخدم Telegram أو رقم هاتفك أو معرّفك أبدًا. الوصول للبيانات الخاصة مقصور على المشرفين المصرح لهم ويخضع للتدقيق.\n"
            "• <b>التحقق الإلزامي:</b> يُفتح اكتشاف الأشخاص الحقيقيين فقط بعد إكمال ملفك والموافقة على فيديو التحقق (5 ثوانٍ).\n"
            "• <b>الأمان وعدم الاستغلال:</b> الاحتيال والتهديد والابتزاز وانتحال الشخصية والاستغلال الجنسي تؤدي إلى الحظر الدائم.\n"
            "• <b>شفافية الذكاء الاصطناعي:</b> رفيق Zodmate هو ذكاء اصطناعي وليس إنسانًا.\n\n"
            "هل تؤكد أنك +18 وتوافق على هذه الشروط؟"
        ),
        "btn_accept_privacy": "عمري +18 وأوافق",
        "btn_decline_privacy": "رفض",
        "privacy_declined": "تم إلغاء التسجيل. يمكنك العودة في أي وقت عبر /start.",
        "ask_photo": "<b>الخطوة 1/10 — صورة الملف الشخصي</b>\nيرجى إرسال صورة واضحة لك.",
        "invalid_photo": "يرجى إرسال صورة (وليس ملفًا أو نصًا).",
        "ask_name": "<b>الخطوة 2/10 — الاسم الظاهر</b>\nما الاسم الذي تريد أن يراه الآخرون؟ (2–40 حرفًا)",
        "invalid_name": "يرجى إدخال اسم صالح بين 2 و40 حرفًا.",
        "ask_age": "<b>الخطوة 3/10 — العمر</b>\nاكتب عمرك بالسنوات (يجب أن يكون <b>18 فأكثر</b>).",
        "underage_error": "منصة Zodmate مخصصة للبالغين 18+ فقط. لا يمكنك التسجيل إذا كنت دون 18 عامًا.",
        "invalid_age": "يرجى إدخال عمر صالح بين 18 و99.",
        "ask_gender": "<b>الخطوة 4/10 — الجنس</b>\nاختر هويتك:",
        "gender_woman": "أنثى",
        "gender_man": "ذكر",
        "gender_non_binary": "غير ثنائي",
        "ask_interested_in": "<b>الخطوة 5/10 — من ترغب في التعرف إليهم</b>\nاختر الفئة التي تهتم بمقابلتها:",
        "interest_women": "النساء",
        "interest_men": "الرجال",
        "interest_everyone": "الجميع",
        "ask_city": "<b>الخطوة 6/10 — المدينة / الموقع</b>\nاكتب مدينتك أو منطقتك العامة فقط. لا تشارك عنوانك الدقيق.",
        "invalid_city": "يرجى إدخال مدينة أو منطقة صالحة (2–60 حرفًا).",
        "ask_bio": "<b>الخطوة 7/10 — نبذة شخصية قصيرة</b>\nاكتب تعريفًا قصيرًا عن نفسك (10–300 حرف).",
        "invalid_bio": "يرجى كتابة نبذة بين 10 و300 حرف.",
        "ask_purposes": "<b>الخطوة 8/10 — هدف العلاقة</b>\nاختر هدفًا واحدًا أو أكثر ثم اضغط <b>تأكيد الأهداف</b>:",
        "purpose_need_one": "يرجى اختيار هدف واحد على الأقل.",
        "btn_confirm_purposes": "تأكيد الأهداف",
        "purpose_serious_relationship": "علاقة جادة",
        "purpose_blind_date": "موعد تعارف غير مسبق",
        "purpose_sex_only": "علاقة جسدية فقط (+18 بالتراضي)",
        "purpose_online_talking_friend": "صديق للدردشة عبر الإنترنت",
        "purpose_friend_zone": "صداقة",
        "purpose_like_like": "إعجاب متبادل / لنرَ إلى أين يصل",
        "ask_min_age": "<b>الخطوة 9/10 — الحد الأدنى للعمر المفضل</b>\nأدخل أقل عمر تفضله (18–99):",
        "ask_max_age": "<b>الخطوة 9/10 — الحد الأقصى للعمر المفضل</b>\nأدخل أكبر عمر تفضله ({min_age}–99):",
        "invalid_age_range": "يرجى إدخال عمر صالح بين {min_val} و{max_val}.",
        "ask_video_selfie": (
            "<b>الخطوة 10/10 — التحقق بفيديو سيلفي (5 ثوانٍ)</b>\n\n"
            "يرجى تسجيل <b>فيديو سيلفي قصير (~5 ثوانٍ)</b> باستخدام كاميرا Telegram.\n"
            "<i>ملاحظة:</i> واجهة Telegram لا تثبت ما إذا كان الفيديو مصورًا مباشرة أم مرفوعًا؛ لذا يمر الفيديو بفحص المدة ثم مراجعة المشرف."
        ),
        "invalid_video": "يرجى إرسال فيديو أو رسالة فيديو دائرية بين 3 و12 ثانية.",
        "video_too_short_or_long": "مدة الفيديو {duration} ثانية. يرجى إرسال فيديو بين 3 و12 ثانية (~5 ثوانٍ).",
        "verification_submitted": (
            "<b>تم إكمال الملف وإرسال التحقق!</b>\n\n"
            "الفحص التلقائي: <b>ناجح</b> ({duration} ثوانٍ).\n"
            "الحالة: <b>قيد المراجعة</b>.\n\n"
            "سيُفتح اكتشاف الأعضاء فور الموافقة. يمكنك الآن التحدث مع <b>رفيق Zodmate AI</b> أو مراسلة الإدارة."
        ),
        "verification_approved_dm": "<b>تمت الموافقة على التحقق!</b>\nملفك موثق الآن. افتح <b>اكتشاف الأشخاص</b> من القائمة الرئيسية.",
        "verification_rejected_dm": "<b>تم رفض التحقق</b>\nالسبب: {reason}\n\nاستخدم /verify لإرسال فيديو سيلفي جديد.",
        "main_menu": "<b>القائمة الرئيسية — Zodmate</b>\nالتحقق: <b>{ver_status}</b> · العضوية: <b>{vip_label}</b>\nاختر خيارًا:",
        "menu_ai": "رفيق الذكاء الاصطناعي",
        "menu_discover": "اكتشاف الأشخاص",
        "menu_manual_match": "البحث والمطابقة اليدوية",
        "menu_my_profile": "ملفي الشخصي",
        "menu_likes": "الإعجابات",
        "menu_mutual_likes": "الإعجابات المتبادلة",
        "menu_matches": "التطابقات",
        "menu_requests": "طلبات الرسائل",
        "menu_private_messages": "الرسائل الخاصة",
        "menu_contact_admin": "تواصل مع الإدارة",
        "menu_vip": "عضوية VIP",
        "menu_subscription": "اشتراكي",
        "menu_settings": "الإعدادات",
        "menu_help": "الخصوصية والأمان",
        "menu_blocked": "المحظورون",
        "menu_report_user": "الإبلاغ عن مستخدم",
        "menu_emergency_safety": "أدوات الأمان الطارئة",
        "menu_verify": "إعادة إرسال فيديو التحقق",
        "discovery_locked": "<b>اكتشاف الأشخاص مقفل</b>\nأكمل التسجيل واجتز التحقق بالفيديو أولًا.\nالحالة الحالية: <b>{ver_status}</b>.",
        "suspended_notice": "حسابك مقيد أو موقوف مؤقتًا لمراجعة الأمان. السبب: {reason}",
        "banned_notice": "<b>تم حظر الحساب نهائيًا</b>\nتمت إزالة حسابك لمخالفة قواعد الأمان.\nالسبب: {reason}\n\nإعادة التسجيل محظورة. يمكنك تقديم استئناف واحد عبر /appeal.",
        "discovery_empty": "لا توجد ملفات متوافقة متاحة حاليًا. حاول لاحقًا أو عدّل الفلاتر.",
        "profile_card": (
            "<b>{name}, {age}</b>{vip_tag}\n"
            "المدينة: {city}\n"
            "التحقق: {verified_label}\n"
            "النشاط: {activity_label}\n"
            "يبحث عن: {purposes}\n"
            "الهوايات: {interests}\n\n"
            "{bio}"
        ),
        "verified_yes": "موثق بفيديو سيلفي",
        "verified_no": "غير موثق",
        "activity_recent": "نشط مؤخرًا",
        "activity_today": "نشط اليوم",
        "activity_week": "نشط هذا الأسبوع",
        "activity_inactive": "غير نشط",
        "btn_like": "إعجاب",
        "btn_dislike": "عدم إعجاب",
        "btn_pass": "تخطي",
        "btn_msg_request": "إرسال طلب مراسلة",
        "btn_why_match": "لماذا هذا التوافق؟",
        "why_match_header": "التوافق: {score}% (الثقة {confidence}%)\n\n{reasons}",
        "btn_block": "حظر",
        "btn_report": "إبلاغ",
        "btn_back_menu": "القائمة الرئيسية",
        "liked_recorded": "تم إرسال الإعجاب بسرية. جارٍ الانتقال للملف التالي...",
        "disliked_recorded": "تم الرفض. جارٍ الانتقال للملف التالي...",
        "passed_recorded": "تم التخطي مؤقتًا. جارٍ الانتقال للملف التالي...",
        "mutual_match_notify": "<b>تطابق متبادل!</b>\n\nأعجب كل منكما بالآخر مع <b>{peer_name}, {peer_age}</b> ({peer_city}). هويتك على Telegram تبقى مخفية تمامًا.",
        "btn_open_chat": "فتح محادثة خاصة",
        "ask_request_media": "<b>طلب مراسلة إلى {peer_name}</b>\n\nأرسل <b>رسالة نصية</b> أو <b>صوتية</b> أو <b>فيديو</b> الآن. تبقى هويتك مخفية. أرسل /cancel للإلغاء.",
        "request_sent": "تم تسليم طلب المراسلة بسرية إلى {peer_name}.",
        "request_incoming": "<b>طلب مراسلة جديد</b>\nمن: <b>{sender_name}, {sender_age}</b> ({sender_city})\nالهدف: {purposes}\nالنوع: {media_type}",
        "btn_accept_req": "قبول الطلب",
        "btn_decline_req": "رفض",
        "request_accepted_recipient": "تم قبول الطلب! يمكنك الآن الدردشة بسرية مع <b>{peer_name}</b>.",
        "request_accepted_sender": "<b>تم قبول طلبك!</b>\nوافق <b>{peer_name}</b> على طلبك. اضغط أدناه لبدء المحادثة.",
        "request_declined": "تم رفض طلب المراسلة.",
        "chat_started": "<b>محادثة خاصة مع {peer_name}</b>\nاكتب وأرسل <b>رسالتك النصية أو الصوتية أو الفيديو</b> أدناه وسنُوصلها إلى {peer_name}. تبقى بياناتك مخفية ما لم تضغط على <b>مشاركة رابط Telegram الخاص بي</b>.",
        "btn_share_tg_link": "مشاركة رابط Telegram الخاص بي",
        "btn_open_telegram_dm": "مراسلة {handle} على Telegram",
        "tg_link_shared_self": "تمت مشاركة رابط Telegram الخاص بك (<b>{handle}</b>) مع <b>{peer_name}</b>.",
        "tg_link_shared_peer": "شارك <b>{peer_name}</b> رابط Telegram الخاص به (<b>{handle}</b>). اضغط أدناه لمراسلته مباشرة!",
        "btn_leave_chat": "مغادرة المحادثة",
        "chat_relayed_prefix": "<b>{sender_name}:</b> ",
        "chat_peer_unavailable": "هذه المحادثة غير نشطة أو الرسائل متوقفة مؤقتًا.",
        "no_matches": "لا توجد محادثات نشطة بعد. جرّب اكتشاف الأشخاص!",
        "no_pending_requests": "لا توجد طلبات مراسلة واردة معلّقة.",
        "choose_conversation": "<b>محادثاتك الخاصة</b>\nاختر محادثة للرد:",
        "blocked_confirmed": "تم حظر المستخدم ولن يظهر لك أو يراسلك بعد الآن.",
        "report_choose_category": "<b>الإبلاغ عن مستخدم — اختر الفئة</b>\nتبقى هويتك سرية تمامًا ولا تُكشف للمُبلَّغ عنه.",
        "rep_cat_scam_fraud": "1. اشتباه باحتيال أو نصب",
        "rep_cat_underage": "2. مستخدم دون 18 عامًا",
        "rep_cat_sexual_exploitation": "3. اشتباه باستغلال أو اعتداء جنسي",
        "rep_cat_sexual_harassment": "4. تحرش جنسي أو رسائل جنسية غير مرغوبة",
        "rep_cat_fake_impersonation": "5. حساب وهمي أو انتحال شخصية",
        "rep_cat_catfishing": "6. هوية مضللة (Catfishing)",
        "rep_cat_threats_blackmail": "7. تهديد أو ترهيب أو ابتزاز",
        "rep_cat_abusive_content": "8. مشاركة محتوى مسيء أو غير لائق",
        "rep_cat_harassment_stalking": "9. مضايقة أو ملاحقة",
        "rep_cat_suspicious_money": "10. طلب أموال بطريقة مريبة",
        "rep_cat_illegal_dangerous": "11. محتوى غير قانوني أو خطير",
        "rep_cat_other_safety": "12. مخاوف أمان أخرى",
        "ask_report_reason": "<b>اشرح ما حدث</b>\nاكتب تفاصيل الحادثة بكلماتك (10 أحرف على الأقل، أو /cancel).",
        "ask_report_evidence": "<b>إرفاق أدلة داعمة (اختياري، يُسمح بعدة ملفات)</b>\nأرسل لقطات شاشة أو صورًا أو مقاطع قصيرة أو صوتيات أو مستندات.\n<i>تنبيه: لا ترسل أبدًا صورًا فاضحة لإثبات العمر أو تخص قاصرين.</i>\nعند الانتهاء اضغط <b>إرسال البلاغ</b>.",
        "evidence_added": "تم إرفاق الدليل #{count} بسرية. أرسل دليلًا آخر أو اضغط إرسال البلاغ.",
        "btn_submit_report": "إرسال البلاغ",
        "report_submitted_ref": "<b>تم إرسال البلاغ بسرية</b>\nالمرجع: <code>{ref}</code>\nالأولوية: <b>{severity}</b> · الأدلة: <b>{count}</b>\n\nتم إخفاء هويتك وإشعار فريق الأمان.",
        "report_rate_limited": "بلغت الحد اليومي للبلاغات خلال 24 ساعة. تواصل مع الإدارة للطوارئ.",
        "report_duplicate": "لقد أرسلت بلاغًا مشابهًا مؤخرًا لهذا المستخدم؛ تتم مراجعته حاليًا.",
        "emergency_menu": "<b>أدوات الأمان الطارئة</b>\n• إيقاف الرسائل الواردة مؤقتًا: <b>{paused}</b>\n• إخفاء الملف الشخصي: <b>{hidden}</b>",
        "ai_intro": (
            "<b>Zodmate — رفيق الذكاء الاصطناعي الرومانسي</b>\n\n"
            "<i>إفصاح: أنا Zodmate، ذكاء اصطناعي مدعوم بـ Gemini ولست إنسانًا حقيقيًا.</i>\n\n"
            "أنا هنا لمحادثة دافئة ورومانسية وذكية باللغة العربية أو غيرها. بماذا تفكر الليلة؟\n\n"
            "أرسل /menu للعودة أو /reset_ai لبدء حوار جديد."
        ),
        "ai_missing_key": "يتطلب رفيق Zodmate ضبط GEMINI_API_KEY في الخادم.",
        "ai_reset_done": "تم مسح ذاكرة المحادثة. لنبدأ من جديد!",
        "settings_menu": (
            "<b>الإعدادات</b>\n"
            "الاسم: {name} ({age})\n"
            "المدينة: {city}\n"
            "نطاق العمر: {min_age}–{max_age}\n"
            "اللغة: {lang}\n"
            "شارة VIP: {vip_badge}\n"
            "إخفاء الملف: {hidden}\n"
            "التحقق: {ver_status}"
        ),
        "btn_switch_lang": "اللغة: EN / አማ / ES / AR / 中文 / FR",
        "btn_edit_age_range": "تعديل نطاق العمر",
        "btn_edit_bio": "تعديل النبذة",
        "btn_edit_purposes": "تعديل الأهداف",
        "btn_edit_interests": "تعديل الاهتمامات",
        "btn_toggle_vip_badge": "إظهار/إخفاء شارة VIP",
        "btn_toggle_hide_profile": "إخفاء / إظهار الملف",
        "btn_delete_account": "حذف حسابي",
        "confirm_delete": "<b>حذف الحساب نهائيًا؟</b>\nسيؤدي ذلك إلى حذف ملفك وتطابقاتك ورسائلك نهائيًا.",
        "btn_confirm_delete": "نعم، احذف كل شيء",
        "btn_cancel_delete": "إلغاء",
        "account_deleted": "تم حذف حسابك من Zodmate نهائيًا. أرسل /start للتسجيل مجددًا.",
        "status_unsubmitted": "غير مرسل",
        "status_pending": "قيد المراجعة",
        "status_approved": "مقبول",
        "status_rejected": "مرفوض",
        "admin_only": "هذا الأمر مخصص للمشرفين فقط.",
        "cancelled": "تم الإلغاء. العودة إلى القائمة الرئيسية.",
        "contact_admin_intro": "<b>التواصل مع مشرف Zodmate</b>\nأرسل رسالة خاصة للإبلاغ عن مشكلة أو طلب مساعدة (أو /cancel):",
        "contact_admin_sent": "تم تسليم رسالتك لإدارة Zodmate ({timestamp}).",
        "admin_reply_banner": "<b>رد من إدارة Zodmate</b> ({timestamp}):\n\n{text}",
        "admin_announcement_banner": "<b>إعلان رسمي من Zodmate</b> ({timestamp}):\n\n{text}",
        "vip_overview": "<b>عضوية VIP</b>\nترفع VIP ترتيب ظهورك وأولويتك دون ضمان التطابق أو تجاوز التراضي.\nالمستوى الحالي: <b>{tier}</b>\nاختر خطة:",
        "my_subscription": "<b>اشتراكي</b>\nالمستوى: <b>{tier}</b>\nالحالة: <b>{status}</b>\nينتهي في: <b>{expires}</b>\nشارة VIP: <b>{badge}</b>",
        "vip_renew_reminder": "<b>تذكير تجديد VIP</b>\nتنتهي عضويتك خلال {days_left} يومًا في {expires_at}.",
        "manual_match_menu": "<b>المطابقة اليدوية</b>\nاستكشف الملفات الموثقة بفلاتر مخصصة.\nالفلاتر النشطة: {filters}",
        "mutual_likes_header": "<b>الإعجابات المتبادلة</b>",
        "mutual_likes_empty": "لا توجد إعجابات متبادلة بعد.",
        "likes_header": "<b>الإعجابات التي أرسلتها</b>",
        "likes_empty": "لم ترسل أي إعجابات بعد.",
        "intro_proposal": "<b>ترشيح تعارف من Zodmate</b>\n\nنقترح التعارف الخاص مع <b>{peer_name}, {peer_age}</b> ({peer_city}).\nالهدف: {purposes}\n<i>{note}</i>\nيجب موافقة الطرفين قبل فتح المحادثة.",
        "intro_accepted_wait": "تم القبول! بانتظار رد {peer_name}.",
        "intro_both_accepted": "<b>تم تأكيد التعارف!</b>\nوافق الطرفان. اضغط أدناه للدردشة الخاصة مع <b>{peer_name}</b>.",
        "intro_declined": "تم رفض الترشيح.",
        "blocked_list_header": "<b>المستخدمون المحظورون</b>\nاضغط لإلغاء الحظر:",
        "blocked_list_empty": "لم تقم بحظر أي مستخدم.",
        "btn_skip_photo": "تخطي الصورة",
        "ask_photo_verification": "<b>التحقق السريع بالصورة</b>\nيرجى إرسال صورة سيلفي واضحة ليتمكن المسؤول من التحقق من حسابك.",
        "onboarding_fast_completed": "<b>اكتمل التسجيل!</b>\nملفك الشخصي جاهز. تم إيقاف التحقق بالفيديو مؤقتاً من قبل المسؤول.",
        "btn_remove_photo": "إزالة صورتي",
        "photo_removed": "تمت إزالة صورة ملفك الشخصي.",
        "btn_edit_photo": "تغيير / تعديل الصورة",
        "ask_edit_photo": "<b>تحديث صورة الملف الشخصي</b>\nأرسل صورة واضحة جديدة لاستبدال صورتك الحالية أو تعديلها في أي وقت:",
        "photo_updated": "تم تحديث صورة ملفك الشخصي بنجاح.",
        "btn_open_mini_app": "فتح تطبيق Zodmate",
        "ask_hobbies": (
            "<b>الهوايات والاهتمامات</b>\n"
            "اختر هواياتك أدناه أو اكتبها مفصولة بفواصل (مثال: <i>القهوة، الموسيقى، السفر</i>):"
        ),
        "btn_confirm_hobbies": "تأكيد الهوايات",
    },
    "zh": {
        "choose_language": (
            "欢迎来到 <b>Zodmate — AI 浪漫伴侣与真实交友平台</b>。\n\n"
            "请选择您的首选语言："
        ),
        "privacy_notice": (
            "<b>隐私、安全与 18+ 成人政策</b>\n\n"
            "开始前请阅读并同意以下规则：\n"
            "• <b>仅限 18+ 成人：</b> 您必须年满 18 周岁，严禁未成年人注册。\n"
            "• <b>身份隐私保护：</b> 其他成员永远看不到您的 Telegram 用户名、手机号或 ID；仅授权管理员在审计记录下可查看内部身份。\n"
            "• <b>强制视频认证：</b> 完成资料并通过 5 秒自拍视频审核后才能解锁真人发现。\n"
            "• <b>安全零容忍：</b> 诈骗、威胁、勒索、冒充与性剥削将被永久封禁。\n"
            "• <b>AI 透明声明：</b> Zodmate AI 伴侣是人工智能，并非真人。\n\n"
            "您确认已年满 18 岁并同意以上条款吗？"
        ),
        "btn_accept_privacy": "我已满18岁并同意",
        "btn_decline_privacy": "拒绝",
        "privacy_declined": "注册已取消。随时发送 /start 重新开始。",
        "ask_photo": "<b>第 1/10 步 — 个人头像</b>\n请发送一张清晰的本人照片。",
        "invalid_photo": "请直接发送照片图片（不要发送文件或文字）。",
        "ask_name": "<b>第 2/10 步 — 显示名称</b>\n请输入希望其他成员看到的昵称（2–40 个字符）：",
        "invalid_name": "请输入 2 到 40 个字符之间的有效昵称。",
        "ask_age": "<b>第 3/10 步 — 您的年龄</b>\n请输入年龄（必须 <b>18 岁及以上</b>）：",
        "underage_error": "Zodmate 仅限 18 岁及以上成人使用，未成年人禁止注册。",
        "invalid_age": "请输入 18 到 99 之间的有效年龄。",
        "ask_gender": "<b>第 4/10 步 — 您的性别</b>\n请选择您的性别认同：",
        "gender_woman": "女性",
        "gender_man": "男性",
        "gender_non_binary": "非二元性别",
        "ask_interested_in": "<b>第 5/10 步 — 期望结识对象</b>\n请选择您希望结识的人群：",
        "interest_women": "女性",
        "interest_men": "男性",
        "interest_everyone": "所有人",
        "ask_city": "<b>第 6/10 步 — 城市 / 地区</b>\n请输入您所在的城市或大致区域，切勿填写详细住址。",
        "invalid_city": "请输入有效的城市或区域（2–60 个字符）。",
        "ask_bio": "<b>第 7/10 步 — 个人简介</b>\n写一段简短的自我介绍（10–300 个字符）：",
        "invalid_bio": "简介长度需在 10 到 300 个字符之间。",
        "ask_purposes": "<b>第 8/10 步 — 交友目的</b>\n可多选，完成后点击 <b>确认目的</b>：",
        "purpose_need_one": "请至少选择一项交友目的。",
        "btn_confirm_purposes": "确认目的",
        "purpose_serious_relationship": "认真恋爱 / 长期关系",
        "purpose_blind_date": "盲约见面",
        "purpose_sex_only": "仅限亲密关系（18+ 自愿）",
        "purpose_online_talking_friend": "线上聊天伙伴",
        "purpose_friend_zone": "纯友谊",
        "purpose_like_like": "互相了解 / 顺其自然",
        "ask_min_age": "<b>第 9/10 步 — 期望最小年龄</b>\n请输入您期望对象的最小年龄（18–99）：",
        "ask_max_age": "<b>第 9/10 步 — 期望最大年龄</b>\n请输入最大年龄（{min_age}–99）：",
        "invalid_age_range": "请输入 {min_val} 到 {max_val} 之间的有效年龄。",
        "ask_video_selfie": (
            "<b>第 10/10 步 — 5 秒自拍视频认证</b>\n\n"
            "请使用 Telegram 相机录制一段约 <b>5 秒的自拍视频</b>。\n"
            "<i>透明说明：</i> Telegram Bot API 无法证明视频为实时拍摄还是相册上传，因此系统会进行时长格式检测并交由管理员人工审核。"
        ),
        "invalid_video": "请发送 3–12 秒的视频或圆形视频消息。",
        "video_too_short_or_long": "您的视频时长为 {duration} 秒，请发送 3–12 秒的视频（建议约 5 秒）。",
        "verification_submitted": (
            "<b>资料与视频认证已提交！</b>\n\n"
            "自动格式检测：<b>通过</b>（{duration} 秒）。\n"
            "当前状态：<b>等待审核</b>。\n\n"
            "审核通过后即解锁真人发现。在此期间您已可与 <b>Zodmate AI</b> 对话或联系管理员。"
        ),
        "verification_approved_dm": "<b>认证已通过！</b>\n您的资料已认证，可在主菜单打开 <b>发现成员</b>。",
        "verification_rejected_dm": "<b>认证未通过</b>\n原因：{reason}\n\n请发送 /verify 重新提交约 5 秒自拍视频。",
        "main_menu": "<b>Zodmate 主菜单</b>\n认证状态：<b>{ver_status}</b> · 会员等级：<b>{vip_label}</b>\n请选择：",
        "menu_ai": "AI 伴侣",
        "menu_discover": "发现成员",
        "menu_manual_match": "手动筛选匹配",
        "menu_my_profile": "我的资料",
        "menu_likes": "我的喜欢",
        "menu_mutual_likes": "互相喜欢",
        "menu_matches": "我的配对",
        "menu_requests": "消息请求",
        "menu_private_messages": "私密消息",
        "menu_contact_admin": "联系管理员",
        "menu_vip": "VIP 会员",
        "menu_subscription": "我的订阅",
        "menu_settings": "设置",
        "menu_help": "隐私与安全",
        "menu_blocked": "黑名单用户",
        "menu_report_user": "举报用户",
        "menu_emergency_safety": "紧急安全控制",
        "menu_verify": "重新提交视频认证",
        "discovery_locked": "<b>真人发现已锁定</b>\n需完成注册并通过视频认证。\n当前状态：<b>{ver_status}</b>。",
        "suspended_notice": "您的账号目前因安全审查被暂时限制或暂停。原因：{reason}",
        "banned_notice": "<b>账号已被永久封禁</b>\n由于违反平台安全政策，您的 Zodmate 账号已被永久移除。\n原因：{reason}\n\n禁止使用此账号重新注册。如符合条件，可发送 /appeal 提交一次申诉。",
        "discovery_empty": "暂无符合双向偏好的已认证资料，请稍后再试或调整筛选条件。",
        "profile_card": (
            "<b>{name}, {age}</b>{vip_tag}\n"
            "城市：{city}\n"
            "认证：{verified_label}\n"
            "活跃度：{activity_label}\n"
            "寻找：{purposes}\n"
            "爱好：{interests}\n\n"
            "{bio}"
        ),
        "verified_yes": "已通过视频认证",
        "verified_no": "未认证",
        "activity_recent": "近期活跃",
        "activity_today": "今日活跃",
        "activity_week": "本周活跃",
        "activity_inactive": "暂不活跃",
        "btn_like": "喜欢",
        "btn_dislike": "不喜欢",
        "btn_pass": "跳过",
        "btn_msg_request": "发送消息请求",
        "btn_why_match": "为什么匹配？",
        "why_match_header": "匹配度：{score}%（置信度 {confidence}%）\n\n{reasons}",
        "btn_block": "拉黑",
        "btn_report": "举报用户",
        "btn_back_menu": "返回主菜单",
        "liked_recorded": "已私密发送喜欢，正在加载下一位...",
        "disliked_recorded": "已记录，正在加载下一位...",
        "passed_recorded": "暂时跳过，正在加载下一位...",
        "mutual_match_notify": "<b>配对成功！</b>\n\n您和 <b>{peer_name}, {peer_age}</b>（{peer_city}）互相喜欢。双方 Telegram 身份始终严格保密。",
        "btn_open_chat": "开启私密对话",
        "ask_request_media": "<b>向 {peer_name} 发送消息请求</b>\n\n请发送<b>文字</b>、<b>语音</b>或<b>视频</b>。您的身份完全保密，对方同意后才会开启对话。发送 /cancel 取消。",
        "request_sent": "消息请求已私密送达 {peer_name}。",
        "request_incoming": "<b>新的消息请求</b>\n来自：<b>{sender_name}, {sender_age}</b>（{sender_city}）\n目的：{purposes}\n类型：{media_type}",
        "btn_accept_req": "接受请求",
        "btn_decline_req": "拒绝",
        "request_accepted_recipient": "请求已接受！您现在可以与 <b>{peer_name}</b> 私密聊天。",
        "request_accepted_sender": "<b>消息请求已通过！</b>\n<b>{peer_name}</b> 接受了您的请求，点击下方开始匿名私聊。",
        "request_declined": "已拒绝该消息请求。",
        "chat_started": "<b>与 {peer_name} 的私密中继聊天</b>\n请在下方直接发送<b>文字、语音或视频</b>，Zodmate 将转交 {peer_name}。除非点击<b>分享我的 Telegram 链接</b>，否则您的用户名和 ID 始终保密。",
        "btn_share_tg_link": "分享我的 Telegram 链接",
        "btn_open_telegram_dm": "在 Telegram 联系 {handle}",
        "tg_link_shared_self": "您的 Telegram 联系链接（<b>{handle}</b>）已发送给 <b>{peer_name}</b>。",
        "tg_link_shared_peer": "<b>{peer_name}</b> 分享了其 Telegram 联系链接（<b>{handle}</b>），点击下方即可直接私信！",
        "btn_leave_chat": "离开对话",
        "chat_relayed_prefix": "<b>{sender_name}：</b>",
        "chat_peer_unavailable": "该对话已关闭或对方已暂停接收消息。",
        "no_matches": "您还没有活跃对话，去“发现成员”看看吧！",
        "no_pending_requests": "暂无待处理的消息请求。",
        "choose_conversation": "<b>您的私密对话</b>\n选择联系人回复：",
        "blocked_confirmed": "已拉黑该用户，对方将不再出现且无法联系您。",
        "report_choose_category": "<b>举报用户 — 选择安全类别</b>\n您的身份绝对保密，绝不会告知被举报人。",
        "rep_cat_scam_fraud": "1. 疑似诈骗或欺诈",
        "rep_cat_underage": "2. 未满 18 周岁用户",
        "rep_cat_sexual_exploitation": "3. 疑似性犯罪或性剥削",
        "rep_cat_sexual_harassment": "4. 性骚扰或不良骚扰信息",
        "rep_cat_fake_impersonation": "5. 虚假资料或冒充他人",
        "rep_cat_catfishing": "6. 虚假身份诱导（Catfishing）",
        "rep_cat_threats_blackmail": "7. 威胁、恐吓或敲诈勒索",
        "rep_cat_abusive_content": "8. 发送不当或辱骂性内容",
        "rep_cat_harassment_stalking": "9. 骚扰或跟踪纠缠",
        "rep_cat_suspicious_money": "10. 可疑索要钱财",
        "rep_cat_illegal_dangerous": "11. 违法或危险内容",
        "rep_cat_other_safety": "12. 其他安全问题",
        "ask_report_reason": "<b>描述经过</b>\n请用文字说明发生的情况（至少 10 个字符，或发送 /cancel）。",
        "ask_report_evidence": "<b>提交佐证材料（可选，支持多项）</b>\n可发送聊天截图、照片、短视频、语音、文件或转发消息。\n<i>重要提示：切勿发送涉未成年人或露骨图像作为年龄证明。</i>\n完成后点击 <b>提交举报</b>。",
        "evidence_added": "证据 #{count} 已私密保存。可继续发送或点击提交举报。",
        "btn_submit_report": "提交举报",
        "report_submitted_ref": "<b>举报已私密提交</b>\n编号：<code>{ref}</code>\n优先级：<b>{severity}</b> · 证据数：<b>{count}</b>\n\n您的身份已严格保密，安全管理员已收到通知。",
        "report_rate_limited": "您已达到 24 小时举报上限，如遇紧急情况请联系管理员。",
        "report_duplicate": "您近期已针对该用户和类别提交过举报，团队正在核查中。",
        "emergency_menu": "<b>紧急安全控制</b>\n• 暂停接收消息：<b>{paused}</b>\n• 隐藏个人资料：<b>{hidden}</b>",
        "ai_intro": (
            "<b>Zodmate — AI 浪漫伴侣</b>\n\n"
            "<i>声明：我是 Zodmate，由 Gemini 驱动的人工智能伴侣，并非真人。</i>\n\n"
            "无论您想用中文还是其他语言倾诉、闲聊或写诗，我都在这里陪伴您。\n\n"
            "发送 /menu 返回主菜单，或 /reset_ai 重置记忆。"
        ),
        "ai_missing_key": "服务器尚未配置 GEMINI_API_KEY。",
        "ai_reset_done": "AI 对话记忆已清空，让我们重新开始吧！",
        "settings_menu": (
            "<b>设置</b>\n"
            "昵称：{name}（{age}）\n"
            "城市：{city}\n"
            "年龄偏好：{min_age}–{max_age}\n"
            "语言：{lang}\n"
            "显示 VIP 徽章：{vip_badge}\n"
            "隐藏资料：{hidden}\n"
            "认证状态：{ver_status}"
        ),
        "btn_switch_lang": "语言: EN / አማ / ES / AR / 中文 / FR",
        "btn_edit_age_range": "修改年龄偏好",
        "btn_edit_bio": "修改简介",
        "btn_edit_purposes": "修改交友目的",
        "btn_edit_interests": "修改兴趣标签",
        "btn_toggle_vip_badge": "切换 VIP 徽章",
        "btn_toggle_hide_profile": "隐藏 / 显示资料",
        "btn_delete_account": "永久删除账号",
        "confirm_delete": "<b>确定永久删除账号？</b>\n这将永久删除您的资料、配对、消息与认证记录。",
        "btn_confirm_delete": "确认全部删除",
        "btn_cancel_delete": "取消",
        "account_deleted": "您的 Zodmate 账号及数据已永久删除。发送 /start 可重新注册。",
        "status_unsubmitted": "未提交",
        "status_pending": "审核中",
        "status_approved": "已通过",
        "status_rejected": "已拒绝",
        "admin_only": "此命令仅限授权管理员使用。",
        "cancelled": "已取消，正在返回主菜单。",
        "contact_admin_intro": "<b>私信联系 Zodmate 管理员</b>\n发送私密消息以反馈问题、求助或投诉（发送 /cancel 取消）：",
        "contact_admin_sent": "消息已送达 Zodmate 管理员（{timestamp}）。",
        "admin_reply_banner": "<b>Zodmate 管理员回复</b>（{timestamp}）：\n\n{text}",
        "admin_announcement_banner": "<b>Zodmate 官方公告</b>（{timestamp}）：\n\n{text}",
        "vip_overview": "<b>VIP 会员</b>\nVIP 提升发现排序与 AI 推荐优先级（不保证配对，不越过对方偏好或同意）。\n当前等级：<b>{tier}</b>\n请选择方案：",
        "my_subscription": "<b>我的订阅</b>\n等级：<b>{tier}</b>\n状态：<b>{status}</b>\n到期时间：<b>{expires}</b>\nVIP 徽章：<b>{badge}</b>",
        "vip_renew_reminder": "<b>VIP 续费提醒</b>\n您的 Zodmate VIP 将在 {days_left} 天后（{expires_at}）到期。",
        "manual_match_menu": "<b>手动筛选匹配</b>\n按自定义条件浏览已认证资料。\n当前筛选：{filters}",
        "mutual_likes_header": "<b>互相喜欢</b>",
        "mutual_likes_empty": "暂无互相喜欢的资料。",
        "likes_header": "<b>我发送的喜欢</b>",
        "likes_empty": "您尚未喜欢任何资料。",
        "intro_proposal": "<b>Zodmate 精选引荐</b>\n\n向您推荐 <b>{peer_name}, {peer_age}</b>（{peer_city}）。\n目的：{purposes}\n<i>{note}</i>\n双方均同意后才会开启私密聊天。",
        "intro_accepted_wait": "您已接受引荐，正等待 {peer_name} 回复。",
        "intro_both_accepted": "<b>引荐确认！</b>\n双方均已同意，点击下方与 <b>{peer_name}</b> 私密聊天。",
        "intro_declined": "已婉拒该引荐。",
        "blocked_list_header": "<b>黑名单列表</b>\n点击可解除拉黑：",
        "blocked_list_empty": "您未拉黑任何用户。",
        "btn_skip_photo": "跳过照片",
        "ask_photo_verification": "<b>轻量照片验证</b>\n请发送一张清晰的自拍照片，以便管理员核验您的账号。",
        "onboarding_fast_completed": "<b>注册完成！</b>\n您的资料已就绪，管理员当前已暂停视频核验步骤。",
        "btn_remove_photo": "删除我的头像",
        "photo_removed": "您的个人头像已删除。",
        "btn_edit_photo": "更换 / 编辑头像",
        "ask_edit_photo": "<b>更新个人头像</b>\n请发送一张清晰的新照片以替换或更新您当前的头像（验证后也可随时编辑）：",
        "photo_updated": "您的个人头像已更新。",
        "btn_open_mini_app": "打开 Zodmate 应用",
        "ask_hobbies": (
            "<b>兴趣爱好</b>\n"
            "点击选择下方爱好，或输入自定义爱好（用逗号分隔，例如：<i>咖啡, 音乐, 旅行</i>）："
        ),
        "btn_confirm_hobbies": "确认爱好",
    },
    "fr": {
        "choose_language": (
            "Bienvenue sur <b>Zodmate — Compagnon IA &amp; Rencontres Authentiques</b>.\n\n"
            "Veuillez choisir votre langue préférée :"
        ),
        "privacy_notice": (
            "<b>Confidentialité, Sécurité &amp; Politique 18+</b>\n\n"
            "Avant de commencer, veuillez accepter nos règles :\n"
            "• <b>18+ Uniquement :</b> Vous devez avoir au moins 18 ans. Les comptes de mineurs sont strictement interdits.\n"
            "• <b>Protection d'Identité :</b> Les autres membres ne voient jamais votre pseudo Telegram, numéro ou ID. L'accès privé est réservé aux administrateurs habilités et audité.\n"
            "• <b>Vérification Obligatoire :</b> La découverte de profils réels se débloque après validation de votre selfie vidéo de 5 secondes.\n"
            "• <b>Sécurité &amp; Zéro Exploitation :</b> Arnaques, menaces, chantage, usurpation et exploitation sexuelle entraînent un bannissement permanent.\n"
            "• <b>Transparence IA :</b> Le compagnon Zodmate est une intelligence artificielle, pas une personne réelle.\n\n"
            "Confirmez-vous avoir 18 ans ou plus et accepter ces conditions ?"
        ),
        "btn_accept_privacy": "J'ai 18+ et j'accepte",
        "btn_decline_privacy": "Refuser",
        "privacy_declined": "Inscription annulée. Revenez à tout moment avec /start.",
        "ask_photo": "<b>Étape 1/10 — Photo de Profil</b>\nVeuillez envoyer une photo claire de vous.",
        "invalid_photo": "Veuillez envoyer une photo (pas un fichier ni du texte).",
        "ask_name": "<b>Étape 2/10 — Prénom / Pseudo public</b>\nQuel nom souhaitez-vous afficher ? (2–40 caractères)",
        "invalid_name": "Veuillez saisir un nom valide entre 2 et 40 caractères.",
        "ask_age": "<b>Étape 3/10 — Votre Âge</b>\nIndiquez votre âge (<b>18 ans minimum</b>).",
        "underage_error": "Zodmate est strictement réservé aux adultes de 18 ans et plus.",
        "invalid_age": "Veuillez entrer un âge valide entre 18 et 99.",
        "ask_gender": "<b>Étape 4/10 — Votre Genre</b>\nSélectionnez votre genre :",
        "gender_woman": "Femme",
        "gender_man": "Homme",
        "gender_non_binary": "Non-binaire",
        "ask_interested_in": "<b>Étape 5/10 — Qui Souhaitez-vous Rencontrer</b>\nSélectionnez votre préférence :",
        "interest_women": "Femmes",
        "interest_men": "Hommes",
        "interest_everyone": "Tout le monde",
        "ask_city": "<b>Étape 6/10 — Ville / Localisation</b>\nIndiquez votre ville ou quartier général sans jamais partager d'adresse exacte.",
        "invalid_city": "Veuillez saisir une ville valide (2–60 caractères).",
        "ask_bio": "<b>Étape 7/10 — Courte Biographie</b>\nPrésentez-vous brièvement (10–300 caractères).",
        "invalid_bio": "Veuillez écrire une bio entre 10 et 300 caractères.",
        "ask_purposes": "<b>Étape 8/10 — Objectif de Relation</b>\nSélectionnez un ou plusieurs objectifs puis appuyez sur <b>Confirmer</b> :",
        "purpose_need_one": "Veuillez sélectionner au moins un objectif.",
        "btn_confirm_purposes": "Confirmer les Objectifs",
        "purpose_serious_relationship": "Relation sérieuse",
        "purpose_blind_date": "Rendez-vous à l'aveugle",
        "purpose_sex_only": "Relation charnelle uniquement (18+ consensuel)",
        "purpose_online_talking_friend": "Ami(e) de discussion en ligne",
        "purpose_friend_zone": "Amitié",
        "purpose_like_like": "Affinités / voyons où cela mène",
        "ask_min_age": "<b>Étape 9/10 — Âge Minimum Préféré</b>\nEntrez l'âge minimum souhaité (18–99) :",
        "ask_max_age": "<b>Étape 9/10 — Âge Maximum Préféré</b>\nEntrez l'âge maximum souhaité ({min_age}–99) :",
        "invalid_age_range": "Veuillez entrer un âge valide entre {min_val} et {max_val}.",
        "ask_video_selfie": (
            "<b>Étape 10/10 — Vérification par Selfie Vidéo (5s)</b>\n\n"
            "Enregistrez une courte <b>vidéo selfie (~5 secondes)</b> avec la caméra Telegram.\n"
            "<i>Note de transparence :</i> L'API Bot de Telegram ne prouve pas la capture en direct ; la vidéo passe des contrôles automatisés de durée puis une vérification humaine."
        ),
        "invalid_video": "Veuillez envoyer une vidéo ou note vidéo circulaire de 3 à 12 secondes.",
        "video_too_short_or_long": "Votre vidéo dure {duration}s. Veuillez envoyer une vidéo entre 3 et 12 secondes (~5s).",
        "verification_submitted": (
            "<b>Profil Complet &amp; Vérification Envoyée !</b>\n\n"
            "Contrôles automatiques : <b>Réussis</b> ({duration}s).\n"
            "Statut : <b>En attente de validation</b>.\n\n"
            "La découverte s'ouvrira dès approbation. En attendant, vous pouvez discuter avec <b>Zodmate IA</b> ou contacter un administrateur."
        ),
        "verification_approved_dm": "<b>Vérification Approuvée !</b>\nVotre profil est vérifié. Ouvrez <b>Découvrir</b> depuis le menu principal.",
        "verification_rejected_dm": "<b>Vérification Refusée</b>\nMotif : {reason}\n\nUtilisez /verify pour soumettre un nouveau selfie vidéo de ~5s.",
        "main_menu": "<b>Menu Principal Zodmate</b>\nVérification : <b>{ver_status}</b> · Abonnement : <b>{vip_label}</b>\nChoisissez une option :",
        "menu_ai": "Compagnon IA",
        "menu_discover": "Découvrir des Profils",
        "menu_manual_match": "Recherche Manuelle",
        "menu_my_profile": "Mon Profil",
        "menu_likes": "Likes Envoyés",
        "menu_mutual_likes": "Likes Mutuels",
        "menu_matches": "Mes Matchs",
        "menu_requests": "Demandes de Message",
        "menu_private_messages": "Messages Privés",
        "menu_contact_admin": "Contacter Admin",
        "menu_vip": "Abonnement VIP",
        "menu_subscription": "Mon Abonnement",
        "menu_settings": "Paramètres",
        "menu_help": "Confidentialité & Sécurité",
        "menu_blocked": "Utilisateurs Bloqués",
        "menu_report_user": "Signaler un Utilisateur",
        "menu_emergency_safety": "Contrôles d'Urgence",
        "menu_verify": "Renvoyer Vidéo de Vérification",
        "discovery_locked": "<b>Découverte Verrouillée</b>\nComplétez l'inscription et la vérification vidéo.\nStatut actuel : <b>{ver_status}</b>.",
        "suspended_notice": "Votre compte est temporairement restreint ou suspendu pour contrôle de sécurité. Motif : {reason}",
        "banned_notice": "<b>Compte Banni Définitivement</b>\nVotre compte Zodmate a été supprimé pour infraction aux règles de sécurité.\nMotif : {reason}\n\nLa réinscription est bloquée. Si éligible, soumettez un appel via /appeal.",
        "discovery_empty": "Aucun profil compatible disponible pour le moment. Revenez bientôt ou ajustez vos filtres.",
        "profile_card": (
            "<b>{name}, {age}</b>{vip_tag}\n"
            "Ville : {city}\n"
            "Vérification : {verified_label}\n"
            "Activité : {activity_label}\n"
            "Recherche : {purposes}\n"
            "Loisirs : {interests}\n\n"
            "{bio}"
        ),
        "verified_yes": "Selfie Vidéo Vérifié",
        "verified_no": "Non vérifié",
        "activity_recent": "Actif récemment",
        "activity_today": "Actif aujourd'hui",
        "activity_week": "Actif cette semaine",
        "activity_inactive": "Inactif",
        "btn_like": "Aimer",
        "btn_dislike": "Passer (Non)",
        "btn_pass": "Ignorer",
        "btn_msg_request": "Envoyer Demande de Message",
        "btn_why_match": "Pourquoi ce match ?",
        "why_match_header": "Compatibilité : {score}% (confiance {confidence}%)\n\n{reasons}",
        "btn_block": "Bloquer",
        "btn_report": "Signaler",
        "btn_back_menu": "Menu Principal",
        "liked_recorded": "Like envoyé en privé. Profil suivant...",
        "disliked_recorded": "Profil écarté. Profil suivant...",
        "passed_recorded": "Ignoré pour l'instant. Profil suivant...",
        "mutual_match_notify": "<b>Match Mutuel !</b>\n\nVous et <b>{peer_name}, {peer_age}</b> ({peer_city}) vous êtes plu. Vos identifiants Telegram restent invisibles.",
        "btn_open_chat": "Ouvrir Discussion Privée",
        "ask_request_media": "<b>Demande de Message à {peer_name}</b>\n\nEnvoyez un <b>texte</b>, un <b>message vocal</b> ou une <b>vidéo</b>. Votre identité reste masquée. Envoyez /cancel pour annuler.",
        "request_sent": "Demande envoyée en privé à {peer_name}.",
        "request_incoming": "<b>Nouvelle Demande de Message</b>\nDe : <b>{sender_name}, {sender_age}</b> ({sender_city})\nRecherche : {purposes}\nType : {media_type}",
        "btn_accept_req": "Accepter",
        "btn_decline_req": "Refuser",
        "request_accepted_recipient": "Demande acceptée ! Vous pouvez discuter en privé avec <b>{peer_name}</b>.",
        "request_accepted_sender": "<b>Demande Acceptée !</b>\n<b>{peer_name}</b> a accepté. Appuyez ci-dessous pour discuter en privé.",
        "request_declined": "Demande refusée.",
        "chat_started": "<b>Discussion Privée avec {peer_name}</b>\nÉcrivez et envoyez votre <b>texte, audio ou vidéo</b> ci-dessous ; Zodmate le transmettra à {peer_name}. Votre pseudo et ID restent masqués sauf si vous appuyez sur <b>Partager Mon Lien Telegram</b>.",
        "btn_share_tg_link": "Partager Mon Lien Telegram",
        "btn_open_telegram_dm": "Contacter {handle} sur Telegram",
        "tg_link_shared_self": "Votre lien Telegram (<b>{handle}</b>) a été partagé avec <b>{peer_name}</b>.",
        "tg_link_shared_peer": "<b>{peer_name}</b> a partagé son lien Telegram (<b>{handle}</b>). Appuyez ci-dessous pour ouvrir la discussion Telegram !",
        "btn_leave_chat": "Quitter le Chat",
        "chat_relayed_prefix": "<b>{sender_name} :</b> ",
        "chat_peer_unavailable": "Cette discussion n'est plus active ou les messages sont en pause.",
        "no_matches": "Aucune conversation active pour l'instant. Essayez Découvrir !",
        "no_pending_requests": "Aucune demande de message en attente.",
        "choose_conversation": "<b>Vos Conversations Privées</b>\nChoisissez un échange :",
        "blocked_confirmed": "Utilisateur bloqué. Il ne pourra plus vous voir ni vous contacter.",
        "report_choose_category": "<b>Signaler un Utilisateur — Catégorie</b>\nVotre identité reste strictement confidentielle.",
        "rep_cat_scam_fraud": "1. Arnaque ou fraude suspectée",
        "rep_cat_underage": "2. Utilisateur mineur (moins de 18 ans)",
        "rep_cat_sexual_exploitation": "3. Exploitation ou infraction sexuelle suspectée",
        "rep_cat_sexual_harassment": "4. Harcèlement sexuel / messages indésirables",
        "rep_cat_fake_impersonation": "5. Faux profil ou usurpation d'identité",
        "rep_cat_catfishing": "6. Catfishing ou identité trompeuse",
        "rep_cat_threats_blackmail": "7. Menaces, intimidation ou chantage",
        "rep_cat_abusive_content": "8. Contenu inapproprié ou abusif",
        "rep_cat_harassment_stalking": "9. Harcèlement ou traque",
        "rep_cat_suspicious_money": "10. Demande d'argent suspecte",
        "rep_cat_illegal_dangerous": "11. Contenu illégal ou dangereux",
        "rep_cat_other_safety": "12. Autres problèmes de sécurité",
        "ask_report_reason": "<b>Décrivez les Faits</b>\nExpliquez ce qui s'est passé (minimum 10 caractères, ou /cancel).",
        "ask_report_evidence": "<b>Joindre des Preuves (Optionnel, Plusieurs Possibles)</b>\nEnvoyez captures, photos, courtes vidéos, audios ou documents.\n<i>Important : N'envoyez jamais d'images explicites comme preuve d'âge ou impliquant des mineurs.</i>\nAppuyez sur <b>Envoyer le Signalement</b> une fois terminé.",
        "evidence_added": "Preuve #{count} ajoutée en privé. Continuez ou appuyez sur Envoyer le Signalement.",
        "btn_submit_report": "Envoyer le Signalement",
        "report_submitted_ref": "<b>Signalement Envoyé en Privé</b>\nRéférence : <code>{ref}</code>\nPriorité : <b>{severity}</b> · Preuves : <b>{count}</b>\n\nVotre identité est protégée et l'équipe sécurité a été alertée.",
        "report_rate_limited": "Limite de signalements sur 24h atteinte. Contactez l'Admin en cas d'urgence.",
        "report_duplicate": "Un signalement récent existe déjà pour ce compte et cette catégorie.",
        "emergency_menu": "<b>Contrôles de Sécurité d'Urgence</b>\n• Messages entrants en pause : <b>{paused}</b>\n• Profil masqué : <b>{hidden}</b>",
        "ai_intro": (
            "<b>Zodmate — Compagnon Romantique IA</b>\n\n"
            "<i>Transparence : Je suis Zodmate, une IA propulsée par Gemini — je ne suis pas une personne réelle.</i>\n\n"
            "Je suis là pour une conversation chaleureuse, complice et attentive en français ou dans une autre langue. À quoi pensez-vous ?\n\n"
            "Envoyez /menu pour revenir ou /reset_ai pour réinitialiser."
        ),
        "ai_missing_key": "GEMINI_API_KEY doit être configurée sur le serveur pour Zodmate IA.",
        "ai_reset_done": "Mémoire de conversation effacée. Repartons à zéro !",
        "settings_menu": (
            "<b>Paramètres</b>\n"
            "Nom : {name} ({age})\n"
            "Ville : {city}\n"
            "Tranche d'âge : {min_age}–{max_age}\n"
            "Langue : {lang}\n"
            "Badge VIP visible : {vip_badge}\n"
            "Profil masqué : {hidden}\n"
            "Vérification : {ver_status}"
        ),
        "btn_switch_lang": "Langue: EN / አማ / ES / AR / 中文 / FR",
        "btn_edit_age_range": "Modifier Tranche d'Âge",
        "btn_edit_bio": "Modifier la Bio",
        "btn_edit_purposes": "Modifier Objectifs",
        "btn_edit_interests": "Modifier Intérêts",
        "btn_toggle_vip_badge": "Afficher/Masquer Badge VIP",
        "btn_toggle_hide_profile": "Masquer / Afficher Profil",
        "btn_delete_account": "Supprimer Mon Compte",
        "confirm_delete": "<b>Supprimer Définitivement le Compte ?</b>\nToutes vos données, matchs et messages Zodmate seront effacés.",
        "btn_confirm_delete": "Oui, Tout Supprimer",
        "btn_cancel_delete": "Annuler",
        "account_deleted": "Votre compte Zodmate a été supprimé définitivement. Envoyez /start pour vous réinscrire.",
        "status_unsubmitted": "Non envoyé",
        "status_pending": "En attente",
        "status_approved": "Approuvé",
        "status_rejected": "Refusé",
        "admin_only": "Cette commande est réservée aux administrateurs.",
        "cancelled": "Annulé. Retour au menu principal.",
        "contact_admin_intro": "<b>Contacter l'Administrateur Zodmate</b>\nEnvoyez un message privé pour signaler un problème ou demander de l'aide (ou /cancel) :",
        "contact_admin_sent": "Message transmis à l'Administrateur Zodmate ({timestamp}).",
        "admin_reply_banner": "<b>Réponse de l'Administrateur Zodmate</b> ({timestamp}) :\n\n{text}",
        "admin_announcement_banner": "<b>Annonce Officielle Zodmate</b> ({timestamp}) :\n\n{text}",
        "vip_overview": "<b>Abonnement VIP</b>\nVIP améliore votre classement en découverte sans jamais garantir un match ni contourner le consentement.\nOffre actuelle : <b>{tier}</b>\nChoisissez une formule :",
        "my_subscription": "<b>Mon Abonnement</b>\nOffre : <b>{tier}</b>\nStatut : <b>{status}</b>\nExpiration : <b>{expires}</b>\nBadge VIP : <b>{badge}</b>",
        "vip_renew_reminder": "<b>Rappel de Renouvellement VIP</b>\nVotre VIP Zodmate expire dans {days_left} jour(s) le {expires_at}.",
        "manual_match_menu": "<b>Recherche Manuelle</b>\nParcourez les profils vérifiés avec vos filtres.\nFiltres actifs : {filters}",
        "mutual_likes_header": "<b>Likes Mutuels</b>",
        "mutual_likes_empty": "Aucun like mutuel pour le moment.",
        "likes_header": "<b>Vos Likes Envoyés</b>",
        "likes_empty": "Vous n'avez encore envoyé aucun like.",
        "intro_proposal": "<b>Mise en Relation Suggérée par Zodmate</b>\n\nNous vous proposons de rencontrer <b>{peer_name}, {peer_age}</b> ({peer_city}).\nObjectif : {purposes}\n<i>{note}</i>\nLes deux membres doivent accepter avant l'ouverture du chat.",
        "intro_accepted_wait": "Accepté ! En attente de la réponse de {peer_name}.",
        "intro_both_accepted": "<b>Mise en Relation Confirmée !</b>\nVous avez tous deux accepté. Appuyez ci-dessous pour discuter avec <b>{peer_name}</b>.",
        "intro_declined": "Mise en relation refusée.",
        "blocked_list_header": "<b>Utilisateurs Bloqués</b>\nAppuyez pour débloquer :",
        "blocked_list_empty": "Vous n'avez bloqué aucun utilisateur.",
        "btn_skip_photo": "Passer la photo",
        "ask_photo_verification": "<b>Vérification légère par photo</b>\nVeuillez envoyer un selfie clair afin qu'un administrateur vérifie votre compte.",
        "onboarding_fast_completed": "<b>Inscription terminée !</b>\nVotre profil est prêt. La vérification vidéo est temporairement désactivée par l'administrateur.",
        "btn_remove_photo": "Supprimer ma photo",
        "photo_removed": "Votre photo de profil a été supprimée.",
        "btn_edit_photo": "Changer / Modifier photo",
        "ask_edit_photo": "<b>Mettre à jour la photo de profil</b>\nEnvoyez une nouvelle photo claire pour remplacer ou modifier votre photo actuelle (modifiable à tout moment) :",
        "photo_updated": "Votre photo de profil a été mise à jour.",
        "btn_open_mini_app": "Ouvrir l'app Zodmate",
        "ask_hobbies": (
            "<b>Loisirs et Centres d'intérêt</b>\n"
            "Sélectionnez vos loisirs ci-dessous ou saisissez-les séparés par des virgules (ex. <i>Café, Musique, Voyage</i>) :"
        ),
        "btn_confirm_hobbies": "Confirmer les loisirs",
    },
}


def language_label(lang: str) -> str:
    return LANGUAGE_NAMES.get(lang, LANGUAGE_NAMES["en"])


def t(lang: str, key: str, /, **kwargs: object) -> str:
    language = lang if lang in SUPPORTED_LANGUAGES else "en"
    template = STRINGS[language].get(key) or STRINGS["en"].get(key, key)
    if kwargs:
        return template.format(**kwargs)
    return template


def format_purposes(lang: str, purposes: list[str]) -> str:
    labels = [t(lang, f"purpose_{code}") for code in purposes]
    return ", ".join(labels) if labels else "-"
