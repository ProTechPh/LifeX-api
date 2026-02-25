"""
Test script to convert images to base64 for face login testing
Usage: python test_face_base64.py path/to/image.jpg
"""
import base64
import sys

def image_to_base64(image_path):
    with open(image_path, 'rb') as img_file:
        return base64.b64encode(img_file.read()).decode('utf-8')

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python test_face_base64.py path/to/image.jpg")
        sys.exit(1)
    
    image_path = sys.argv[1]
    try:
        b64 = image_to_base64(image_path)
        print("\nBase64 encoded image:")
        print(b64)
        print(f"\nLength: {len(b64)} characters")
        print("\nCopy this string to use in Swagger!")
    except Exception as e:
        print(f"Error: {e}")
