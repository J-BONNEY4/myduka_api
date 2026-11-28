from fastapi import FastAPI,HTTPException,status,Depends
from fastapi.middleware.cors import CORSMiddleware
from myjwt import (create_access_token,verify_password,
get_current_user,get_password_hash)
from data_schemas import (ProductRequest, ProductResponse,PurchaseRequest,PurchaseResponse,
SaleRequest,SaleResponse,SaleDetailsResponse,SaleDetailsRequest,SaleCreate,
PaymentResponse,PaymentRequest,PaymentUpdate,ProductCreate)
from data_schemas import LoginRequest,RegisterRequest,LoginResponse,RegisterResponse,StkPushRequest
from models import Base, Product,Purchase,Sale,SaleDetail,Payment,User
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from generate_receipts import create_pdf
from mpesa import make_stk_push
from database import get_db

app = FastAPI()

origins = [
    "http://localhost",
    "http://localhost:5501",
    "http://127.0.0.1:5501"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine=create_engine("sqlite:///./myduka_api.db",echo=True)

# creates tables
Base.metadata.create_all(engine)

session=Session(engine)

# Home Route 
@app.get("/")
def home():
    return {"Duka FastAPI Version": "1.0"}

# Authentication routes.
#REGISTER
@app.post("/register", response_model=RegisterResponse)
def register(user: RegisterRequest):
    credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
            )
    
    query = select(User).where(User.email == user.email.lower())
    existing = session.scalars(query).first()

    if existing:
        raise HTTPException(
            status_code=400, 
            detail="Email already registered")

    db_user = User(
        full_name=user.full_name,
        email=user.email.lower(),
        phone_number=user.phone_number,
        password=get_password_hash(user.password),
    )
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    db_user.token = create_access_token({"sub":db_user.email})
    return db_user

# LOGIN.
@app.post("/login", response_model=LoginResponse)
def login(user: LoginRequest):

    credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    query = select(User).where(User.email == user.email.lower())
    db_user = session.scalars(query).first()

    if not db_user:
        raise credentials_exception
    
    if not verify_password(user.password, db_user.password):
        raise credentials_exception
    db_user.token = create_access_token({"sub":db_user.email})
    return db_user
        
    # PRODUCTS.

# CREATE PRODUCT
@app.post("/products", response_model=ProductResponse)
def create_product(
    prod: ProductCreate,
    current_user: User = Depends(get_current_user)
):
    new_product = Product(
        user_id=current_user.id,
        product_name=prod.product_name,
        buying_price=prod.buying_price,
        selling_price=prod.selling_price,
    )

    session.add(new_product)
    session.commit()
    session.refresh(new_product)

    return new_product


# GET ALL PRODUCTS
@app.get("/products", response_model=list[ProductResponse])
def get_products(current_user: User = Depends(get_current_user),
    db:Session=Depends(get_db)):
    query = select(Product).where(
        Product.user_id == current_user.id
    )
    return db.scalars(query).all()


# GET SINGLE PRODUCT
@app.get("/products/{product_id}", response_model=ProductResponse)
def get_single_product(
    product_id: int,
    current_user: User = Depends(get_current_user)
):
    query = select(Product).where(
        Product.id == product_id,
        Product.user_id == current_user.id
    )

    product = session.scalars(query).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


# UPDATE PRODUCT
@app.put("/products/{product_id}", response_model=ProductResponse)
def update_product(
    prod: ProductRequest,
    product_id: int,
    current_user: User = Depends(get_current_user)
):
    query = select(Product).where(
        Product.id == product_id,
        Product.user_id == current_user.id
    )

    product = session.scalars(query).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    product.product_name = prod.product_name
    product.buying_price = prod.buying_price
    product.selling_price = prod.selling_price

    session.commit()
    session.refresh(product)

    return product

# end of products route.

# Purchases

# CREATE PURCHASE
@app.post("/purchases", response_model=PurchaseResponse)
def create_purchase(
    purch: PurchaseRequest,
    current_user: User = Depends(get_current_user)
):
    # Confirm that the product belongs to this user
    product = session.scalars(
        select(Product).where(
            Product.id == purch.product_id,
            Product.user_id == current_user.id
        )
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    new_purchase = Purchase(
        user_id=current_user.id,
        product_id=purch.product_id,
        quantity=purch.quantity,
        paid_amount=purch.paid_amount
    )

    session.add(new_purchase)
    session.commit()
    session.refresh(new_purchase)

    return new_purchase


# GET ALL PURCHASES
@app.get("/purchases", response_model=list[PurchaseResponse])
def get_purchases(current_user: User = Depends(get_current_user),
                  db:Session=Depends(get_db)):
    query = select(Purchase).where(
        Purchase.user_id == current_user.id
    )
    return db.scalars(query).all()


# GET SINGLE PURCHASE
@app.get("/purchase/{purchase_id}", response_model=PurchaseResponse)
def get_single_purchase(
    purchase_id: int,
    current_user: User = Depends(get_current_user)
):
    query = select(Purchase).where(
        Purchase.id == purchase_id,
        Purchase.user_id == current_user.id
    )

    purchase = session.scalars(query).first()

    if purchase is None:
        raise HTTPException(404, detail="Purchase not found")

    return purchase

# UPDATE PURCHASE
@app.put("/purchase/{purchase_id}", response_model=PurchaseResponse)
def update_purchase(
    purch: PurchaseRequest,
    purchase_id: int,
    current_user: User = Depends(get_current_user)
):
    query = select(Purchase).where(
        Purchase.id == purchase_id,
        Purchase.user_id == current_user.id
    )

    purchase = session.scalars(query).first()

    if purchase is None:
        raise HTTPException(404, detail="Purchase not found")

    product = session.scalars(
        select(Product).where(
            Product.id == purch.product_id,
            Product.user_id == current_user.id
        )
    ).first()

    if product is None:
        raise HTTPException(404, detail="Product not found")

    purchase.product_id = purch.product_id
    purchase.paid_amount = purch.paid_amount
    purchase.quantity = purch.quantity

    session.commit()
    session.refresh(purchase)

    return purchase

# End of purchase routes.

# sales routes
@app.post("/sales",response_model=SaleResponse)
def create_sale(sale:SaleCreate,current_user:User=Depends(get_current_user)):
    product=session.scalars(select(Product).where(Product.id == sale.product_id,Product.user_id==current_user.id)
    ).first()
    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found")
    new_sale=Sale(
        user_id=current_user.id,
        product_id=sale.product_id,
        quantity=sale.quantity
    )
    session.add(new_sale)
    session.commit()
    session.refresh(new_sale)


    return new_sale

@app.get("/sales", response_model=list[SaleResponse])
def get_sales(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = select(
        Sale,
        (
            select(Payment.status)
            .where(Payment.sale_id == Sale.id)
            .order_by(Payment.id.desc())
            .limit(1)
            .scalar_subquery()
        ).label("payment_status")
    ).where(
        Sale.user_id == current_user.id
    )

    results = db.execute(query).all()

    sales = []

    for sale, payment_status in results:
        sales.append({
            "id": sale.id,
            "user_id": sale.user_id,
            "product_id": sale.product_id,
            "quantity": sale.quantity,
            "created_at": sale.created_at,
            "payment_status": payment_status or "pending"
        })

    return sales

@app.get("/sales/{sales_id}", response_model=SaleResponse)
def get_single_sale(
    sales_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = select(Sale).where(
        Sale.id == sales_id,
        Sale.user_id == current_user.id
    )

    sales = db.scalars(query).first()

    if sales is None:
        raise HTTPException(
            status_code=404,
            detail="Sale not found"
        )

    return sales

@app.put("/sales/{sales_id}", response_model=SaleResponse)
def update_sale(sal : SaleRequest, sales_id : int,current_user: User=Depends(get_current_user)):

    query = select(Sale).where(Sale.id == sales_id,Sale.user_id==current_user.id)
    sales =session.scalars(query).first()

    if sales is None:
        raise HTTPException(
            status_code=404,
            detail="Sale not found"
        )
    # update only fields that are in sale model and saleRequest schema.
    sales.product_id=sal.product_id
    sales.quantity=sal.quantity


    session.commit()
    session.refresh(sales)
    return sales
# End of sales routes

# sale_details routes
@app.post("/sales_details", response_model=SaleDetailsResponse, status_code=201)
def create_sale_detail(sale_details: SaleDetailsRequest):
    sale = session.get(Sale, sale_details.sale_id)
    if sale is None:
        raise HTTPException(
            status_code=404, 
            detail="Sale not found")

    product = session.get(Product, sale_details.product_id)
    if product is None:
        raise HTTPException(
            status_code=404, 
            detail="Product not found")

    db_sale_details = SaleDetail(
        product_id=sale_details.product_id,
        sale_id=sale_details.sale_id,
        quantity=sale_details.quantity,
        unit_price=product.selling_price,  # price at the time of sale
    )

    session.add(db_sale_details)
    session.commit()
    return db_sale_details


@app.get("/sales_details", response_model=SaleDetailsResponse,status_code=201)
def get_sales_details(sale_details:SaleDetailsRequest,current_user: User = Depends(get_current_user)):
    # check sales user.
    sale=session.scalars(select(Sale).where(Sale.id==sale_details.sale_id,Sale.user_id==current_user.id)
    ).first()
    if sale is None:
        raise HTTPException(404,detail="Sale not found")
    product=session.scalars(select(Product).where(Product.id==sale_details.product_id,Product.user_id==current_user.id)).first()
    if product is None:
        raise HTTPException(404,detail="product not found")
    db_sale_details=SaleDetail(
        product_id=sale_details.product_id,
        sale_id=sale_details.sale_id,
        quantity=sale_details.quantity,
        unit_price=product.selling_price)
    session.add(db_sale_details)
    session.commit()
    return db_sale_details

   

@app.get("/sales_details/{sale_detail_id}", response_model=SaleDetailsResponse)
def get_single_sale_detail(sale_detail_id: int,current_user: User=Depends(get_current_user)):
    query = select(SaleDetail).join(Sale,SaleDetail.sale_id==Sale.id).where(SaleDetail.id == sale_detail_id,Sale.user_id==current_user.id)
    sale_detail = session.scalars(query).first()

    if sale_detail is None:
        raise HTTPException(
            status_code=404,
            detail="Sale detail not found"
        )

    return sale_detail


@app.put("/sales_details/{sale_detail_id}", response_model=SaleDetailsResponse)
def update_sale_detail(sale_details: SaleDetailsRequest, sale_detail_id: int):
    query = select(SaleDetail).where(SaleDetail.id == sale_detail_id)
    sale_detail = session.scalars(query).first()

    if sale_detail is None:
        raise HTTPException(
            status_code=404,
            detail="Sale detail not found"
        )

    # only re-snapshot the price if the product changed
    if sale_detail.product_id != sale_details.product_id:
        product = session.get(Product, sale_details.product_id)
        if product is None:
            raise HTTPException(
                status_code=404, 
                detail="Product not found")
        sale_detail.unit_price = product.selling_price

    sale_detail.product_id = sale_details.product_id
    sale_detail.sale_id = sale_details.sale_id
    sale_detail.quantity = sale_details.quantity

    session.commit()
    session.refresh(sale_detail)
    return sale_detail
# End of sale_details routes

# payment route
@app.post("/payment", response_model=PaymentResponse)
def create_payment(pay: PaymentRequest):
    Tpay=Payment(
        sale_id=pay.sale_id,
        amount=pay.amount,
        trans_code=pay.trans_code,
        mrid=pay.mrid,
        crid=pay.crid,
        status=pay.status,
        phone_number=pay.phone_number
    )
    session.add(Tpay)
    session.commit()

    return Tpay

@app.get("/payment", response_model=list[PaymentResponse])
def get_payment():
    query=select(Payment)
    payments=session.scalars(query).all()
    return payments


@app.get("/payment/{payment_id}", response_model=PaymentResponse)
def get_single_payment(payment_id : int):
    query = select(Payment).where(Payment.id ==payment_id)
    payment = session.scalars(query).first()
    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found"
        )
    return payment

@app.put("/payment/{payment_id}", response_model=PaymentResponse)
def update_payment(pay:PaymentUpdate,payment_id:int):
    query=select(Payment).where(Payment.id == payment_id)
    payment = session.scalars(query).first()
    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="payment not found"
        )
    if pay.status not in ("pending","paid","failed"):
        raise HTTPException(
            status_code=404,
            detail="Status must be pending,paid or failed"
        )
    if pay.sale_id !=payment.sale_id and session.get(Sale,pay.sale_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Sale not found"
        )
    payment.sale_id=pay.sale_id
    payment.amount=pay.amount
    payment.trans_code=pay.trans_code
    payment.mrid=pay.mrid
    payment.crid = pay.crid
    payment.status = pay.status
    payment.phone_number = pay.phone_number

    session.commit()

    return payment

# stkpush/mpesa

@app.post("/stk_push", response_model=PaymentResponse)
def stk_push(payload: StkPushRequest):
    try:
        response = make_stk_push({
            "sale_id": payload.sale_id,
            "amount": payload.amount,
            "phone_number": payload.phone_number,
        })

        print("Daraja response:", response)

        # Confirm Daraja accepted the STK Push
        if (
            not isinstance(response, dict)
            or response.get("ResponseCode") != "0"
            or not response.get("MerchantRequestID")
            or not response.get("CheckoutRequestID")
        ):
            raise HTTPException(
                status_code=502,
                detail={
                    "message": "Safaricom rejected the STK Push",
                    "response": response
                }
            )

        new_payment = Payment(
            sale_id=payload.sale_id,
            amount=payload.amount,
            phone_number=payload.phone_number,
            mrid=response["MerchantRequestID"],
            crid=response["CheckoutRequestID"],
            trans_code=None,
            status="pending",
        )

        session.add(new_payment)
        session.commit()
        session.refresh(new_payment)

        return new_payment

    except HTTPException:
        raise

    except Exception as e:
        session.rollback()
        print("STK push error:", e)

        raise HTTPException(
            status_code=500,
            detail="STK Push failed"
        )

@app.post("/saf-callback")
def saf_callback(payload: dict):
    try:
        body = payload.get("Body", {})
        stk_callback = body.get("stkCallback", {})
        result_code = stk_callback.get("ResultCode")
        mrid = stk_callback.get("MerchantRequestID")
        crid = stk_callback.get("CheckoutRequestID")
        payment = session.scalars(
            select(Payment).where(
                Payment.mrid == mrid,
                Payment.crid == crid
            )
        ).first()

        if not payment:
            print("Payment not found:", mrid, crid)
            return {"message": "Payment not found"}
        if result_code == 0:
            callback_metadata = (
                stk_callback.get("CallbackMetadata", {}).get("Item", [])
            )
            for item in callback_metadata:
                if item.get("Name") == "MpesaReceiptNumber":
                    payment.trans_code = item.get("Value")
            payment.status = "completed"
            session.commit()
            print("Payment completed successfully:", payment.trans_code)
            try:
                text = (
                    f"Trans Code: {payment.trans_code}, "
                    f"Amount: {payment.amount}, "
                    f"Date: {payment.created_at}"
                )
                create_pdf(text, payment.trans_code)
            except Exception as pdf_error:
                print("Receipt generation error:", pdf_error)
        else:
            payment.status = "failed"
            session.commit()
            print("M-Pesa payment failed:", result_code)
        return {"message": "Callback received"}
    except Exception as e:
        print("Error for callback:", e)
        session.rollback()
        return {"message": "Callback processing error"}



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)




