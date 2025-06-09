# AgentSmith

A powerful AI assistant application with support for multiple LLM providers (OpenAI, Anthropic, Google) and integrated tools.

## 🚀 Features

- 🤖 Multiple LLM support (GPT-4, Claude, Gemini)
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

2. **Clone the repository:**

   ```bash
   git clone https://github.com/yourusername/ai-assistant-hub.git
   cd ai-assistant-hub
   ```

3. **Create a virtual environment and install dependencies:**

   ```bash
   uv venv
   uv pip sync requirements.txt
   ```

4. **Activate the virtual environment:**

   ```bash
   # On Windows
   .venv\Scripts\activate

   # On macOS/Linux
   source .venv/bin/activate
   ```

### Alternatively, using pip

```bash
pip install -r requirements.txt
```

---

## ⚙️ Configuration

Create a `.env` file in the project root:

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
GEMINI_MODEL=gemini-2.0-flash

# OpenAI
OPENAI_API_KEY=your_openai_key
OPENAI_MODEL=gpt-4o

# Claude
CLAUDE_API_KEY=your_claude_key
CLAUDE_MODEL=claude-3-sonnet-20240229
```
---

## 🧪 Usage

Run the application:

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