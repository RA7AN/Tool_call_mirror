"""TheMealDB food and recipe tool - completely free, no API key needed."""

import requests
from typing import Any, Dict, Union
from pydantic import BaseModel, Field
from langchain.tools import StructuredTool

from .base import BaseTool, ToolMetadata
from .registry import register_tool


class MealDBInput(BaseModel):
    """Input schema for MealDB search."""
    query: str = Field(description="What recipe would you like to find?")


@register_tool
class MealDBTool(BaseTool):
    """Food and recipe tool using TheMealDB free API."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.themealdb.com/api/json/v1/1"
        self._initialized = True
        
        # Create the StructuredTool wrapper
        self.mealdb = StructuredTool.from_function(
            func=self._execute,
            name="mealdb_food",
            description="Search for recipes. Just tell me what you're looking for!",
            args_schema=MealDBInput
        )
        
        print("[MealDB] ✅ Initialized (no API key needed!)")
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="mealdb_food",
            description="Search for recipes. Just tell me what you're looking for!",
            category="food",
            version="1.0.0",
            author="System",
            requires_api_key=False,
            tags=["food", "recipes", "cooking", "meals", "ingredients", "free"]
        )
    
    def _execute(self, input_data: Union[str, MealDBInput]) -> str:
        """Execute MealDB API query."""
        # Handle both string and MealDBInput types
        query = input_data.query if isinstance(input_data, MealDBInput) else str(input_data)
        query = query.strip()
        
        try:
            # Search by name
            url = f"{self.base_url}/search.php"
            response = requests.get(url, params={"s": query})
            
            if response.status_code == 200:
                data = response.json()
                meals = data.get("meals", [])
                
                if not meals:
                    return f"No recipes found for '{query}'"
                
                # Format the first result
                meal = meals[0]
                return f"""
Recipe: {meal['strMeal']}
Category: {meal['strCategory']}
Cuisine: {meal['strArea']}

Ingredients:
{self._format_ingredients(meal)}

Instructions:
{meal['strInstructions']}

Video: {meal['strYoutube'] if meal['strYoutube'] else 'No video available'}
Source: {meal['strSource'] if meal['strSource'] else 'No source available'}
"""
            else:
                return f"Error searching for recipes: {response.status_code}"
                
        except Exception as e:
            return f"Error: {str(e)}"
    
    def _format_ingredients(self, meal: Dict[str, Any]) -> str:
        """Format ingredients and measurements."""
        ingredients = []
        for i in range(1, 21):
            ingredient = meal.get(f"strIngredient{i}", "").strip()
            measure = meal.get(f"strMeasure{i}", "").strip()
            
            if ingredient:
                if measure:
                    ingredients.append(f"• {measure} {ingredient}")
                else:
                    ingredients.append(f"• {ingredient}")
        
        return "\n".join(ingredients)