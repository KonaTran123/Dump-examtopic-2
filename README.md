# ExamTopics Scraper - AI-102

Tự động scrape câu hỏi exam từ ExamTopics, ẩn popup, lấy suggested answers và tạo PDF.

## 📋 Prerequisites

- Python 3.10+
- macOS/Linux/Windows
- Kết nối internet (VPN có thể cần thiết)

## 🚀 Installation

### 1. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### 2. Cài đặt Playwright browsers

```bash
playwright install chromium
```

## 🔧 Configuration

### Option 1: Chạy mà không VPN (test)
Nếu site không block, có thể chạy trực tiếp:

```bash
python scraper.py
```

### Option 2: Sử dụng VPN/Proxy

Mở file `scraper.py` và update dòng này:

```python
PROXY_URL = None  # Thay thành proxy URL của bạn
```

Ví dụ proxy URLs:
- `"http://user:pass@proxy.com:8080"`
- `"http://127.0.0.1:8888"` (local proxy)
- `"socks5://user:pass@proxy.com:1080"` (SOCKS5 proxy)

## 📝 Usage

### Chạy scraper (test 2 URLs đầu)

```bash
python scraper.py
```

### Chạy tất cả URLs

Mở `scraper.py`, tìm phần này:

```python
# For testing, scrape first few URLs
# Uncomment to test with all URLs: 
# await scraper.scrape_all(urls, OUTPUT_PDF)

# Test with first 2 URLs
await scraper.scrape_all(urls[:2], OUTPUT_PDF)
```

Thay bằng:

```python
# Scrape all URLs
await scraper.scrape_all(urls, OUTPUT_PDF)
```

### Config output file

Trong `main()` function, update:

```python
OUTPUT_PDF = "AI-102_exam_answers.pdf"  # Tên file output
```

## 🎯 Features

✅ Tự động ẩn popup trên trang (dùng JavaScript injection)
✅ Lấy câu hỏi, 4 đáp án (A, B, C, D)
✅ Bấm "Show Suggested Answer" tự động
✅ Download và nhúng ảnh vào PDF
✅ Tạo PDF có format đẹp
✅ Hỗ trợ VPN/Proxy
✅ Error handling & logging

## 🔍 Troubleshooting

### Site block request
→ Cần setup VPN proxy. Hãy test với VPN của bạn hoặc dùng free proxy service.

### Timeout errors
→ Tăng `wait_for_timeout()` giá trị trong script (hiện 1000ms)

### Ảnh không load
→ Có thể site block image download. Bỏ qua bước images hoặc sử dụng VPN

### Suggested Answer không tìm thấy
→ Có thể HTML structure khác. Kiểm tra selector `"button:has-text('Show Suggested Answer')"`

## 📄 Output

- **PDF file**: `AI-102_exam_answers.pdf` (mặc định)
- Chứa tất cả câu hỏi, đáp án, giải thích, và ảnh

## ⚠️ Legal Notice

- Chỉ scrape cho mục đích học tập cá nhân
- Tuân theo Terms of Service của ExamTopics
- Không chia sẻ hoặc bán dữ liệu scraped

## 🛠️ Advanced: Custom VPN Setup (macOS)

Nếu bạn có OpenVPN hoặc custom VPN:

```bash
# Start your VPN first, then:
python scraper.py
```

Hoặc sử dụng local proxy helper (tạo file `vpn_proxy.py`):

```python
# Đang setup...
```

## 📞 Support

- Kiểm tra error message cẩn thận
- Thử test với 1 URL trước (`urls[:1]`)
- Check website structure thay đổi (redesign)

---

**Created**: April 2026
**Script Version**: 1.0
