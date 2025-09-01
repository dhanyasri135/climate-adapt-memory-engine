# 🌿 Climate Adaptation Memory Engine

A Retrieval-Augmented Generation (RAG) system for querying and analyzing climate adaptation strategies from 45 major global cities.

## 🚀 Features

- **Comprehensive Database**: 13,836+ text chunks from 45 climate adaptation plans
- **Smart Search**: Semantic similarity search with metadata filtering
- **Interactive Interface**: Streamlit web app with intuitive filters
- **Protected System**: Automatic prevention of data re-ingestion
- **RESTful API**: Programmatic access for integration

## 📊 Data Coverage

Climate adaptation plans from major global cities including:
- **Americas**: New York, Los Angeles, Chicago, Mexico City, São Paulo, Buenos Aires, Rio de Janeiro
- **Europe**: London, Paris, Amsterdam, Istanbul, Moscow
- **Asia**: Delhi, Mumbai, Bangkok, Jakarta, Manila, Shanghai, Beijing, Tokyo
- **Africa**: Lagos, Cairo, Johannesburg, Kinshasa
- **Australia**: Sydney

## 🛠️ Setup

### Prerequisites
- Python 3.9+
- OpenAI API key

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd climate-adapt-memory-engine
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # Mac/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   # Create .env file
   echo "OPENAI_API_KEY=your_api_key_here" > .env
   ```

5. **Add climate documents**
   - Place PDF documents in the `data/` folder
   - Run ingestion: `python ingest.py`

## 🚀 Usage

### Web Interface
```bash
streamlit run app.py
```
- Opens at `http://localhost:8501`
- Interactive query interface with filters
- Filter by city, hazard type, infrastructure, financing, stakeholders

### API Access
```bash
python api.py
```
- RESTful endpoints for programmatic access
- JSON responses with context and citations

### Example Queries
- *"How do cities adapt to sea level rise?"*
- *"What financing mechanisms support green infrastructure?"*
- *"Which stakeholders are involved in urban heat reduction?"*

## 📁 Project Structure

```
climate-adapt-memory-engine/
├── app.py              # Streamlit web interface
├── ingest.py           # Data processing and ingestion
├── api.py              # RESTful API endpoints
├── exporter_utils.py   # Data export utilities
├── requirements.txt    # Python dependencies
├── .env               # Environment variables (create this)
├── data/              # Source PDF documents
├── vectorstore/       # ChromaDB database (auto-generated)
└── .ingestion_complete # Ingestion lock file
```

## 🔧 Advanced Usage

### Force Re-ingestion
```bash
python ingest.py --force-override
```
⚠️ **Warning**: This rebuilds the entire database and consumes API credits

### Check System Status
```bash
python ingest.py
```
Shows current database status and prevents unnecessary re-ingestion

## 🛡️ Data Protection

The system includes automatic protection against accidental re-ingestion:
- **Lock File**: `.ingestion_complete` prevents duplicate processing
- **Smart Detection**: Automatic database size validation
- **Resource Protection**: Saves OpenAI API costs
- **Override Available**: Force rebuild only when necessary

## 📋 Requirements

See `requirements.txt` for full dependency list. Key packages:
- `streamlit` - Web interface
- `langchain` - RAG framework
- `chromadb` - Vector database
- `openai` - Embeddings and chat
- `pypdf` - PDF processing

## 🌍 Environmental Impact

This tool helps analyze and compare climate adaptation strategies across global cities, supporting:
- Climate resilience planning
- Policy research and comparison
- Best practice identification
- Adaptation strategy development

## 📄 License

This project is for research and educational purposes. Climate adaptation documents remain property of their respective cities and organizations.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add your improvements
4. Submit a pull request

## 🆘 Troubleshooting

### Common Issues

**"No documents found"**
- Ensure PDFs are in the `data/` folder
- Run `python ingest.py` to process documents

**"Missing OPENAI_API_KEY"**
- Create `.env` file with your OpenAI API key
- Format: `OPENAI_API_KEY=sk-...`

**"Collection not found"**
- Delete `vectorstore/` folder
- Re-run `python ingest.py`

---

Built with 🌍 for climate adaptation research and policy development.
