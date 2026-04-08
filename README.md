# Subtitle Player (SRT-based Text Playback Tool)

A lightweight web-based subtitle player that displays text according to SRT timecodes.

Designed for film studies, subtitle-based artworks, kinetic typography, and text-driven visual projects.

Supports desktop and mobile browsers.

---

## ✨ Features

- 📂 Upload `.srt` subtitle files
- ▶️ Play / Pause control
- ⏱ Timeline slider (mobile-friendly)
- 🔍 Adjustable font size (A− / A+)
- 📱 Mobile & fullscreen support
- 🎨 Black background + blue cinematic text style
- ⚡ No backend, no dependencies

---

## 📝 Changelog

### 2026-04-08

- 🔤 **Encoding support**: Added GBK/GB2312 encoding detection with UTF-8 fallback, fixing garbled text when uploading Chinese subtitle files
- 🛠 **Parser improvements**:
  - Unified `\r\n` and `\n` line ending handling
  - Locate timecode lines by searching for `-->` instead of assuming a fixed line position
  - Support both `,` and `.` as millisecond separators
  - Added try-catch error handling for individual subtitle blocks
