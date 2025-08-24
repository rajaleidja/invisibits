from PIL import Image
from io import BytesIO
import logging
import sys
import struct
import piexif
from PIL.ExifTags import TAGS

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def safe_log_password(password):
    """password logging"""
    if not password:
        return "None"
    if len(password) <= 2:
        return "'**'"
    return f"'{password[0]}***{password[-1]}' (len={len(password)})"

def sanitize_input(input_str):
    """Basic input sanitization to prevent XSS"""
    if not input_str:
        return input_str
    # Проверяем на явные XSS-атаки
    if any(tag in input_str.lower() for tag in ['<script>', '<img', '<svg', 'onerror', 'onload']):
        raise ValueError("XSS is not allowed")
    return input_str

def xor_crypt(data, password):
    """XOR CRYPT"""
    if not password:
        return data
    
    try:
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        password_bytes = password.encode('utf-8')
        salt = b'st3g0_s@1t_'
        password_bytes = salt + password_bytes
        
        result = bytearray()
        for i in range(len(data)):
            result.append(data[i] ^ password_bytes[i % len(password_bytes)])
        
        return bytes(result)
    except Exception as e:
        logger.error(f"XOR crypt failed: {str(e)}")
        raise ValueError("Encryption error")

def encode_lsb(original_image_bytes, message, password=None):
    """encoding LSB for PNG"""
    try:
        message = sanitize_input(message)
        message_bytes = xor_crypt(message, password) if password else message.encode('utf-8')
        
        with Image.open(BytesIO(original_image_bytes)) as img:
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            pixels = img.load()
            width, height = img.size
            message_bytes += b'\x00'
            
            bits = []
            for byte in message_bytes:
                bits.extend([(byte >> i) & 1 for i in range(7, -1, -1)])
            
            if len(bits) > width * height * 3:
                raise ValueError("Message too large for image")
            
            index = 0
            for y in range(height):
                for x in range(width):
                    if index >= len(bits):
                        break
                    
                    r, g, b = pixels[x, y]
                    if index < len(bits):
                        r = (r & 0xFE) | bits[index]
                        index += 1
                    if index < len(bits):
                        g = (g & 0xFE) | bits[index]
                        index += 1
                    if index < len(bits):
                        b = (b & 0xFE) | bits[index]
                        index += 1
                    
                    pixels[x, y] = (r, g, b)
            
            output = BytesIO()
            img.save(output, format='PNG')
            return output.getvalue()
            
    except Exception as e:
        logger.error(f"PNG encode failed: {str(e)}")
        raise

def decode_lsb(encoded_image_bytes, password=None):
    """decoding LSB for PNG"""
    try:
        with Image.open(BytesIO(encoded_image_bytes)) as img:
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            pixels = img.load()
            width, height = img.size
            
            bits = []
            message_bytes = bytearray()
            
            for y in range(height):
                for x in range(width):
                    r, g, b = pixels[x, y]
                    bits.extend([r & 1, g & 1, b & 1])
                    
                    while len(bits) >= 8:
                        byte = sum(bits[i] << (7-i) for i in range(8))
                        bits = bits[8:]
                        
                        if byte == 0:
                            message = xor_crypt(message_bytes, password) if password else message_bytes.decode('utf-8')
                            return message
                            
                        message_bytes.append(byte)
            
            raise ValueError("End marker not found")
            
    except Exception as e:
        logger.error(f"PNG decode failed: {str(e)}")
        raise

def encode_jpg_metadata(original_bytes, message, password=None):
    """metadata encoding for JPG"""
    try:
        message = sanitize_input(message)
        if password:
            salt = b'\x1F\x2A\x3B'
            message_bytes = salt + message.encode('utf-8')
            message_bytes = xor_crypt(message_bytes, password)
        else:
            message_bytes = message.encode('utf-8')
        
        exif_dict = {
            "0th": {
                piexif.ImageIFD.Make: "InvisiBits",
                piexif.ImageIFD.Model: "SteganoApp"
            },
            "Exif": {
                piexif.ExifIFD.UserComment: message_bytes
            }
        }
        
        exif_bytes = piexif.dump(exif_dict)
        
        with Image.open(BytesIO(original_bytes)) as img:
            output = BytesIO()
            img.save(output, format='JPEG', quality=95, exif=exif_bytes)
            return output.getvalue()
            
    except Exception as e:
        logger.error(f"JPG metadata encode failed: {str(e)}")
        raise

def decode_jpg_metadata(encoded_bytes, password=None):
    """decoding from metadata in JPG"""
    try:
        with Image.open(BytesIO(encoded_bytes)) as img:
            if 'exif' not in img.info:
                raise ValueError("No EXIF data found")
            
            exif_dict = piexif.load(img.info['exif'])
            if piexif.ExifIFD.UserComment not in exif_dict["Exif"]:
                raise ValueError("No hidden message found")
            
            message_bytes = exif_dict["Exif"][piexif.ExifIFD.UserComment]
            
            if password:
                salt = b'\x1F\x2A\x3B'
                decrypted = xor_crypt(message_bytes, password)
                if not decrypted.startswith(salt):
                    raise ValueError("Incorrect password")
                return decrypted[len(salt):].decode('utf-8')
            else:
                if isinstance(message_bytes, bytes):
                    return message_bytes.decode('utf-8')
                return message_bytes
            
    except Exception as e:
        logger.error(f"JPG metadata decode failed: {str(e)}")
        raise

def get_image_format(image_bytes):
    """picture format"""
    try:
        with Image.open(BytesIO(image_bytes)) as img:
            return img.format
    except:
        return None