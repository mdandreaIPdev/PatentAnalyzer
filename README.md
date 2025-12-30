# Patent Analyzer

A Streamlit-based desktop application for analyzing patent documents against technical questions using AI-powered semantic matching and Themis database integration.

## Features

- **📤 File Upload**: Upload questions CSV and multiple patent CSV files or Themis database files
- **⚙️ Configuration**: Customize similarity thresholds, assignee filtering, and matching parameters
- **▶️ Analysis Pipeline**: Automated chunking, embedding, matching, and AI explanation generation
- **💬 AI Chatbot**: GPT-powered chatbot for querying patent data with specialized tools
- **📊 Results Dashboard**: Interactive visualization of matched patents with explanations
- **💾 Project Management**: Save and load complete analysis sessions as `.patentproj` files
- **🎯 Assignee Filtering**: Intelligent company name extraction and filtering from questions
- **🗄️ Themis Integration**: Direct support for Themis landscape analysis databases

## Quick Start

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/mdandreaIPdev/PatentAnalyzer.git
cd PatentAnalyzer
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up your OpenAI API key:**

Create a `.env` file in the project root:
```
OPENAI_API_KEY=your-api-key-here
```

### Running the Application

```bash
streamlit run app/main.py
```

The application will open in your default web browser at `http://localhost:8501`

## Documentation

- **[Quick Start Guide](QUICK_START.md)** - Get started with Themis integration
- **[User Guide](USER_GUIDE.md)** - Complete user documentation
- **[Technical Specification](TECHNICAL_SPECIFICATION.md)** - Architecture and implementation details
- **[Build & Distribute](BUILD_AND_DISTRIBUTE.md)** - Creating portable distributions

## Requirements

- Python 3.11+
- OpenAI API key
- See `requirements.txt` for Python dependencies

## Project Structure

```
PatentAnalyzer/
├── app/
│   ├── main.py                    # Application entry point
│   ├── themis_db.py              # Themis database interface
│   ├── themis_chatbot.py         # AI chatbot with tools
│   ├── themis_embedder.py        # Patent embedding pipeline
│   ├── pages/                    # Streamlit pages
│   └── ...
├── sql/                          # Database optimization scripts
├── tests/                        # Unit and integration tests
└── requirements.txt              # Python dependencies
```

## Key Features

✅ Themis database upload and optimization  
✅ Patent embedding and semantic search  
✅ AI chatbot with specialized tools  
✅ Conversation history and management  
✅ Project save/load with chat history  
✅ Dual-mode support (CSV + Themis)  

## License

[Add your license here]

## Contributing

[Add contribution guidelines here]

