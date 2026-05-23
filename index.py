import requests
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app)

# Your API Keys (already filled)
NUMBER_API_KEY = "freekeyhostmafia"
TG_API_KEY = "freehostmafiatestkey"

# Cache storage
cache = {}
cache_expiry = {}

def clean_phone(number):
    """Clean phone number to 10 digits"""
    cleaned = ''.join(filter(str.isdigit, str(number)))
    if len(cleaned) >= 10:
        cleaned = cleaned[-10:]  # Take last 10 digits
        if cleaned[0] in '6789':  # Indian number starting with 6,7,8,9
            return cleaned
    return None

@app.route('/api/check', methods=['GET'])
def check_number():
    """Get phone number information"""
    
    apikey = request.args.get('apikey')
    number = request.args.get('number')
    
    # Check API key
    if apikey != NUMBER_API_KEY and apikey != TG_API_KEY:
        return jsonify({"error": "Invalid API key", "success": False}), 401
    
    # Check number
    if not number:
        return jsonify({"error": "Please provide a number", "success": False}), 400
    
    # Clean number
    clean_num = clean_phone(number)
    if not clean_num:
        return jsonify({"error": "Invalid number", "success": False}), 400
    
    # Check cache
    if clean_num in cache:
        return jsonify({
            "success": True,
            "source": "cache",
            "data": cache[clean_num]
        })
    
    try:
        # Call the external API
        response = requests.get(
            "https://numinfo.eu.cc/api/check",
            params={"apikey": NUMBER_API_KEY, "number": clean_num},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Format the response nicely
            result = {"number": clean_num, "found": True}
            
            # Extract data
            for key, value in data.items():
                if isinstance(value, dict) and value:
                    result.update({
                        "name": value.get('name', 'N/A'),
                        "father_name": value.get('father_name', 'N/A'),
                        "address": value.get('address', 'N/A'),
                        "sim": value.get('sim', 'N/A'),
                        "email": value.get('email', 'N/A')
                    })
                    break
            
            # Save to cache for 5 minutes
            cache[clean_num] = result
            
            return jsonify({
                "success": True,
                "source": "api",
                "data": result
            })
        else:
            return jsonify({
                "success": False,
                "error": "Not found",
                "message": "No data for this number"
            }), 404
            
    except Exception as e:
        return jsonify({"error": str(e), "success": False}), 500

@app.route('/api/tg', methods=['GET'])
def check_telegram():
    """Get number from Telegram username"""
    
    apikey = request.args.get('apikey')
    username = request.args.get('tg2num')
    
    if apikey != NUMBER_API_KEY and apikey != TG_API_KEY:
        return jsonify({"error": "Invalid API key", "success": False}), 401
    
    if not username:
        return jsonify({"error": "Please provide username", "success": False}), 400
    
    # Clean username
    username = username.strip().lstrip('@')
    username = f"@{username}"
    
    try:
        response = requests.get(
            "https://numinfo.eu.cc/api/tg",
            params={"apikey": TG_API_KEY, "tg2num": username},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            return jsonify({
                "success": True,
                "data": {
                    "username": username,
                    "phone_number": data.get('number', 'N/A'),
                    "user_id": data.get('user_id', 'N/A'),
                    "first_name": data.get('first_name', 'N/A')
                }
            })
        else:
            return jsonify({
                "success": False,
                "error": "Not found",
                "message": f"No data for {username}"
            }), 404
            
    except Exception as e:
        return jsonify({"error": str(e), "success": False}), 500

@app.route('/', methods=['GET'])
def home():
    """Home page with instructions"""
    return jsonify({
        "name": "My Number Info API",
        "status": "Active",
        "endpoints": {
            "phone_lookup": "/api/check?apikey=freekeyhostmafia&number=7042340033",
            "telegram_lookup": "/api/tg?apikey=freehostmafiatestkey&tg2num=@username"
        }
    })

# For Vercel
def handler(request, context):
    return app(request, context)

# For local testing
if __name__ == "__main__":
    app.run(port=5000)