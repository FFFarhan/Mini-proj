# AI Study Buddy Setup Guide

## Prerequisites
- Python 3.8 or higher
- PostgreSQL database
- Gemini API key (optional, for enhanced features)

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Install spaCy English model (optional, for better flashcard generation):
```bash
python -m spacy download en_core_web_sm
```

3. Create a `.env` file in the project root with the following variables:
```
DATABASE_URL=postgresql://user:password@localhost/talktoyournotes
SECRET_KEY=your-secret-key-here-change-this-in-production
GEMINI_API_KEY=your-gemini-api-key-here
```

## Database Setup

1. Create a PostgreSQL database named `talktoyournotes`
2. Update the `DATABASE_URL` in your `.env` file with your database credentials
3. The application will automatically create tables on first run

## Running the Application

```bash
python run.py
```

The application will be available at `http://localhost:8000`

## Features Fixed

### Flashcard Generation
- Improved error handling for Gemini API failures
- Better fallback to local NLP when API is unavailable
- More robust text processing and flashcard creation
- Fixed issues with file upload and content extraction

### Chat Functionality
- Added proper authentication to chat requests
- Improved error handling and user feedback
- Better handling of missing API keys
- Added loading indicators and error messages

## Troubleshooting

### Flashcard Creation Errors
- Ensure your `.env` file has the correct `GEMINI_API_KEY`
- If Gemini API fails, the system will fall back to local NLP
- Check that uploaded files contain extractable text

### Chat Not Working
- Make sure you're logged in (the chat requires authentication)
- Check that the `GEMINI_API_KEY` is set in your `.env` file
- Verify that you have uploaded some documents for context

### Database Issues
- Ensure PostgreSQL is running and accessible
- Check that the `DATABASE_URL` in your `.env` file is correct
- The application will create tables automatically on first run 