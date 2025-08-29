# Test Mode Instructions

## 🚀 **Quick Start (No Database Required)**

Your AI Study Buddy is now configured to work without a database! This means you can test all the features immediately.

### **How to Test:**

1. **Start the application:**
   ```bash
   python run.py
   ```

2. **Open your browser and go to:**
   ```
   http://localhost:8000
   ```

3. **Test the features:**
   - **Chat**: Go to `/chat` - Ask questions about studying and learning
   - **Upload Documents**: Go to `/upload` - Upload text files or PDFs to generate flashcards
   - **View Flashcards**: After uploading, you'll be redirected to `/test-flashcards` to see the generated cards

### **What Works in Test Mode:**

✅ **Flashcard Generation** - Upload documents and generate flashcards  
✅ **Chat with AI** - Ask questions and get AI responses  
✅ **File Processing** - Extract text from PDFs and text files  
✅ **Gemini API Integration** - Uses Google's Gemini AI for enhanced features  

### **What's Different in Test Mode:**

❌ **No User Accounts** - Authentication is bypassed  
❌ **No Data Persistence** - Flashcards aren't saved to database  
❌ **No Study Sets** - Can't organize flashcards into sets  

### **To Switch Back to Full Database Mode Later:**

1. **Fix your database issues** (see SETUP.md)
2. **Change this line in `main.py`:**
   ```python
   SKIP_DATABASE = False  # Change from True to False
   ```
3. **Restart the application**

### **Environment Variables Needed:**

Create a `.env` file with:
```
GEMINI_API_KEY=your-gemini-api-key-here
```

**Note:** The `GEMINI_API_KEY` is optional but recommended for better flashcard generation and chat responses.

### **Troubleshooting:**

- **If chat doesn't work**: Check that your `GEMINI_API_KEY` is set correctly
- **If flashcard generation fails**: The system will fall back to local NLP processing
- **If upload fails**: Make sure your file is under 10MB and contains extractable text

### **Next Steps:**

Once you're happy with the features, you can:
1. Set up PostgreSQL database
2. Change `SKIP_DATABASE = False` in main.py
3. Run `python reset_db.py` to set up the database
4. Enjoy full functionality with user accounts and data persistence!

---

**Enjoy testing your AI Study Buddy! 🎉** 