# scribd-dl-tool

Download Scribd documents as PDF from the command line.

## How it works

1. Uses headless Chrome (via Selenium) to fully render the Scribd page
2. Extracts page image URLs from the rendered DOM
3. Downloads high-resolution page images directly
4. Falls back to element screenshots for pages that block direct image access
5. Combines all pages into a single PDF

## Installation

```bash
pip install .
```

Or install directly from source:

```bash
pip install git+https://github.com/guiyilin/scribd-dl-tool.git
```

### Prerequisites

- Python >= 3.9
- Google Chrome browser installed on your system

Chrome WebDriver is managed automatically via `webdriver-manager`.

**macOS note**: If you encounter library loading errors related to WeasyPrint/cairo, this tool does NOT depend on them — it uses `img2pdf` which has no system library dependencies.

## Usage

```bash
scribd-dl "https://www.scribd.com/document/XXXXXX/Title"
```

### Options

```
scribd-dl [-h] [-o OUTPUT] [-w WAIT] url

positional arguments:
  url                   Scribd document URL

options:
  -h, --help            show this help message and exit
  -o, --output OUTPUT   Output directory (default: current directory)
  -w, --wait WAIT       Seconds to wait for page load (default: 8)
```

### Examples

```bash
# Download to current directory
scribd-dl "https://www.scribd.com/document/123456789/Document-Title"

# Download to specific folder
scribd-dl -o ~/Downloads "https://www.scribd.com/document/123456789/Document-Title"

# Slow connection? Increase wait time
scribd-dl -w 15 "https://www.scribd.com/document/123456789/Document-Title"
```

## Limitations

- Only supports Scribd **documents** (not books or audiobooks)
- Pages behind Scribd's premium paywall will be captured via screenshot (lower quality than direct image download)
- Requires a working Chrome installation

## License

MIT
