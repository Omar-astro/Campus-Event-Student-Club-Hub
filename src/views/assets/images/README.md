# Zewail Pulse — View Image Assets

- **Brand Logo:** `src/views/assets/images/zewail-pulse-logo.png` is the static brand logo used across all views.
- **Dynamic User & Content Images:** Hardcoded demo portraits and sample club photos are excluded. Student avatars (`< 2MB` JPG/PNG per FR-03) and event/club images are loaded dynamically from the backend `/uploads/` endpoint (or seeded placeholder URLs).
- **Fallback Behavior:** When `profilePicture` is `NULL`, views render a default icon or initials badge.

