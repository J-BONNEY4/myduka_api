import requests
from datetime import datetime
from zoneinfo import ZoneInfo
import base64
from requests.auth import HTTPBasicAuth
import math

consumer_key="hNezKNBxjfYjdDpkDc57lBRg2cspXzf1RnpbFFCzRdoxyfng"
consumer_secret="2i7DtgxziQwOUV3yiLG0USOqo7RrQSYphKG2e92ex3VMNMh4VC0BpBz1iCjNGmZS"
saf_api_url="https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
saf_pass_key="bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919"
saf_short_code="174379"
saf_stkpush_api="https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
my_callback_url = "https://sneak-scrimmage-elaborate.ngrok-free.dev/saf-callback"
def get_mpesa_access_token():
    try:
        res=requests.get(
            saf_api_url,
            auth=HTTPBasicAuth(consumer_key,consumer_secret),
            timeout=30,
        )
        return res.json()["access_token"]
    except Exception as e:
        print(str(e),"error getting access token")
        raise e


def generate_password_and_timestamp():
    # local time.
    timestamp= datetime.now(ZoneInfo("Africa/Nairobi")).strftime("%Y%m%d%H%M%S")
    password_str = saf_short_code + saf_pass_key + timestamp
    password_bytes = password_str.encode()
    password = base64.b64encode(password_bytes).decode("utf-8")
    return password, timestamp

def make_stk_push(payload):
    amount = payload['amount']
    phone_number =payload['phone_number']
    sale_id=payload.get('sale_id')
    
    # Dynamically generate token and password on every push
    token = get_mpesa_access_token()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    password,timestamp = generate_password_and_timestamp()
    push_data = {
        "BusinessShortCode": saf_short_code,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": math.ceil(float(amount)),
        "PartyA": phone_number,
        "PartyB": saf_short_code,
        "PhoneNumber": phone_number,
        "CallBackURL": my_callback_url,
        
        "AccountReference": str(payload.get('sale_id')),
        "TransactionDesc": "description of the transaction",
    }

    response = requests.post(
        saf_stkpush_api,
        json=push_data,
        headers=headers,
        timeout=30)
    print("daraja response:",response.status_code,response.text)

    return response.json()
