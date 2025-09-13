# AgentSmith

A powerful AI assistant application with support for multiple LLM providers (OpenAI, Anthropic, Google) and integrated tools.

## 🚀 Features

- 🤖 Multiple LLM support (GPT-4, GPT-5, Claude, Gemini, Llama, Qwen)
- 🛠️ Integrated tools with easy plugin system
- 💾 Persistent chat history with SQLite
- 🎨 Modern, responsive UI
- 📊 Chat session management
- 💬 Real-time streaming responses
- 🔧 Easy tool addition system

---

## 📦 Installation

### Using UV (Recommended)

1. **Install UV:**

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```
      You will have to restart your terminal if this your first time installing uv.

2. **Clone the repository:**

   ```bash
   git clone https://github.com/deccanAI/tool-call-interface
   cd tool-call-interface
   ```

3. **Create a virtual environment and install dependencies:**

   ```bash
   uv sync
   ```

### Alternatively, using pip

1. Create a virtual enviroonment [Optional]

   ```bash
   python -m venv .venv
   ```
      You only need to do this if you did not run the uv sync command above.

2. **Activate the virtual environment:**

   ```bash
   # On Windows
   .venv\Scripts\activate

   # On macOS/Linux or in bash on Windows
   source .venv/bin/activate
   ```
2. Install the dependencies

   ```bash
   pip install -r requirements.txt
   ```

---



## ⚙️ Configuration

Create a `.env` file in the project root:

```env
# Amadeus Travel API
AMADEUS_CLIENT_ID=your_amadeus_client_id
AMADEUS_CLIENT_SECRET=your_amadeus_client_secret
AMADEUS_HOSTNAME=test

# Google APIs (one key for all Google services)
GOOGLE_PLACES_API_KEY=your_google_api_key

# Gmail SMTP
EMAIL_API_KEY=your_gmail_app_password
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_PROVIDER=gmail

# SerpApi (for Google Trends)
SERPAPI_API_KEY=your_serpapi_key

# Alpha Vantage (Financial Data)
ALPHAVANTAGE_API_KEY=your_alpha_vantage_key

# OpenWeatherMap
OPENWEATHER_API_KEY=your_openweather_key

# Gemini
GEMINI_API_KEY=your_gemini_key

# OpenAI
OPENAI_API_KEY=your_openai_key

# Claude
CLAUDE_API_KEY=your_claude_key

# Together AI
TOGETHER_API_KEY=your_together_ai_key

# TMDB (The Movie Database)
TMDB_API_KEY=your_tmdb_api_key
```

---

## 🧪 Usage

Run the application:

**Using uv (recommended):**

   ```bash
   uv run streamlit run app.py
   ```

**Or use the following command after you have manually activated the virtual env:**

```bash
streamlit run app.py
```

The application will open in your default browser at http://localhost:8501

---

## ➕ Adding New Tools

Adding new tools is simple:

1. Copy the template:

   ```bash
   cp src/tools/tool_template.py.template src/tools/your_tool.py
   ```

2. Implement your tool logic.
3. Use the `@register_tool` decorator.

✅ Your tool will be automatically discovered!

➡️ See `src/tools/README.md` for detailed instructions.

---

## 📁 Project Structure

```
src/
├── core/          # Core agent and LLM logic
├── tools/         # Tool implementations (easily extensible)
├── ui/            # UI components and styling
├── data/          # Database and chat management
└── utils/         # Utility functions
```

---

## 🛠️ Development

### Code Formatting

```bash
uv run black src/
uv run ruff check src/ --fix
```

### Type Checking

```bash
uv run mypy src/
```

### Testing

```bash
uv run pytest
```

---

## 📄 License

MIT License

---

## ✅ Highlights

- **Easy tool integration** — Just drop a new file in `src/tools/` with `@register_tool`
- **All original functionality** preserved
- **All original styling** maintained
- **Clean modular architecture** for maintainability
- **Auto-discovery system** for tools
- **Professional organization** following Python best practices 