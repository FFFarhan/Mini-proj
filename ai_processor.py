import re  
import spacy  
from typing import List, Dict  
  
# Load spaCy model (install with: python -m spacy download en_core_web_sm)  
try:  
    nlp = spacy.load("en_core_web_sm")  
except OSError:  
    print("spaCy English model not found. Using fallback generation method.")  
    nlp = None  
  
def generate_flashcards_from_text(text: str) -> List[Dict[str, str]]:  
    """Generate flashcards from text using NLP techniques."""  
    if not nlp:  
        return fallback_flashcard_generation(text)  
      
    try:
        doc = nlp(text)  
        flashcards = []  
          
        # Extract sentences with important entities or concepts  
        for sent in doc.sents:  
            if len(sent.text.strip()) < 30:  # Skip very short sentences  
                continue  
                  
            # Extract named entities  
            entities = [ent for ent in sent.ents if ent.label_ in ["PERSON", "ORG", "GPE", "EVENT", "LAW"]]  
              
            # Extract key noun phrases  
            noun_chunks = [chunk for chunk in sent.noun_chunks if len(chunk.text) > 3]  
              
            # Generate questions based on entities  
            for entity in entities[:2]:  # Limit to 2 entities per sentence  
                question = f"What is {entity.text}?"  
                answer = sent.text.strip()  
                flashcards.append({"front": question, "back": answer})  
              
            # Generate questions based on definitions (sentences with "is", "are", "means")  
            if any(token.lemma_ in ["be", "mean", "define"] for token in sent):  
                # Find the subject  
                subject = None  
                for token in sent:  
                    if token.dep_ in ["nsubj", "nsubjpass"]:  
                        subject = token.text  
                        break  
                  
                if subject:  
                    question = f"What is {subject}?"  
                    answer = sent.text.strip()  
                    flashcards.append({"front": question, "back": answer})  
          
        # Limit to 10 flashcards to avoid overwhelming the user  
        return flashcards[:10] if flashcards else fallback_flashcard_generation(text)
    except Exception as e:
        print(f"Error in spaCy processing: {e}")
        return fallback_flashcard_generation(text)
  
def fallback_flashcard_generation(text: str) -> List[Dict[str, str]]:  
    """Fallback method when spaCy is not available or fails."""  
    try:
        # Clean and split text into sentences
        text = re.sub(r'\s+', ' ', text.strip())
        sentences = re.split(r'[.!?]+', text)  
        sentences = [s.strip() for s in sentences if len(s.strip()) > 20]  
          
        flashcards = []  
        
        # Look for definition patterns
        definition_patterns = [
            r'(\w+)\s+is\s+(.+)',
            r'(\w+)\s+are\s+(.+)',
            r'(\w+)\s+means\s+(.+)',
            r'(\w+)\s+refers\s+to\s+(.+)',
            r'(\w+)\s+denotes\s+(.+)'
        ]
        
        for sentence in sentences[:15]:  # Process first 15 sentences
            if len(flashcards) >= 10:  # Stop at 10 flashcards
                break
                
            # Try to find definition patterns
            for pattern in definition_patterns:
                match = re.search(pattern, sentence, re.IGNORECASE)
                if match:
                    term = match.group(1).strip()
                    definition = sentence.strip()
                    question = f"What is {term}?"
                    flashcards.append({"front": question, "back": definition})
                    break
            
            # If no definition pattern found, create a general question
            if len(flashcards) < 10 and len(sentence.split()) > 5:
                words = sentence.split()
                # Find the longest word as a key concept
                key_word = max(words, key=lambda w: len(w) if w.isalpha() else 0)
                if len(key_word) > 4:  # Only use words longer than 4 characters
                    question = f"What is the key concept related to '{key_word}'?"
                    flashcards.append({"front": question, "back": sentence})
        
        # If we still don't have enough flashcards, create simple ones
        if len(flashcards) < 5:
            for i, sentence in enumerate(sentences[:5]):
                if len(flashcards) >= 10:
                    break
                if sentence and len(sentence.split()) > 3:
                    question = f"What is the main point of this statement?"
                    flashcards.append({"front": question, "back": sentence})
        
        return flashcards[:10]  # Ensure we return at most 10 flashcards
    except Exception as e:
        print(f"Error in fallback flashcard generation: {e}")
        # Return at least one basic flashcard
        return [{"front": "What is the main topic of this document?", "back": "Please review the uploaded document for the main topic."}]