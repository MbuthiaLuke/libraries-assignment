import requests
import os
from urllib.parse import urlparse

def is_duplicate_file(filepath, new_content):
    """Check if file already exists with same content without using hashes."""
    if not os.path.exists(filepath):
        return False
    
    # Check if file sizes are different (quick check)
    existing_size = os.path.getsize(filepath)
    new_size = len(new_content)
    
    if existing_size != new_size:
        return False
    
    # If sizes match, do byte-by-byte comparison
    with open(filepath, 'rb') as f:
        existing_content = f.read()
    
    return existing_content == new_content

def get_unique_filename(directory, filename):
    """Generate a unique filename by adding numbers if needed."""
    base, ext = os.path.splitext(filename)
    counter = 1
    new_filename = filename
    filepath = os.path.join(directory, new_filename)
    
    while os.path.exists(filepath):
        new_filename = f"{base}_{counter}{ext}"
        filepath = os.path.join(directory, new_filename)
        counter += 1
    
    return new_filename

def validate_headers(headers):
    """Check important HTTP headers before downloading content."""
    issues = []
    
    # 1. Check Content-Type - should be an image
    content_type = headers.get('Content-Type', '').lower()
    if not content_type.startswith('image/'):
        issues.append(f"Content-Type is '{content_type}', not an image")
    
    # 2. Check Content-Length - prevent huge downloads
    content_length = headers.get('Content-Length')
    if content_length:
        try:
            file_size = int(content_length)
            if file_size > 5 * 1024 * 1024:  # 5MB limit
                issues.append(f"File too large ({file_size/1024/1024:.1f}MB > 5MB limit)")
            elif file_size == 0:
                issues.append("File has zero content length")
        except ValueError:
            issues.append("Invalid Content-Length header")
    
    return issues

def main():
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web\n")
    print("⚠️  SECURITY NOTICE: Only download from trusted sources!")
    print("=" * 50)
    
    # Create secure download directory
    download_dir = "Fetched_Images"
    os.makedirs(download_dir, exist_ok=True)
    
    # Get multiple URLs from user
    urls = []
    while True:
        url = input("\nPlease enter an image URL (or press Enter to finish): ").strip()
        
        if not url:  # User pressed Enter without typing anything
            break
        
        urls.append(url)
        
        # Ask if user wants to add another URL
        another = input("Would you like to add another URL? (y/n): ").strip().lower()
        if another not in ['y', 'yes']:
            break
    
    if not urls:
        print("No URLs provided. Exiting.")
        return
    
    print(f"\nProcessing {len(urls)} URLs with security precautions...\n")
    
    # Process each URL with security measures
    for url in urls:
        try:
            print(f"🔍 Checking: {url}")
            
            # Security: Use timeout
            head_response = requests.head(url, timeout=15, allow_redirects=True)
            head_response.raise_for_status()
            
            # Validate headers before proceeding
            header_issues = validate_headers(head_response.headers)
            
            if header_issues:
                print(f"⚠️  Security issues detected:")
                for issue in header_issues:
                    print(f"   - {issue}")
                
                proceed = input("Continue with download despite these issues? (y/n): ").strip().lower()
                if proceed not in ['y', 'yes']:
                    print(f"✗ Download cancelled due to security concerns")
                    continue
            
            # Download with timeout
            print("Downloading with security restrictions...")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Security: Check content size
            content = response.content
            max_size = 5 * 1024 * 1024  # 5MB limit
            if len(content) > max_size:
                print("✗ File exceeds security size limit (5MB)")
                continue
            
            # Extract filename safely
            parsed_url = urlparse(url)
            filename = os.path.basename(parsed_url.path)
            
            if not filename:
                filename = "downloaded_image.jpg"
            
            # Security: Remove any path traversal attempts from filename
            filename = os.path.basename(filename)  # Prevents ../ attacks
            
            # Check for duplicates
            is_duplicate = False
            for existing_file in os.listdir(download_dir):
                existing_path = os.path.join(download_dir, existing_file)
                if os.path.isfile(existing_path) and is_duplicate_file(existing_path, content):
                    is_duplicate = True
                    break
            
            if is_duplicate:
                print(f"⚠️  Duplicate image detected!")
                choice = input("Do you want to: (s)kip or (r)ename and save? [s/r]: ").strip().lower()
                if choice == 's':
                    print(f"✗ Skipped duplicate")
                    continue
            
            # Get secure filename
            safe_filename = get_unique_filename(download_dir, filename)
            filepath = os.path.join(download_dir, safe_filename)
            
            # Save the file
            with open(filepath, 'wb') as f:
                f.write(content)
            
            print(f"✓ Safely downloaded: {safe_filename}")
            
        except requests.exceptions.Timeout:
            print(f"✗ Security timeout: {url} took too long to respond")
        except requests.exceptions.RequestException as e:
            print(f"✗ Connection error: {e}")
        except Exception as e:
            print(f"✗ Error: {e}")
    
    print("\n" + "=" * 50)
    print("Download complete. Remember to scan files from unknown sources!")
    print("Connection strengthened. Community enriched.")

if __name__ == "__main__":
    main()