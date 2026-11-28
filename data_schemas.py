
from datetime import datetime
from pydantic import BaseModel



class ProductRequest(BaseModel):
    product_name: str
    buying_price: float
    selling_price: float

class ProductResponse(BaseModel):
    id: int
    user_id:int |None = None
    product_name: str
    buying_price: float
    selling_price: float
    created_at:datetime


class ProductCreate(BaseModel):
    product_name: str
    buying_price: float
    selling_price: float


class PurchaseRequest(BaseModel):
    product_id:int
    quantity:int
    paid_amount:float

class PurchaseResponse(BaseModel):
    id:int
    user_id:int
    product_id:int
    quantity:int
    paid_amount:float
    created_at:datetime

class SaleCreate(BaseModel):
    product_id: int
    quantity: int


class SaleRequest(BaseModel):
    product_id: int
    quantity: int


class SaleResponse(BaseModel):
    id: int
    user_id: int
    product_id: int
    quantity: int
    created_at: datetime
    payment_status:str="pending"


class SaleDetailsRequest(BaseModel):
    sale_id:int
    product_id:int
    quantity:int

class SaleDetailsResponse(BaseModel):
    id:int
    sale_id:int
    product_id:int
    quantity:int
    unit_price:float#selling price  at the time of sale


class PaymentRequest(BaseModel):
    sale_id:int
    amount:float
    trans_code:str | None=None
    mrid: str
    crid: str
    status:str
    phone_number:str

class PaymentResponse(BaseModel):
    id:int
    sale_id:int
    amount:float
    trans_code:str | None
    mrid:str | None
    crid:str | None
    status:str
    phone_number:str
    created_at:datetime 

class PaymentUpdate(BaseModel):
    sale_id: int
    amount: float
    trans_code: str | None = None
    mrid: str | None = None
    crid: str | None = None
    status: str
    phone_number: str

class RegisterRequest(BaseModel):
    full_name:str
    email:str
    password:str
    phone_number:str

class RegisterResponse(BaseModel):
    id:int
    full_name:str
    email:str
    phone_number:str
    token:str


class LoginRequest(BaseModel):
    email:str
    password:str


class LoginResponse(BaseModel):
    id:int
    full_name:str
    email:str
    phone_number:str
    token:str


class StkPushRequest(BaseModel):
    sale_id: int
    amount: float
    phone_number: str

class CallbackResponse(BaseModel):
    message: str