from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
import json, os
from pydantic import BaseModel, Field
from typing import Annotated, Literal, List, Optional

app = FastAPI()

# ------------------ MODELS ------------------

class Nutrients(BaseModel):
    protein: Annotated[str, Field(description="Protein content, e.g., '11g'")]
    carbs: Annotated[str, Field(description="Carbohydrate content, e.g., '33g'")]
    fat: Annotated[str, Field(description="Fat content, e.g., '10g'")]

class Food(BaseModel):
    id: Annotated[int, Field(description="Unique food ID")]
    name: Annotated[str, Field(max_length=50, description="Name of the food item")]
    category: Annotated[str, Field(description="Cuisine or food category")]
    type: Annotated[Literal['Vegetarian', 'Non-Vegetarian'], Field(description="Vegetarian or Non-Vegetarian")]
    calories: Annotated[int, Field(ge=0, description="Calories per serving")]
    nutrients: Annotated[Nutrients, Field(description="Nutrient information")]
    price_in_inr: Annotated[int, Field(ge=0, description="Price in Indian Rupees")]
    available: Annotated[bool, Field(description="Availability status")]

class UpdateNutrients(BaseModel): # Used for the UPDATE 
    protein: Optional[str] = None
    carbs: Optional[str] = None
    fat: Optional[str] = None

class UpdateFood(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    type: Optional[Literal["Vegetarian", "Non-Vegetarian"]] = None
    calories: Optional[int] = None
    nutrients: Optional[UpdateNutrients] = None
    price_in_inr: Optional[int] = None
    available: Optional[bool] = None
# ------------------ HELPER FUNCTIONS ------------------

def load_data():
    if not os.path.exists("foods.json"):
        with open("foods.json", "w") as f:
            json.dump({"foods": []}, f, indent=4)
        return []

    with open("foods.json", "r") as file:
        try:
            data = json.load(file)
            return data.get("foods", [])
        except json.JSONDecodeError:
            return []  # if file empty or invalid, return empty list

def save(data):
    with open("foods.json", "w") as file:
        json.dump({"foods": data}, file, indent=4)

# ------------------ ROUTES ------------------

@app.get("/")
def msg():
    return {"MSG": "HELLO WORLD!"}

@app.get("/view")
def view():
    return load_data()

@app.get("/view/{food_id}")
def get_food(food_id: int = Path(..., description="Get food item by ID")):
    data = load_data()
    for food in data:
        if food["id"] == food_id:
            return food
    raise HTTPException(status_code=404, detail="FOOD NOT FOUND")

@app.post("/create") # Endpoint used to create a new food item
def create_food(food: Food):
    data = load_data()
    
    if any(d["id"] == food.id for d in data):
        raise HTTPException(status_code=400, detail="Dish already exists in database")
    
    data.append(food.model_dump())
    save(data)
    
    return JSONResponse(status_code=201, content={"message": "Successfully created", "food_id": food.id})

@app.get("/sort")
def sort_par(sort_by: str = Query(..., description="Sort based on calories")):
    valid_fields = ["calories"]
    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f"Invalid field. Choose from {valid_fields}")
    data = load_data()
    sorted_data = sorted(data, key=lambda x: x.get(sort_by, 0))
    return sorted_data

@app.put("/update/{food_id}")
def update_food(food_id: int, food_update: UpdateFood):
    data = load_data()

    # Find the food item by ID
    for food in data:
        if food["id"] == food_id:
            update_data = food_update.model_dump(exclude_unset=True)

            # Update only provided fields
            for key, value in update_data.items():
                if value is not None:
                    # If it's a nested object (like nutrients), update its fields
                    if key == "nutrients" and isinstance(value, dict):
                        food["nutrients"].update(value)
                    else:
                        food[key] = value

            save(data)
            return JSONResponse(
                status_code=200,
                content={"message": "Food updated successfully", "updated_data": food}
            )

    raise HTTPException(status_code=404, detail="Food not found")

@app.delete("/delete/{food_id}") # Endpoint used to delete 
def delete_food(food_id: int):
    data = load_data()

    # Find the item to delete (before filtering)
    deleted_item = next((f for f in data if f["id"] == food_id), None)

    # If not found, raise 404
    if not deleted_item:
        raise HTTPException(status_code=404, detail="Food not found")

    # Create a new list without that item
    new_data = [f for f in data if f["id"] != food_id]

    # Save updated data
    save(new_data)

    # Return a message + the deleted item
    return JSONResponse(
        status_code=200,
        content={
            "message": f"Food with id {food_id} deleted successfully",
            "deleted_item": deleted_item
        }
    )