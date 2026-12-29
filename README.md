# ATLAS Ad Identifier

An AI-powered image analysis web application that detects advertisements, identifies brands and companies, and researches the detected content.

## Live Demo

[ATLAS Ad Identifier](https://atlas-ad-identifier.onrender.com/)

## Related Projects

Original ATLAS repository:

[Project-ATLAS](https://github.com/reallilianmd/project-ATLAS)

## Version History

v0.0.1  Initial prototype
v0.0.2  Minor improvements
v0.0.3  Bug fixes
v0.1.0  First significant development milestone

## Overview

ATLAS Ad Identifier allows users to upload an image and analyze its contents using artificial intelligence.

The application detects potential advertisements, identifies their associated brands or titles, highlights detected areas with bounding boxes, and retrieves additional information through web research.

## Features

- Image upload and analysis.
- AI-powered advertisement detection.
- Bounding box visualization.
- Brand and company identification.
- Automated web research.
- Company information and source links.
- Interactive image analysis interface.

## Website Appearance

<div align="center">
  <img src="assets/a1.png" height="250">
  <img src="assets/a2.png" height="250">
  <img src="assets/a3.png" height="250">
</div>

## Technologies

| Technology | Purpose |
|---|---|
| Python | Backend |
| FastAPI | API and web server |
| Google Gemini | AI image analysis |
| Tavily | Web research |
| OpenCV | Image processing and bounding boxes |
| Pillow | Image handling |
| HTML | Frontend structure |
| CSS | Frontend styling |
| JavaScript | Frontend functionality |

## Project Structure

```text
ad_identifier/
│
├── app.py
├── index.html
├── start.bat
├── requirements.txt
├── .env
│
└── static/
    └── mainStyle.css
```

## Installation

### Requirements

- Python 3.12 or newer.
- Gemini API key.
- Tavily API key.

### 1. Clone the repository

```bash
git clone [REPOSITORY_URL]
cd ad_identifier
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Install dependencies

```bash
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project directory:

```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
```

### 5. Start the application

On Windows, double-click:

```text
start.bat
```

Alternatively:

```bash
python -m uvicorn app:app --reload
```

Open the application at:

```text
http://127.0.0.1:8000/
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Serves the website |
| POST | `/detect` | Analyzes an uploaded image |
| POST | `/research` | Researches detected companies or brands |

## Configuration

API credentials are loaded through environment variables. The backend requires valid Gemini and Tavily API credentials for the corresponding functionality.
