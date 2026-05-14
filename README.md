# SmartProductAgent

SmartProductAgent is an AI-powered shopping assistant and recommendation platform designed to help users discover products, track price changes, and receive intelligent recommendations using AI-driven workflows.

---

## Features

- AI-based product recommendations
- Product price monitoring
- Smart alert system
- Multi-agent workflow architecture
- Search and filtering support
- Interactive dashboard UI
- Real-time analytics
- API integration support

---

## Tech Stack

### Backend
- Python
- Flask / FastAPI

### Frontend
- HTML
- CSS
- JavaScript

### AI & Data
- Recommendation Engine
- Multi-Agent System
- REST APIs

---

## Project Structure

```bash
SmartProductAgent/
│
├── app.py
├── requirements.txt
├── static/
├── templates/
├── src/
├── recommendation/
├── agents/
├── utils/
└── README.md
```

---

## Setup

1. Create and activate a virtual environment (recommended).
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Gemini Notes

- Set `GEMINI_API_KEY` in your environment (the app does not read a `.env` file).
- If the variable is unset, the app still works using fallback text summaries.

## Run

```bash
python main.py
```

or

```bash
python app.py
```

---

## License

This project is licensed under the MIT License.

---

## Author

### Vishal Raghav

- GitHub: https://github.com/vishalraghav321
- LinkedIn: https://linkedin.com/in/vishal-raghav-3514301a2
