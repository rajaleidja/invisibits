from http.server import BaseHTTPRequestHandler, HTTPServer
import cgi
from stegano import (
    encode_lsb,
    decode_lsb,
    encode_jpg_metadata,
    decode_jpg_metadata,
    get_image_format,
    safe_log_password
)
import json
import logging

logger = logging.getLogger(__name__)

class StegoHandler(BaseHTTPRequestHandler):
    def _send_file(self, path, content_type):
        try:
            with open(path, 'rb') as f:
                self.send_response(200)
                self.send_header('Content-type', content_type)
                self.end_headers()
                self.wfile.write(f.read())
        except FileNotFoundError:
            self.send_error(404, "File not found")

    def do_GET(self):
        if self.path == '/':
            self._send_file('index.html', 'text/html')
        elif self.path == '/script.js':
            self._send_file('script.js', 'application/javascript')
        elif self.path == '/style.css':
            self._send_file('style.css', 'text/css')
        else:
            self.send_error(404, "Not found")

    def _parse_multipart(self):
        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={'REQUEST_METHOD': 'POST',
                     'CONTENT_TYPE': self.headers['Content-Type']}
        )
        return form

    def do_POST(self):
        try:
            if self.path not in ('/encode', '/decode'):
                self.send_error(404, "Not found")
                return
    
            form = self._parse_multipart()
            
            if 'image' not in form:
                self.send_error(400, "No image provided")
                return
    
            image_file = form['image']
            if not image_file.file:
                self.send_error(400, "Invalid image file")
                return
    
            image_data = image_file.file.read()
            password = form.getvalue('password', '')
            img_format = get_image_format(image_data)
            
            if img_format not in ('JPEG', 'PNG', 'JPG'):
                self.send_error(400, "Only JPG/PNG images supported")
                return
    
            if self.path == '/encode':
                if 'message' not in form:
                    self.send_error(400, "No message provided")
                    return
                
                message = form['message'].value
                try:
                    if img_format == 'PNG':
                        result = encode_lsb(image_data, message, password)
                        content_type = 'image/png'
                        ext = 'png'
                    else:
                        result = encode_jpg_metadata(image_data, message, password)
                        content_type = 'image/jpeg'
                        ext = 'jpg'
                    
                    self.send_response(200)
                    self.send_header('Content-Type', content_type)
                    self.send_header('Content-Disposition', f'attachment; filename="encoded.{ext}"')
                    self.end_headers()
                    self.wfile.write(result)
                    
                except Exception as e:
                    self.send_response(400)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    error_info = {
                        "error": str(e),
                        "password_used": safe_log_password(password),
                        "image_format": img_format
                    }
                    self.wfile.write(json.dumps(error_info).encode('utf-8'))
                
            elif self.path == '/decode':
                try:
                    # First try the appropriate method based on image format
                    if img_format == 'PNG':
                        try:
                            message = decode_lsb(image_data, password)
                        except Exception as lsb_error:
                            # If LSB fails, try metadata (for compatibility with other tools)
                            try:
                                message = decode_jpg_metadata(image_data, password)
                                logger.warning("Used JPG metadata method on PNG image")
                            except:
                                raise lsb_error
                    else:
                        try:
                            message = decode_jpg_metadata(image_data, password)
                        except Exception as meta_error:
                            # If metadata fails, try LSB (for compatibility with other tools)
                            try:
                                message = decode_lsb(image_data, password)
                                logger.warning("Used LSB method on JPG image")
                            except:
                                raise meta_error

                    self.send_response(200)
                    self.send_header('Content-type', 'text/plain')
                    self.end_headers()
                    self.wfile.write(message.encode('utf-8'))

                except Exception as e:
                    self.send_response(400)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    response = {
                        "error": str(e),
                        "solution": "Check the image and password",
                        "password_used": safe_log_password(password),
                        "image_format": img_format
                    }
                    self.wfile.write(json.dumps(response).encode('utf-8'))
    
        except Exception as e:
            logger.error(f"Server error: {str(e)}", exc_info=True)
            self.send_error(500, f"Server Error: {str(e)}")

if __name__ == '__main__':
    server = HTTPServer(('localhost', 8000), StegoHandler)
    print("Server running at http://localhost:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
    print("Server stopped")