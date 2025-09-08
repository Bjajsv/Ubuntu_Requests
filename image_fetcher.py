import os
import requests
import hashlib
from urllib.parse import urlparse
from datetime import datetime

def get_image_filename(url):
    """Extract or generate a filename from the URL."""
    parsed_url = urlparse(url)
    filename = os.path.basename(parsed_url.path)
    if not filename or not os.path.splitext(filename)[1]:  # No filename or extension
        filename = f"image_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    return filename

def calculate_file_hash(file_path):
    """Calculate SHA-256 hash of a file to check for duplicates."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

def is_duplicate_image(file_path, existing_hashes):
    """Check if the image is a duplicate based on its hash."""
    if not os.path.exists(file_path):
        return False
    file_hash = calculate_file_hash(file_path)
    return file_hash in existing_hashes

def fetch_and_save_image(url, directory, existing_hashes):
    """Fetch an image from a URL and save it to the directory if not a duplicate."""
    try:
        # Send a HEAD request to check headers before downloading
        head_response = requests.head(url, allow_redirects=True, timeout=5)
        head_response.raise_for_status()

        # Check Content-Type to ensure it's an image
        content_type = head_response.headers.get("Content-Type", "").lower()
        if not content_type.startswith("image/"):
            print(f"Skipping {url}: Content-Type '{content_type}' is not an image.")
            return False

        # Check Content-Length to avoid large files (e.g., >10MB)
        content_length = head_response.headers.get("Content-Length")
        if content_length and int(content_length) > 10 * 1024 * 1024:
            print(f"Skipping {url}: File size ({content_length} bytes) exceeds 10MB limit.")
            return False

        # Download the image
        response = requests.get(url, timeout=10, stream=True)
        response.raise_for_status()

        # Ensure the Fetched_Images directory exists
        os.makedirs(directory, exist_ok=True)

        # Generate filename and full path
        filename = get_image_filename(url)
        file_path = os.path.join(directory, filename)

        # Save the image temporarily to check for duplicates
        with open(file_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        # Check for duplicates
        if is_duplicate_image(file_path, existing_hashes):
            print(f"Skipping {url}: Duplicate image detected.")
            os.remove(file_path)  # Remove the temporary file
            return False

        # Add hash to existing_hashes
        existing_hashes.add(calculate_file_hash(file_path))
        print(f"Successfully saved {url} as {file_path}")
        return True

    except requests.exceptions.HTTPError as e:
        print(f"HTTP error for {url}: {e}")
        return False
    except requests.exceptions.ConnectionError:
        print(f"Connection error for {url}: Unable to connect.")
        return False
    except requests.exceptions.Timeout:
        print(f"Timeout error for {url}: Request timed out.")
        return False
    except requests.exceptions.RequestException as e:
        print(f"Error fetching {url}: {e}")
        return False
    except IOError as e:
        print(f"Error saving file from {url}: {e}")
        return False

def main():
    """Main function to handle user input and fetch images."""
    directory = "Fetched_Images"
    existing_hashes = set()  # Store hashes of downloaded images

    print("Ubuntu Image Fetcher: Enter URLs (one per line, press Enter twice to finish):")
    urls = []
    while True:
        url = input().strip()
        if url == "":
            break
        urls.append(url)

    if not urls:
        print("No URLs provided. Exiting.")
        return

    for url in urls:
        if not url.startswith(("http://", "https://")):
            print(f"Invalid URL {url}: Must start with http:// or https://")
            continue
        fetch_and_save_image(url, directory, existing_hashes)

if __name__ == "__main__":
    main()