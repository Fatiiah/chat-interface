# LCEL Question Decomposition Pipeline

A Python-based AI question-answering pipeline built with **LangChain Expression Language (LCEL)** and Google's Gemini model.

## Features

- **Question Decomposition:** Breaks complex questions into up to three smaller sub-questions.
- **Text Parsing:** Uses Python regex to extract numbered sub-questions.
- **Answer Generation:** Generates concise answers with supporting steps.
- **Batch Processing:** Uses LangChain's `.batch()` method to process multiple sub-questions efficiently.
- **Answer Synthesis:** Combines individual answers into a concise three-line final response.

## Technologies

- Python
- LangChain
- LCEL
- Google Gemini
- python-dotenv

## Installation

Install dependencies:

```bash
pip install -r requirements.txt
```

Add your Gemini API key to a `.env` file:

```env
GOOGLE_API_KEY=your_api_key
```

## Usage

Run the application:

```bash
python main.py
```

The pipeline uses LCEL pipes (`|`) to connect prompts, the Gemini model, parsing functions, batch processing, and the final combiner. Batch processing improves efficiency by allowing independent sub-question answers to be generated concurrently.

## Testing

Two different questions are used to test decomposition, answer generation, and final synthesis.