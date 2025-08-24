# InvisiBits Steganography Tool

A secure web application for hiding and extracting secret messages in images using steganography techniques.

## Features

- **Two Steganography Methods**:
  - LSB (Least Significant Bit) encoding for PNG images
  - EXIF metadata encoding for JPG images
- **Password Protection**: Optional XOR encryption with salt for added security
- **Cross-Format Compatibility**: Can attempt to decode images encoded with other tools
- **Security**:
  - XSS protection for all inputs
  - Secure password logging
  - Input sanitization
- **User-Friendly Interface**:
  - Simple encode/decode toggle
  - Automatic file naming
  - Download buttons for results
  - Clear error messages

## How It Works

### Encoding Process
1. User uploads an image (JPG or PNG)
2. Enters a secret message
3. (Optional) Adds a password
4. System:
   - For PNG: Embeds message in pixel data using LSB
   - For JPG: Stores message in EXIF metadata
   - Adds "_steg" suffix to filename
   - Returns modified image

### Decoding Process
1. User uploads an encoded image
2. (Optional) Enters password if used during encoding
3. System:
   - Detects image type
   - Attempts appropriate extraction method
   - Falls back to alternative methods if needed
   - Displays extracted message

## Installation

1. Clone the repository:
```bash
   git clone https://gitea.kood.tech/nikitastrekalov/invisibits.git
   cd invisibits
```
2. Install dependencies:
```bash
pip install Pillow piexif
```
3. Run:
```bash
python server.py
```

## Technical Details
Backend (Python)
- server.py: HTTP server with endpoints for encode/decode
- stegano.py: Core steganography functions
- encode_lsb() / decode_lsb() for PNG
- encode_jpg_metadata() / decode_jpg_metadata() for JPG
- XOR encryption with salt (st3g0_s@1t_)

Frontend (HTML/JS)
- Clean single-page interface
- Client-side validation:
- File size (max 5MB)
- Image type (JPG/PNG only)
- Required fields
- XSS protection through output sanitization

Security Measures
1. Input Sanitization:
```python
def sanitize_input(input_str):
    if any(tag in input_str.lower() for tag in ['<script>', '<img', '<svg', 'onerror']):
        raise ValueError("XSS attempt detected")
```
2. Password Protection:
- XOR encryption with salt
- Secure password logging (shows only first/last character)

Error Handling:
- Clear error messages without exposing system details
- Fallback decoding methods
