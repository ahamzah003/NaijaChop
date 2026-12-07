from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Literal

app = FastAPI(title="NaijaChop")

# Pydantic models
class MealCreate(BaseModel):
    name: str = Field(min_length=2)
    description: str = Field(min_length=1)
    price: float = Field(gt=0)
    category: str
    is_available: bool = True


class MealUpdate(MealCreate):
    pass


class MealResponse(MealCreate):
    id: int


class Customer(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr
    phone: str


class DeliveryAddress(BaseModel):
    street: str
    city: str
    state: str


class OrderedMeal(BaseModel):
    meal_id: int
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    customer: Customer
    delivery_address: DeliveryAddress
    items: list[OrderedMeal] = Field(min_length=1)
    payment_method: str


class OrderUpdate(OrderCreate):
    status: Literal["pending", "processing", "completed", "cancelled"] = "pending"


class OrderResponse(OrderUpdate):
    order_id: int
    total_amount: float


# In-memory storage
meals = []
orders = []
next_meal_id = 1
next_order_id = 1


def find_meal(meal_id):
    for meal in meals:
        if meal["id"] == meal_id:
            return meal
    raise HTTPException(status_code=404, detail="Meal not found")


def find_order(order_id):
    for order in orders:
        if order["order_id"] == order_id:
            return order
    raise HTTPException(status_code=404, detail="Order not found")


def calculate_total(items):
    total = 0
    for item in items:
        meal = find_meal(item.meal_id)
        if not meal["is_available"]:
            raise HTTPException(status_code=400, detail=meal["name"] + " is unavailable")
        total += meal["price"] * item.quantity
    return round(total, 2)


@app.get("/")
def home():
    return {"message": "Welcome to NaijaChop"}


@app.get("/health")
def health():
    return {"status": "healthy"}


# Meal endpoints
@app.get("/meals", response_model=list[MealResponse])
def get_meals(category: Optional[str] = None, is_available: Optional[bool] = None, search: Optional[str] = None):
    results = []
    for meal in meals:
        if category is not None and meal["category"].lower() != category.lower():
            continue
        if is_available is not None and meal["is_available"] != is_available:
            continue
        if search is not None and search.lower() not in meal["name"].lower():
            continue
        results.append(meal)
    return results


@app.get("/meals/{meal_id}", response_model=MealResponse)
def get_meal(meal_id: int):
    return find_meal(meal_id)


@app.post("/meals", response_model=MealResponse, status_code=201)
def create_meal(meal: MealCreate):
    global next_meal_id
    new_meal = meal.model_dump()
    new_meal["id"] = next_meal_id
    meals.append(new_meal)
    next_meal_id += 1
    return new_meal


@app.put("/meals/{meal_id}", response_model=MealResponse)
def update_meal(meal_id: int, meal: MealUpdate):
    existing_meal = find_meal(meal_id)
    existing_meal.update(meal.model_dump())
    return existing_meal


@app.delete("/meals/{meal_id}")
def delete_meal(meal_id: int):
    meal = find_meal(meal_id)
    meals.remove(meal)
    return {"message": "Meal deleted successfully"}


# Order endpoints
@app.get("/orders", response_model=list[OrderResponse])
def get_orders(status: Optional[str] = None, customer_email: Optional[str] = None):
    results = []
    for order in orders:
        if status is not None and order["status"] != status.lower():
            continue
        if customer_email is not None and order["customer"]["email"].lower() != customer_email.lower():
            continue
        results.append(order)
    return results


@app.get("/orders/{order_id}", response_model=OrderResponse)
def get_order(order_id: int):
    return find_order(order_id)


@app.post("/orders", response_model=OrderResponse, status_code=201)
def create_order(order: OrderCreate):
    global next_order_id
    total = calculate_total(order.items)
    new_order = order.model_dump()
    new_order["order_id"] = next_order_id
    new_order["total_amount"] = total
    new_order["status"] = "pending"
    orders.append(new_order)
    next_order_id += 1
    return new_order


@app.put("/orders/{order_id}", response_model=OrderResponse)
def update_order(order_id: int, order: OrderUpdate):
    existing_order = find_order(order_id)
    total = calculate_total(order.items)
    existing_order.update(order.model_dump())
    existing_order["total_amount"] = total
    return existing_order


@app.delete("/orders/{order_id}", response_model=OrderResponse)
def cancel_order(order_id: int):
    order = find_order(order_id)
    order["status"] = "cancelled"
    return order
