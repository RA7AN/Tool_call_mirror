# Complete API Key Setup Guide for All Tools

Fu

## Table of Contents
1. [Amadeus Travel API](#1-amadeus-travel-api)
2. [Google APIs (Places, Maps, etc.)](#2-google-apis)
3. [Gmail SMTP (Email Sending)](#3-gmail-smtp)
4. [SerpApi (Google Trends)](#4-serpapi)
5. [Alpha Vantage (Financial Data)](#5-alpha-vantage)
6. [OpenWeatherMap](#6-openweathermap)
7. [TMDB (The Movie Database)](#7-tmdb)
8. [Together AI](#8-together-ai)
9. [No API Key Required Tools](#9-no-api-key-required)

---

## 1. Amadeus Travel API

### Getting Your API Key:
1. **Visit**: https://developers.amadeus.com/
2. **Click** "Register" in the top right
3. **Fill out** the registration form:
   - Email address
   - Password
   - First/Last name
   - Country
4. **Verify** your email
5. **Login** to your account
6. **Navigate to** "My Apps" → "Create New App"
7. **Create an app**:
   - App name: "AI Assistant" (or any name)
   - App type: Select your use case
8. **Copy your credentials**:
   ```env
   AMADEUS_CLIENT_ID=your_client_id_here
   AMADEUS_CLIENT_SECRET=your_client_secret_here
   AMADEUS_HOSTNAME=test  # Use "test" for free tier
   ```

### Free Tier Limits:
- **Test Environment**: Unlimited calls (limited data)
- **Production**: 2,000 free API calls/month

---

## 2. Google APIs (Places, Maps, Directions, etc.)

### Getting Your API Key:
1. **Visit**: https://console.cloud.google.com/
2. **Create a Google Cloud account** (if needed)
3. **Create a new project**:
   - Click project dropdown → "New Project"
   - Name: "AI Assistant Hub"
   - Click "Create"
4. **Enable billing** (required but you get $200 free credit/month):
   - Go to Billing → Link a billing account
   - Add credit card (won't be charged under free tier)

### Enable Required APIs:
5. **Go to**: https://console.cloud.google.com/apis/library
6. **Search and enable each**:
   - Places API
   - Maps JavaScript API
   - Geocoding API
   - Distance Matrix API
   - Directions API

### Create API Key:
7. **Go to**: https://console.cloud.google.com/apis/credentials
8. **Click** "+ CREATE CREDENTIALS" → "API key"
9. **Copy** the API key
10. **Restrict the key** (recommended):
    - Click on your API key
    - Under "API restrictions" → "Restrict key"
    - Select only the APIs you enabled
    - Click "Save"

```env
GOOGLE_PLACES_API_KEY=your_google_api_key
```

### Free Tier Limits:
- **$200 free credit** per month
- Places Nearby: ~6,250 requests
- Geocoding: ~40,000 requests
- Distance Matrix: ~40,000 elements

---

## 3. Gmail SMTP (Email Sending)

### Setting Up App Password:
1. **Go to**: https://myaccount.google.com/
2. **Click** "Security" in left sidebar
3. **Enable 2-Step Verification**:
   - Under "How you sign in to Google"
   - Follow the setup process
4. **Create App Password**:
   - Go back to Security
   - Click "2-Step Verification"
   - Scroll to bottom → "App passwords"
   - App: Select "Mail"
   - Device: Select "Other" → name it "AI Assistant"
   - Click "Generate"
5. **Copy** the 16-character password

```env
EMAIL_API_KEY=your_16_char_app_password
EMAIL_ADDRESS=your_gmail@gmail.com
EMAIL_PROVIDER=gmail
```

### Limits:
- **500 emails/day** for regular Gmail
- **2000 emails/day** for Google Workspace

---

## 4. SerpApi (Google Trends)

### Getting Your API Key:
1. **Visit**: https://serpapi.com/users/sign_up
2. **Sign up** with email
3. **Verify** your email
4. **Login** and go to: https://serpapi.com/manage-api-key
5. **Copy** your API key

```env
SERPAPI_API_KEY=your_serpapi_key
```

### Free Tier Limits:
- **100 searches/month** free
- Resets monthly

---

## 5. Alpha Vantage (Financial Data)

### Getting Your API Key:
1. **Visit**: https://www.alphavantage.co/support/#api-key
2. **Enter** your email address
3. **Click** "GET FREE API KEY"
4. **Copy** the API key (shown immediately)

```env
ALPHAVANTAGE_API_KEY=your_alpha_vantage_key
```

### Free Tier Limits:
- **25 API requests/day** (very limited!)
- **5 requests/minute**
- Resets daily at midnight Eastern Time

---

## 6. OpenWeatherMap

### Getting Your API Key:
1. **Visit**: https://openweathermap.org/
2. **Click** "Sign In" → "Create an Account"
3. **Fill** registration form
4. **Verify** email
5. **Login** and go to: https://home.openweathermap.org/api_keys
6. **Copy** the default API key or create new one

```env
OPENWEATHER_API_KEY=your_openweather_key
```

### Free Tier Limits:
- **1,000 API calls/day**
- **60 calls/minute**

---

## 7. TMDB (The Movie Database)

### Getting Your API Key:
1. **Visit**: https://www.themoviedb.org/
2. **Create an account** or sign in
3. **Go to** your profile settings
4. **Navigate to** the API section
5. **Click** "Request an API key"
6. **Fill out** the application form:
   - Select "Developer" as the type
   - Provide your website (can be localhost)
   - Accept the terms
7. **Copy** your API key (v3 auth)

```env
TMDB_API_KEY=your_tmdb_api_key_here
```

### Free Tier Limits:
- **Unlimited requests**
- **Rate limit**: 40 requests per 10 seconds
- **No credit card required**

---

## 8. Together AI

### Getting Your API Key:
1. **Visit**: https://www.together.ai/
2. **Sign up** for an account
3. **Navigate to** your dashboard
4. **Go to** API Keys section
5. **Click** "Create New API Key"
6. **Copy** your API key

```env
TOGETHER_API_KEY=your_together_ai_key_here
```

### Free Tier Limits:
- **Free credits** for new users
- **Pay-as-you-go** pricing after free credits
- **Multiple models** available

---

## 9. No API Key Required Tools

These tools work without any API key:

### ✅ **PubMed**
- **URL**: https://pubmed.ncbi.nlm.nih.gov/
- **Setup**: None required
- **Usage**: Direct queries to medical database

### ✅ **YouTube Search**
- **Setup**: None required
- **Note**: Uses web scraping, no official API

### ✅ **Yahoo Finance**
- **Library**: `yfinance`
- **Setup**: None required
- **Usage**: Real-time stock data

### ✅ **ArXiv**
- **URL**: https://arxiv.org/
- **Setup**: None required
- **Usage**: Scientific paper search

### ✅ **Wikipedia**
- **Setup**: None required
- **Usage**: General knowledge queries

---

## Complete `.env` File Template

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
GEMINI_MODEL=gemini-2.0-flash

# OpenAI
OPENAI_API_KEY=your_openai_key
OPENAI_MODEL=gpt-4o

# Claude
CLAUDE_API_KEY=your_claude_key
CLAUDE_MODEL=claude-3-sonnet-20240229

# TMDB
TMDB_API_KEY=your_tmdb_api_key

# Together AI
TOGETHER_API_KEY=your_together_ai_key
```

---

## Quick Setup Priority

For a functional B2C agent, prioritize these:

### 🟢 **Essential (Get First)**
1. **Google APIs** - Most versatile
2. **OpenAI/Claude/Gemini** - Your LLM

### 🟡 **Recommended**
3. **Amadeus** - Travel features
4. **Gmail** - Email notifications

### 🟠 **Optional**
5. **SerpApi** - Trends data
6. **Alpha Vantage** - Financial data (or use Yahoo Finance instead)
7. **OpenWeatherMap** - Weather data

### ✅ **Free Tools (No Setup)**
- PubMed
- YouTube Search
- Yahoo Finance
- ArXiv
- Wikipedia

---

## Tips:
1. **Start with free tools** first to test functionality
2. **Use test environments** where available (like Amadeus)
3. **Monitor usage** to stay within free tiers
4. **Set up billing alerts** on Google Cloud
5. **Rotate API keys** periodically for security
