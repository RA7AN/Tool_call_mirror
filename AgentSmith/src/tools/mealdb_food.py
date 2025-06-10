"""TheMealDB food and recipe tool - completely free, no API key needed."""

import requests
from typing import Any, Dict, List, Optional, Union
from urllib.parse import quote

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class MealDBTool(BaseTool):
    """Food and recipe tool using TheMealDB free API."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.themealdb.com/api/json/v1/1"
        self._initialized = True
        print("[MealDB] ✅ Initialized (no API key needed!)")
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="mealdb_food",
            description="Search for recipes. Just provide what you're looking for, like 'chicken recipes' or 'pasta'. The tool will automatically determine the best search method.",
            category="food",
            version="1.0.0",
            author="System",
            requires_api_key=False,
            tags=["food", "recipes", "cooking", "meals", "ingredients", "free"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input format."""
        # Handle various input formats from LangChain
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                return True
            if "input" in input_data:
                return True
            # Check if it has any string values
            for value in input_data.values():
                if isinstance(value, str):
                    return True
        elif isinstance(input_data, (list, tuple)):
            # Handle multiple arguments passed as list/tuple
            return len(input_data) > 0
        elif isinstance(input_data, str):
            return len(input_data.strip()) > 0
        return False
    
    def preprocess(self, input_data: Any) -> Dict[str, Any]:
        """Parse the input with better handling of multiple arguments."""
        query = ""
        action = "search"
        
        # Handle different input formats
        if isinstance(input_data, dict):
            # Extract from dict format
            if "__arg1" in input_data:
                query = str(input_data["__arg1"])
            elif "input" in input_data:
                query = str(input_data["input"])
            else:
                # Join all string values
                values = [str(v) for v in input_data.values() if v]
                query = " ".join(values)
        
        elif isinstance(input_data, (list, tuple)):
            # Handle multiple arguments
            # If we get ['beef', 'ingredient'], combine them intelligently
            if len(input_data) > 0:
                # Check if one of the arguments is an action keyword
                action_keywords = ["ingredient", "category", "random", "search"]
                found_action = None
                query_parts = []
                
                for arg in input_data:
                    arg_str = str(arg).lower()
                    if arg_str in action_keywords:
                        found_action = arg_str
                    else:
                        query_parts.append(str(arg))
                
                query = " ".join(query_parts)
                if found_action:
                    action = found_action
                elif any(word in query.lower() for word in ["with", "using"]):
                    action = "ingredient"
        
        elif isinstance(input_data, str):
            query = input_data.strip()
        else:
            query = str(input_data)
        
        # Now parse the query string for action hints
        query_lower = query.lower()
        
        # Auto-detect action from query
        if not action or action == "search":
            if any(word in query_lower for word in ["random", "surprise", "any"]):
                action = "random"
                query = ""
            elif any(word in query_lower for word in ["with", "using", "ingredient"]):
                action = "ingredient"
                # Clean up the query
                for word in ["with", "using", "ingredient", "recipes", "recipe"]:
                    query = query.replace(word, " ")
                query = " ".join(query.split())
            elif any(word in query_lower for word in ["category", "type"]):
                action = "category"
                query = query.replace("category", "").replace("type", "").strip()
            else:
                # Default search - clean common words
                for word in ["recipes", "recipe", "food", "meal", "dish", "dishes"]:
                    query = query.replace(word, " ")
                query = " ".join(query.split())
        
        return {
            "action": action,
            "query": query.strip()
        }
    
    def run(self, input_data: Any) -> str:
        """Override run to handle LangChain's argument format."""
        # This method is called by LangChain, so we need to handle all formats
        try:
            # Process the input
            params = self.preprocess(input_data)
            
            # Execute with parsed parameters
            result = self._execute(params)
            
            # Return formatted result
            return self.postprocess(result)
            
        except Exception as e:
            return f"❌ Error processing request: {str(e)}\nInput received: {input_data}"
    
    def _search_by_name(self, name: str) -> Dict[str, Any]:
        """Search meals by name."""
        try:
            url = f"{self.base_url}/search.php"
            params = {"s": name}
            
            response = requests.get(url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                meals = data.get("meals", [])
                
                if not meals:
                    # Try as ingredient search if name search fails
                    return self._search_by_ingredient(name)
                
                parsed_meals = []
                for meal in meals[:5]:  # Limit to 5 results
                    parsed_meals.append(self._parse_meal(meal))
                
                return {
                    "success": True,
                    "query": name,
                    "count": len(parsed_meals),
                    "meals": parsed_meals
                }
            else:
                return {"success": False, "error": f"API error: {response.status_code}"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _search_by_ingredient(self, ingredient: str) -> Dict[str, Any]:
        """Search meals by main ingredient."""
        try:
            # Clean ingredient name
            ingredient = ingredient.strip()
            
            url = f"{self.base_url}/filter.php"
            params = {"i": ingredient}
            
            response = requests.get(url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                meals = data.get("meals", [])
                
                if not meals:
                    return {"success": False, "error": f"No meals found with {ingredient}"}
                
                # Get full details for first 5 meals
                detailed_meals = []
                for meal in meals[:5]:
                    meal_details = self._get_meal_by_id(meal["idMeal"])
                    if meal_details:
                        detailed_meals.append(meal_details)
                
                return {
                    "success": True,
                    "ingredient": ingredient,
                    "count": len(detailed_meals),
                    "meals": detailed_meals
                }
            else:
                return {"success": False, "error": f"API error: {response.status_code}"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _search_by_category(self, category: str) -> Dict[str, Any]:
        """Search meals by category or list categories."""
        try:
            # First, get list of categories
            categories_url = f"{self.base_url}/categories.php"
            cat_response = requests.get(categories_url)
            
            if cat_response.status_code == 200:
                cat_data = cat_response.json()
                categories = [cat["strCategory"].lower() for cat in cat_data.get("categories", [])]
                
                # Clean category input
                category_clean = category.lower().strip()
                
                # If no specific category or invalid, return category list
                if not category_clean or category_clean not in categories:
                    return {
                        "success": True,
                        "type": "category_list",
                        "categories": cat_data.get("categories", [])
                    }
                
                # Search by specific category
                url = f"{self.base_url}/filter.php"
                params = {"c": category_clean.title()}
                
                response = requests.get(url, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    meals = data.get("meals", [])
                    
                    # Get full details for first 5 meals
                    detailed_meals = []
                    for meal in meals[:5]:
                        meal_details = self._get_meal_by_id(meal["idMeal"])
                        if meal_details:
                            detailed_meals.append(meal_details)
                    
                    return {
                        "success": True,
                        "category": category_clean.title(),
                        "count": len(detailed_meals),
                        "meals": detailed_meals
                    }
                    
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _get_random_meal(self) -> Dict[str, Any]:
        """Get a random meal."""
        try:
            url = f"{self.base_url}/random.php"
            response = requests.get(url)
            
            if response.status_code == 200:
                data = response.json()
                meals = data.get("meals", [])
                
                if meals:
                    return {
                        "success": True,
                        "meal": self._parse_meal(meals[0])
                    }
                    
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _get_meal_by_id(self, meal_id: str) -> Optional[Dict[str, Any]]:
        """Get meal details by ID."""
        try:
            url = f"{self.base_url}/lookup.php"
            params = {"i": meal_id}
            
            response = requests.get(url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                meals = data.get("meals", [])
                
                if meals:
                    return self._parse_meal(meals[0])
                    
        except:
            pass
        return None
    
    def _parse_meal(self, meal: Dict[str, Any]) -> Dict[str, Any]:
        """Parse meal data into a clean format."""
        # Extract ingredients and measurements
        ingredients = []
        for i in range(1, 21):
            ingredient = meal.get(f"strIngredient{i}", "").strip()
            measure = meal.get(f"strMeasure{i}", "").strip()
            
            if ingredient:
                if measure:
                    ingredients.append(f"{measure} {ingredient}")
                else:
                    ingredients.append(ingredient)
        
        # Clean instructions
        instructions = meal.get("strInstructions", "")
        # Split into steps if possible
        if "\r\n" in instructions:
            steps = [step.strip() for step in instructions.split("\r\n") if step.strip()]
        else:
            # Try to split by sentence endings followed by capital letters
            import re
            steps = re.split(r'(?<=[.!?])\s+(?=[A-Z])', instructions)
            steps = [step.strip() for step in steps if step.strip()]
        
        return {
            "id": meal.get("idMeal", ""),
            "name": meal.get("strMeal", "Unknown"),
            "category": meal.get("strCategory", ""),
            "area": meal.get("strArea", ""),
            "instructions": instructions,
            "steps": steps,
            "thumbnail": meal.get("strMealThumb", ""),
            "tags": meal.get("strTags", "").split(",") if meal.get("strTags") else [],
            "video": meal.get("strYoutube", ""),
            "ingredients": ingredients,
            "source": meal.get("strSource", "")
        }
    
    def _execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute MealDB API query."""
        action = params["action"]
        query = params["query"]
        
        print(f"[MealDB] Action: {action}, Query: {query}")
        
        try:
            if action == "search":
                result = self._search_by_name(query)
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "search",
                    "data": result
                }
            
            elif action == "ingredient":
                result = self._search_by_ingredient(query)
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "ingredient",
                    "data": result
                }
            
            elif action == "category":
                result = self._search_by_category(query)
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "category",
                    "data": result
                }
            
            elif action == "random":
                result = self._get_random_meal()
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "random",
                    "data": result
                }
            
            else:
                # Default to search
                result = self._search_by_name(query)
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "search",
                    "data": result
                }
                
        except Exception as e:
            return {
                "status": "error",
                "message": f"Error: {str(e)}"
            }
    
    def postprocess(self, result: Dict[str, Any]) -> str:
        """Format the result for display."""
        if result["status"] == "error":
            data = result.get("data", {})
            error_msg = data.get("error", result.get("message", "Unknown error"))
            return f"❌ {error_msg}"
        
        output = []
        data = result["data"]
        
        if result["type"] in ["search", "ingredient"]:
            if result["type"] == "ingredient":
                output.append(f"## 🥘 Recipes with {data.get('ingredient', 'ingredient')}")
            else:
                output.append(f"## 🍽️ Recipe Search Results")
                output.append(f"**Query:** {data.get('query', '')}")
            
            output.append(f"**Found:** {data['count']} recipes\n")
            
            for i, meal in enumerate(data["meals"], 1):
                output.append(f"### {i}. {meal['name']}")
                self._format_meal_details(meal, output)
                output.append("\n---\n")
        
        elif result["type"] == "category":
            if "category_list" in data.get("type", ""):
                output.append("## 📚 Available Recipe Categories\n")
                
                for cat in data["categories"]:
                    output.append(f"### {cat['strCategory']}")
                    output.append(f"{cat['strCategoryDescription'][:200]}...")
                    output.append("")
                
                output.append("\n💡 **Tip:** Search by category with: `category | [category name]`")
            else:
                output.append(f"## 🍴 {data['category']} Recipes")
                output.append(f"**Found:** {data['count']} recipes\n")
                
                for i, meal in enumerate(data["meals"], 1):
                    output.append(f"### {i}. {meal['name']}")
                    self._format_meal_details(meal, output)
                    output.append("\n---\n")
        
        elif result["type"] == "random":
            output.append("## 🎲 Random Recipe")
            meal = data["meal"]
            output.append(f"### {meal['name']}")
            self._format_meal_details(meal, output, detailed=True)
        
        output.append("\n---")
        output.append("*🍳 Powered by TheMealDB (Free API)*")
        
        return "\n".join(output)
    
    def _format_meal_details(self, meal: Dict[str, Any], output: List[str], detailed: bool = False):
        """Format meal details for output."""
        # Basic info
        if meal['category']:
            output.append(f"**Category:** {meal['category']}")
        if meal['area']:
            output.append(f"**Cuisine:** {meal['area']}")
        if meal['tags']:
            output.append(f"**Tags:** {', '.join(meal['tags'])}")
        
        # Thumbnail
        if meal['thumbnail']:
            output.append(f"\n📸 [View Image]({meal['thumbnail']})")
        
        # Ingredients
        output.append("\n**🛒 Ingredients:**")
        for ing in meal['ingredients'][:10]:  # Show first 10
            output.append(f"• {ing}")
        if len(meal['ingredients']) > 10:
            output.append(f"• ... and {len(meal['ingredients']) - 10} more")
        
        # Instructions
        if detailed or len(meal['steps']) <= 3:
            output.append("\n**📋 Instructions:**")
            for i, step in enumerate(meal['steps'][:5], 1):  # Show first 5 steps
                output.append(f"{i}. {step}")
            if len(meal['steps']) > 5:
                output.append(f"... and {len(meal['steps']) - 5} more steps")
        else:
            output.append(f"\n**📋 Instructions:** {len(meal['steps'])} steps")
        
        # Links
        if meal['video']:
            output.append(f"\n🎥 **[Watch Video Tutorial]({meal['video']})**")
        if meal['source']:
            output.append(f"📖 **[Original Recipe Source]({meal['source']})**")