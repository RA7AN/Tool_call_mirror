"""Yahoo Finance tool for stock market data - no API key required!"""

import yfinance as yf
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import re

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class YahooFinanceTool(BaseTool):
    """Yahoo Finance tool for stock quotes, forex, and market data."""
    
    def __init__(self):
        super().__init__()
        print("[YahooFinance] ✅ Initialized (no API key required!)")
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="yahoo_finance",
            description="Get stock prices, forex rates, company info. Use: 'quote AAPL', 'forex USD/EUR', 'info MSFT', 'history TSLA'",
            category="finance",
            version="1.0.0",
            author="System",
            requires_api_key=False,
            tags=["finance", "stocks", "forex", "market", "yahoo", "free"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input format."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> Dict[str, Any]:
        """Parse the input."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        input_str = str(input_data).strip()
        input_lower = input_str.lower()
        
        # Determine action
        action = "quote"  # default
        params = input_str
        
        # Check for specific actions
        if any(word in input_lower for word in ["forex", "currency", "exchange", "convert"]):
            action = "forex"
        elif any(word in input_lower for word in ["info", "company", "about"]):
            action = "info"
        elif any(word in input_lower for word in ["history", "historical", "chart"]):
            action = "history"
        elif any(word in input_lower for word in ["news"]):
            action = "news"
        
        # Extract parameters
        if ' ' in input_str:
            words = input_str.split()
            if words[0].lower() in ["quote", "forex", "info", "history", "news"]:
                action = words[0].lower()
                params = ' '.join(words[1:])
        
        return {
            "action": action,
            "params": params
        }
    
    def run(self, input_data: Any) -> str:
        """Override run to handle LangChain's argument format."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        return super().run(input_data)
    
    def _parse_symbol(self, params: str) -> str:
        """Extract stock symbol."""
        # Clean input
        params = params.upper().strip()
        
        # Remove common words
        for word in ["STOCK", "PRICE", "QUOTE", "COMPANY", "$"]:
            params = params.replace(word, " ")
        
        # Common mappings
        symbol_map = {
            "APPLE": "AAPL",
            "MICROSOFT": "MSFT",
            "GOOGLE": "GOOGL",
            "AMAZON": "AMZN",
            "TESLA": "TSLA",
            "META": "META",
            "FACEBOOK": "META",
            "NVIDIA": "NVDA",
            "NETFLIX": "NFLX"
        }
        
        # Check for direct symbol
        words = params.split()
        for word in words:
            word = word.strip()
            if 1 <= len(word) <= 5 and word.isalpha():
                if word in symbol_map:
                    return symbol_map[word]
                return word
        
        # Check mappings
        for company, symbol in symbol_map.items():
            if company in params:
                return symbol
        
        return params.split()[0] if params.split() else "AAPL"
    
    def _parse_forex_pair(self, params: str) -> tuple:
        """Parse forex pair."""
        params = params.upper()
        
        # Handle different formats
        if "/" in params:
            parts = params.split("/")
            return parts[0].strip(), parts[1].strip() if len(parts) > 1 else "USD"
        elif " TO " in params:
            parts = params.split(" TO ")
            return parts[0].strip(), parts[1].strip() if len(parts) > 1 else "USD"
        elif "-" in params:
            parts = params.split("-")
            return parts[0].strip(), parts[1].strip() if len(parts) > 1 else "USD"
        else:
            # Try to find currency codes
            currencies = re.findall(r'\b[A-Z]{3}\b', params)
            if len(currencies) >= 2:
                return currencies[0], currencies[1]
            elif len(currencies) == 1:
                return currencies[0], "USD"
        
        return "USD", "EUR"
    
    def _execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Yahoo Finance query."""
        action = params["action"]
        query_params = params["params"]
        
        print(f"[YahooFinance] Action: {action}, Params: {query_params}")
        
        try:
            if action == "quote":
                symbol = self._parse_symbol(query_params)
                ticker = yf.Ticker(symbol)
                
                # Get current data
                info = ticker.info
                
                # Get current price from different sources
                current_price = info.get('currentPrice') or info.get('regularMarketPrice', 0)
                previous_close = info.get('previousClose') or info.get('regularMarketPreviousClose', 0)
                
                if current_price == 0:
                    # Try to get from history
                    hist = ticker.history(period="1d")
                    if not hist.empty:
                        current_price = hist['Close'].iloc[-1]
                
                return {
                    "status": "success",
                    "type": "quote",
                    "data": {
                        "symbol": symbol,
                        "name": info.get('longName', symbol),
                        "price": current_price,
                        "previous_close": previous_close,
                        "change": current_price - previous_close if previous_close else 0,
                        "change_percent": ((current_price - previous_close) / previous_close * 100) if previous_close else 0,
                        "open": info.get('open', 0),
                        "high": info.get('dayHigh', 0),
                        "low": info.get('dayLow', 0),
                        "volume": info.get('volume', 0),
                        "market_cap": info.get('marketCap', 0),
                        "pe_ratio": info.get('trailingPE', 0),
                        "52_week_high": info.get('fiftyTwoWeekHigh', 0),
                        "52_week_low": info.get('fiftyTwoWeekLow', 0)
                    }
                }
            
            elif action == "forex":
                from_curr, to_curr = self._parse_forex_pair(query_params)
                
                # Yahoo Finance forex format
                if from_curr == to_curr:
                    return {
                        "status": "success",
                        "type": "forex",
                        "data": {
                            "from": from_curr,
                            "to": to_curr,
                            "rate": 1.0,
                            "timestamp": datetime.now().isoformat()
                        }
                    }
                
                forex_symbol = f"{from_curr}{to_curr}=X"
                ticker = yf.Ticker(forex_symbol)
                
                # Get current data
                hist = ticker.history(period="1d")
                if not hist.empty:
                    rate = hist['Close'].iloc[-1]
                else:
                    # Try info
                    info = ticker.info
                    rate = info.get('regularMarketPrice', 0)
                
                return {
                    "status": "success",
                    "type": "forex",
                    "data": {
                        "from": from_curr,
                        "to": to_curr,
                        "rate": rate,
                        "timestamp": datetime.now().isoformat()
                    }
                }
            
            elif action == "history":
                symbol = self._parse_symbol(query_params)
                ticker = yf.Ticker(symbol)
                
                # Get last 5 days
                hist = ticker.history(period="5d")
                
                if hist.empty:
                    return {"status": "error", "message": f"No history data for {symbol}"}
                
                history_data = []
                for date, row in hist.iterrows():
                    history_data.append({
                        "date": date.strftime("%Y-%m-%d"),
                        "open": row['Open'],
                        "high": row['High'],
                        "low": row['Low'],
                        "close": row['Close'],
                        "volume": int(row['Volume'])
                    })
                
                return {
                    "status": "success",
                    "type": "history",
                    "data": {
                        "symbol": symbol,
                        "history": history_data
                    }
                }
            
            elif action == "info":
                symbol = self._parse_symbol(query_params)
                ticker = yf.Ticker(symbol)
                info = ticker.info
                
                return {
                    "status": "success",
                    "type": "info",
                    "data": {
                        "symbol": symbol,
                        "name": info.get('longName', symbol),
                        "sector": info.get('sector', 'N/A'),
                        "industry": info.get('industry', 'N/A'),
                        "employees": info.get('fullTimeEmployees', 0),
                        "description": info.get('longBusinessSummary', '')[:300] + "...",
                        "website": info.get('website', ''),
                        "country": info.get('country', ''),
                        "currency": info.get('currency', 'USD')
                    }
                }
            
            elif action == "news":
                symbol = self._parse_symbol(query_params)
                ticker = yf.Ticker(symbol)
                
                news = ticker.news
                news_items = []
                
                for item in news[:5]:  # Get top 5
                    news_items.append({
                        "title": item.get('title', ''),
                        "publisher": item.get('publisher', ''),
                        "link": item.get('link', ''),
                        "timestamp": datetime.fromtimestamp(item.get('providerPublishTime', 0)).strftime("%Y-%m-%d %H:%M")
                    })
                
                return {
                    "status": "success",
                    "type": "news",
                    "data": {
                        "symbol": symbol,
                        "news": news_items
                    }
                }
            
            else:
                # Default to quote
                return self._execute({"action": "quote", "params": query_params})
                
        except Exception as e:
            return {
                "status": "error",
                "message": f"Error: {str(e)}"
            }
    
    def postprocess(self, result: Dict[str, Any]) -> str:
        """Format the result for display."""
        if result["status"] == "error":
            return f"❌ {result['message']}"
        
        output = []
        data = result["data"]
        
        if result["type"] == "quote":
            output.append(f"## 📈 {data['symbol']} - {data['name']}\n")
            
            if data['price'] > 0:
                change_emoji = "🟢" if data['change'] >= 0 else "🔴"
                output.append(f"# ${data['price']:.2f} {change_emoji}")
                output.append(f"**Change:** ${data['change']:.2f} ({data['change_percent']:.2f}%)\n")
                
                output.append("### Daily Stats")
                output.append(f"**Open:** ${data['open']:.2f} | **High:** ${data['high']:.2f} | **Low:** ${data['low']:.2f}")
                output.append(f"**Volume:** {data['volume']:,}")
                
                if data['market_cap'] > 0:
                    output.append(f"\n### Company Metrics")
                    output.append(f"**Market Cap:** ${data['market_cap']:,.0f}")
                    if data['pe_ratio'] > 0:
                        output.append(f"**P/E Ratio:** {data['pe_ratio']:.2f}")
                    output.append(f"**52 Week Range:** ${data['52_week_low']:.2f} - ${data['52_week_high']:.2f}")
            else:
                output.append("No current price data available")
        
        elif result["type"] == "forex":
            output.append(f"## 💱 Currency Exchange\n")
            output.append(f"### {data['from']} → {data['to']}")
            output.append(f"# 1 {data['from']} = {data['rate']:.4f} {data['to']}")
            output.append(f"\n*Updated: {data['timestamp']}*")
        
        elif result["type"] == "history":
            output.append(f"## 📊 {data['symbol']} - 5 Day History\n")
            
            for day in data['history']:
                change = day['close'] - day['open']
                change_emoji = "🟢" if change >= 0 else "🔴"
                
                output.append(f"### {day['date']} {change_emoji}")
                output.append(f"Open: ${day['open']:.2f} | High: ${day['high']:.2f} | Low: ${day['low']:.2f} | Close: ${day['close']:.2f}")
                output.append(f"Volume: {day['volume']:,}\n")
        
        elif result["type"] == "info":
            output.append(f"## 🏢 {data['name']} ({data['symbol']})\n")
            output.append(f"**Sector:** {data['sector']}")
            output.append(f"**Industry:** {data['industry']}")
            output.append(f"**Country:** {data['country']}")
            output.append(f"**Currency:** {data['currency']}")
            if data['employees'] > 0:
                output.append(f"**Employees:** {data['employees']:,}")
            if data['website']:
                output.append(f"**Website:** {data['website']}")
            output.append(f"\n**About:** {data['description']}")
        
        elif result["type"] == "news":
            output.append(f"## 📰 Latest News - {data['symbol']}\n")
            
            for item in data['news']:
                output.append(f"### {item['title']}")
                output.append(f"*{item['publisher']} - {item['timestamp']}*")
                output.append(f"[Read more]({item['link']})\n")
        
        output.append("\n---")
        output.append("*📊 Data from Yahoo Finance*")
        
        return "\n".join(output)